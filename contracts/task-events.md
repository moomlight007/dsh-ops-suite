# 契约 2：task-events（上下文裁剪 → 调度中枢）

**方向**：lean-context 的每次裁剪 → dispatch-hub 的事件表。

## 形状

裁剪后写一条事件，`kind = "context-trim"`：

```json
{ "kind": "context-trim", "taskId": "task_xxx", "workerId": "lead",
  "payload": { "tools": 40, "chars": 41721, "toolsBefore": 234, "charsBefore": 187817, "ratio": 0.18 } }
```

## 为什么要有

现在 lean-context 的收益只有静态对比（40 vs 234 个工具）。缺的是**按任务的实际曲线**：哪些任务真的省了、哪些任务因为裁剪反而多调了几次工具。没有这个数，「省下来」永远只是估计。

## 约束

- 只追加，不修改历史事件；
- `taskId` 可为空（不属于任何任务的普通裁剪也要记）；
- ratio = chars / charsBefore，保留三位小数，不做四舍五入重算。

## 验收

- 同一任务连续三次裁剪，能在 `hub events --task <id>` 里看到三条递增/递减记录；
- 统计口径可复算：把 payload 里的数代回 ratio 公式必须一致。
