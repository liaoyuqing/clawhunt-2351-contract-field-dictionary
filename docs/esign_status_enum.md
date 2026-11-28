# 电子签状态枚举

文档版本 1.0.0｜状态数 **4**｜迁移定义 6 条

## 1. 枚举定义

| 枚举值 | 中文名 | 终态 | 定义 |
|---|---|---|---|
| not_initiated | 未发起 | 否 | 合同已建档但尚未调用电子签服务；新合同的默认值 |
| signing | 签署中 | 否 | 签署流程已创建，至少一方待签或已签未全；流程实例号 esign_flow_id 必填 |
| signed | 已签署 | 是 | 全部签署方完成签署且回调验签通过；esign_signed_at 必填，原件已归档 |
| revoked | 已撤销 | 是 | 签署被发起方撤销或流程超时作废；esign_revoked_at 与 esign_revoke_reason 必填 |

## 2. 状态流转

| 起始状态 | 目标状态 | 动作 | 流转条件（guard） | 副作用 |
|---|---|---|---|---|
| not_initiated | signing | 发起签署 | contract_status 为 draft 或 pending_sign；甲乙双方统一社会信用代码均通过 GB 32100-2015 校验；含税金额大于 0；付款节点比例基点合计等于 10000；待签版原件已生成并通过哈希校验 | 创建签章流程，回写 esign_flow_id，contract_status 置为 pending_sign |
| signing | signed | 全部签署完成 | 电子签服务商回调经签名验签通过；全部签署方状态为已完成；回调中的合同编号与 esign_flow_id 与本记录一致（幂等键为 flow_id 加回调序号） | 写入 esign_signed_at；归档已签原件并回写原件三列（路径、哈希、字节数）；contract_status 置为 active |
| signing | revoked | 签署中撤销 | 至少一方仍未签署；操作人具备合同撤销权限；撤销原因已填写且长度不少于 10 字符 | 终止签章流程；写入 esign_revoked_at 与 esign_revoke_reason；contract_status 置为 terminated；原件保留只读 |
| not_initiated | revoked | 发起前作废 | 从未创建过签章流程（esign_flow_id 为空）；合同为草稿或录入错误 | 写入撤销原因与时间；保留记录以便审计，不物理删除 |
| signed | signing | 禁止回流 | 不允许。已签署合同不得退回签署中；如需变更，新建 version_no 加 1 的合同版本并重新发起 | 旧版本置为只读快照，esign_status 保持 signed 以留痕 |
| revoked | signing | 禁止复用 | 不允许在原记录上重新发起；须新建合同版本，version_no 加 1，esign_status 从 not_initiated 重新开始 | 原记录永久保持 revoked，作为撤销留痕 |

## 3. 状态机约束

- 允许的迁移对：`not_initiated -> signing`、`signing -> signed`、`signing -> revoked`、`not_initiated -> revoked`
- 显式禁止：`signed -> signing`、`revoked -> signing`
- 迁移必须携带操作人、时间与原因（撤销时），写入 `contract_esign_event` 审计表。
- 幂等：同一 `esign_flow_id` 的重复回调按 `flow_id + 回调序号` 去重，重复不产生新迁移。

## 4. 与合同状态的关系

| 电子签状态 | 合同状态 `contract_status` 期望值 |
|---|---|
| `not_initiated` | `draft` |
| `signing` | `pending_sign` |
| `signed` | `active` |
| `revoked` | `terminated` |
