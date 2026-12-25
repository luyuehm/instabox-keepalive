# 免费机固定槽位轮转：把 120 分钟上限变成可预期的时间表

> 适用于免费计划（`maxRunMinutes` 由平台托管）的 `keepalive.sh` 部署。
> 这是本 fork 补充的一档策略，默认行为与原仓库一致。

## 问题：轮转会「随机」撞上限

Instabox 免费机器有两个平台计时器：

| 计时器 | 值 | 说明 |
| --- | --- | --- |
| 空闲休眠 `autoSuspendAfterSeconds` | 1800s（30 分钟） | 无活动即挂起，`activity lease` 可以续命 |
| 最长运行 `maxRunMinutes` | 120（免费计划托管） | 到点强制 suspend，租约救不了，只能轮转后重来 |

`maxRunMinutes` 是平台管理的字段，免费计划 PATCH 会返回：

```
403 permission_denied: free machines have a managed maxRunMinutes; only an admin session can override it
```

原仓库默认的轮转槽位是 `01:30 / 08:00 / 13:00 / 19:00`（Asia/Shanghai），点与点之间相隔 4.5～11 小时，远大于 120 分钟上限。所以大多数机器会在两个槽位之间「撞上限」被强制暂停，由兜底逻辑 `轮转(limit)` 再 resume —— 空窗虽短（约 8 秒），但时间点不可预期，容易正好撞上你的探测/调用。

日志里能同时看到两类轮转：

```
01:30:35 轮转(slot)  ... suspend HTTP 202   ← 按计划时间点
03:10:36 轮转(limit) ... suspend HTTP 202   ← 撞上 120 分钟上限的兜底
```

## 做法：槽位间隔 < 上限

把 `INSTABOX_CYCLE_AT` 改成 90 分钟一档的 16 个时间点：

```env
INSTABOX_CYCLE_AT=00:00,01:30,03:00,04:30,06:00,07:30,09:00,10:30,12:00,13:30,15:00,16:30,18:00,19:30,21:00,22:30
```

```bash
# 生成同样的时间表（可改间隔 / 偏移）
python3 tools/cycle_slots.py --every 90 --format env
# 写进 .env（keepalive.sh 版）
# 或 systemd EnvironmentFile / Docker env
sudo systemctl restart instabox-keepalive
```

效果：

- 每次 suspend → resume 都落在固定时间点（可预期、可避开忙时）
- 不会再出现 `轮转(limit)` 的意外空窗
- 空窗时长不变，仍约 8 秒；轮转本身照旧由 `keepalive.sh --watch` 每 180s 那一轮里最多转一台

## 现实中的取舍

- 免费机无法调大 `maxRunMinutes`，所以只能「按时间主动重启」代替「被动撞上限」。
- 90 分钟一档 = 每天 16 次 8 秒空窗（约 0.1% 时间不在线）。如果对连续性更敏感，可以用更密的槽位（例如 60 分钟）；如果不介意偶发意外，保留默认 4 个槽位 + 20 分钟兜底也可。
- 库里的槽位是与 Worker 版 / Docker 版共用的同一套变量名（`INSTABOX_CYCLE_AT`），三端一致。

## 验证

```bash
journalctl -u instabox-keepalive -n 20 --no-pager | grep -E '轮转|续租'
# 看到「轮转(slot)」在整点/半点附近出现、且不再出现「轮转(limit)」即为生效
```
