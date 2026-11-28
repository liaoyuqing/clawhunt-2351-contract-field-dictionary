# 合同对象字段字典（会员空间平台）

文档版本 1.0.0｜字段总数 **41**｜机器可读源 `spec/contract_fields.py`

本文件由 `python scripts/build_md.py` 从 `spec/contract_fields.py` 生成，与 Excel 版 `dist/contract_field_dictionary.xlsx` 同源同版本；修改数据后重跑脚本即可复算，不要手改本文件。

## 1. 适用范围

「合同」对象用于承载会员入驻与会籍合同，覆盖三种合同类型：会籍（membership）、租赁（lease）、会籍加租赁（membership_lease）。
合同金额一律以**分**为单位的整数存储（`bigint`），不使用浮点或 `numeric` 存金额；税率单独用 `numeric(5,4)` 存小数。
所有业务表共用 7 个系统列：`id`、`org_id`、`site_id`、`created_at`、`created_by`、`updated_at`、`deleted_at`，本合同表同样具备。

## 2. 通用约定

| 约定项 | 取值 |
|---|---|
| 主键 | `id` UUIDv4，应用侧生成 |
| 租户隔离 | 所有读写强制带 `org_id`，缺失即拒绝（SYS-02） |
| 时间 | 一律 UTC 存储，接口层按 `Asia/Shanghai` 展示 |
| 软删除 | 只写 `deleted_at`，不物理删除；非空记录退出全部业务查询（SYS-04） |
| 金额 | `bigint`，单位分，不得为负；展示层除以 100 并保留两位小数 |
| 枚举 | 库内存英文常量，接口与文档同时给中文标签，禁止存中文 |
| 命名 | 列名 snake_case；接口字段与列名一致，避免映射层歧义 |

### 2.1 敏感级别定义

| 级别 | 含义与处置要求 |
|---|---|
| L1 | L1 低敏：系统元数据，可在内部系统间流转 |
| L2 | L2 内部：业务标识与条款文本，限本租户内查看 |
| L3 | L3 敏感：企业/个人可识别信息，导出需审批，界面脱敏展示 |
| L4 | L4 高敏：金额与联系方式，仅财务/合同角色可见，日志与导出全量脱敏 |

## 3. 字段清单

共 41 个字段，逐列给出数据类型、必填性、取值域、说明、敏感级别与关联校验规则。

| 序号 | 字段名（列名） | 中文名 | 数据类型 | 必填 | 取值域 / 格式 | 说明 | 敏感级别 | 校验规则 |
|---|---|---|---|---|---|---|---|---|
| 1 | `id` | 主键 | uuid | 是 | UUIDv4，36 字符小写文本 | 合同记录主键，全局唯一，由应用生成 | L1 | SYS-01 |
| 2 | `org_id` | 租户组织 | uuid | 是 | FK org(id)，非空 | 租户组织标识；任何读写语句都必须带此列条件 | L1 | SYS-02 |
| 3 | `site_id` | 会员空间场地 | uuid | 条件必填 | FK site(id)；contract_type 为 lease 或 membership_lease 时必填，membership 可空 | 合同对应的会员空间场地，租赁类合同的核心标的 | L1 | TYPE-01 |
| 4 | `created_at` | 创建时间 | timestamptz | 是 | UTC；ISO 8601 带时区 | 记录创建时间，由数据库默认值写入，不接受客户端赋值 | L1 | SYS-03 |
| 5 | `created_by` | 创建人 | uuid | 是 | FK user(id)；系统回写时为回写服务账号 | 创建人；手工录入时即录入人，扫描件核对时为复核人 | L2 | SYS-03 |
| 6 | `updated_at` | 更新时间 | timestamptz | 是 | UTC；ISO 8601 带时区 | 最后更新时间，由触发器维护，任何列变更都会刷新 | L1 | SYS-03 |
| 7 | `deleted_at` | 软删除时间 | timestamptz | 否 | NULL 表示未删除；非 NULL 为删除时刻（UTC） | 软删除标记；非空记录不进入业务查询、统计与签署，物理行保留 | L1 | SYS-04 |
| 8 | `contract_no` | 合同编号 | varchar(32) | 是 | 唯一；格式 HT-{YYYY}-{MB\|LE\|ML}-{6 位流水}，MB=会籍、LE=租赁、ML=会籍加租赁 | 合同业务编号，对外引用与原件归档目录均以此为准 | L2 | NO-01 |
| 9 | `contract_type` | 合同类型 | varchar(16) | 是 | membership 会籍 / lease 租赁 / membership_lease 会籍加租赁 | 决定必填字段集合与计价方式；含租赁分量时必须提供 site_id 与租期条款 | L2 | TYPE-01 |
| 10 | `contract_status` | 合同状态 | varchar(16) | 是 | draft 草稿 / pending_sign 待签署 / active 生效中 / expired 已到期 / terminated 已终止 | 合同生命周期状态；与电子签状态解耦，签署完成只推动本列走向 active | L2 | STATUS-01 |
| 11 | `version_no` | 版本号 | smallint | 是 | 1 至 999，默认 1 | 合同版本号；金额、条款、期限任一变更即加 1，旧版本留存只读快照 | L2 | VER-01 |
| 12 | `party_a_name` | 甲方名称 | varchar(128) | 是 | 企业全称，2 至 128 字符，不含首尾空白 | 甲方（会员空间运营方）名称，须与电子签签署主体逐字一致 | L2 | PARTY-01 |
| 13 | `party_a_uscc` | 甲方统一社会信用代码 | char(18) | 是 | 18 位；字符集 0-9 与 A-Z，不含 I、O、S、V、Z；末位校验码按 GB 32100-2015 | 甲方统一社会信用代码，用于签署主体核验与开票 | L3 | USCC-01 |
| 14 | `party_b_name` | 乙方名称 | varchar(128) | 是 | 企业全称，2 至 128 字符 | 乙方（会员企业）名称，须与会员档案名称一致 | L2 | PARTY-02 |
| 15 | `party_b_uscc` | 乙方统一社会信用代码 | char(18) | 是 | 同 party_a_uscc 的校验规则 | 乙方统一社会信用代码；与会员档案不一致时转人工复核并留痕 | L3 | USCC-01 |
| 16 | `party_b_contact_name` | 乙方联系人 | varchar(64) | 是 | 2 至 32 字符 | 乙方签约联系人姓名 | L3 | PII-01 |
| 17 | `party_b_contact_phone` | 乙方联系电话 | varchar(32) | 是 | 11 位大陆手机号，或 E.164 格式（加号开头，总长不超过 16） | 乙方签约联系电话；列表与导出脱敏为前 3 位加后 4 位，中间以 4 个星号代替 | L4 | PII-01 |
| 18 | `party_b_contact_email` | 乙方联系邮箱 | varchar(128) | 否 | RFC 5322 邮箱，最长 128 字符 | 乙方联系邮箱，用于签署通知与对账单送达 | L3 | PII-01 |
| 19 | `sign_date` | 签约日期 | date | 是 | YYYY-MM-DD；不得晚于录入当日，不得早于合同创建日 | 签约日期，取最后一方完成签署之日；纸签合同取双方签章日 | L2 | DATE-02 |
| 20 | `service_start_date` | 服务开始日期 | date | 是 | YYYY-MM-DD | 服务起始日期；合同状态 active 的生效起点，允许早于签约日（补签场景） | L2 | DATE-01 |
| 21 | `service_end_date` | 服务结束日期 | date | 是 | YYYY-MM-DD；须晚于 service_start_date，跨度不超过 10 年 | 服务结束日期；会籍类默认 12 个月，租赁类按租期填写 | L2 | DATE-01 |
| 22 | `amount_tax_inclusive` | 含税金额 | bigint | 是 | 整数分，大于等于 0，上限 10000000000000（即 1000 亿元） | 含税总金额（分）；合同金额唯一权威值，报价与收款均以此为勾稽基准 | L4 | AMT-01 |
| 23 | `amount_tax_exclusive` | 不含税金额 | bigint | 是 | 整数分，大于等于 0，且不超过含税金额 | 不含税金额（分）；与含税金额、税率满足勾稽规则 AMT-01 | L4 | AMT-01 |
| 24 | `tax_rate` | 税率 | numeric(5,4) | 是 | 取值集 0.0000、0.0300、0.0600、0.0900、0.1300；0.0600 表示 6% | 增值税税率，以小数而非百分数存储，避免 6 与 0.06 混淆 | L2 | AMT-01 |
| 25 | `tax_amount` | 税额 | bigint | 是（计算列） | 整数分，大于等于 0 | 税额（分），等于含税金额减不含税金额；由应用层计算写入，不接受手工录入 | L4 | AMT-01 |
| 26 | `payment_nodes` | 付款节点 | jsonb | 是 | 数组，1 至 12 个节点；每项含 seq 序号、trigger 触发条件、due_date 应付日期、ratio_bp 比例基点、amount_cents 节点金额（分） | 付款节点计划；各节点金额之和须等于含税金额，比例基点之和须等于 10000 | L4 | PAY-01 |
| 27 | `quote_id` | 关联报价单主键 | uuid | 否 | FK quote(id)；续约合同与直签合同可空 | 关联报价单主键；金额与条款以报价单为来源，变更需重新走审批 | L2 | QUOTE-01 |
| 28 | `quote_no` | 关联报价单编号 | varchar(32) | 否 | 报价单编号，最长 32 字符 | 报价单编号的冗余快照；报价单后续改版不影响已签合同文本 | L2 | QUOTE-01 |
| 29 | `esign_status` | 电子签状态 | varchar(16) | 是 | not_initiated 未发起 / signing 签署中 / signed 已签署 / revoked 已撤销；默认 not_initiated | 电子签独立状态机，只允许 ESIGN_TRANSITIONS 中列明的流转 | L2 | ESIGN-01 |
| 30 | `esign_flow_id` | 电子签流程实例号 | varchar(64) | 条件必填 | 1 至 64 字符；esign_status 为 signing 或 signed 时必填 | 电子签服务商流程实例号，用于回调幂等与对账 | L3 | ESIGN-02 |
| 31 | `esign_signed_at` | 电子签完成时间 | timestamptz | 条件必填 | UTC；esign_status 为 signed 时必填，且不得晚于 sign_date 加 1 天 | 最后一方完成签署的时间；回调验签通过后写入 | L2 | ESIGN-03 |
| 32 | `esign_revoked_at` | 电子签撤销时间 | timestamptz | 条件必填 | UTC；esign_status 为 revoked 时必填 | 撤销时刻，用于审计追溯 | L2 | ESIGN-03 |
| 33 | `esign_revoke_reason` | 电子签撤销原因 | varchar(200) | 条件必填 | 10 至 200 字符；esign_status 为 revoked 时必填 | 撤销原因，撤销动作必须留痕，不允许静默撤销 | L2 | ESIGN-04 |
| 34 | `original_object_key` | 原件存储路径 | varchar(512) | 条件必填 | 仅对象键，禁止 http 或 https 前缀；格式 contracts/{org_id}/{YYYY}/{contract_no}/{sha256 前 16 位}.pdf | 合同原件在对象存储中的路径（键）；只存路径不存公开链接，访问时临时签名，详见对象存储章节 | L3 | OBJ-01 |
| 35 | `original_sha256` | 原件哈希 | char(64) | 条件必填 | 64 位小写十六进制；与 original_object_key 同时存在 | 原件哈希，用于完整性校验与重复件识别 | L2 | OBJ-03 |
| 36 | `original_size_bytes` | 原件字节数 | bigint | 条件必填 | 大于 0，上限 52428800（50 MiB） | 原件字节数，用于配额校验与下载前预检 | L1 | OBJ-03 |
| 37 | `renewal_summary` | 续约条款摘要 | text | 是 | 10 至 2000 字符纯文本，不得含换行以外的控制字符 | 续约条款摘要：续约窗口、涨幅上限、通知方式与默认续约规则 | L2 | TEXT-01 |
| 38 | `breach_summary` | 违约条款摘要 | text | 是 | 10 至 2000 字符纯文本 | 违约条款摘要：违约金计算基数、逾期天数口径、解除条件 | L2 | TEXT-01 |
| 39 | `entry_mode` | 录入方式 | varchar(16) | 是 | esign_callback 电子签回写 / scan_ocr_review 扫描件识别后核对 / manual 手工 | 录入方式，决定 entry_source_ref 的取值来源与是否强制复核 | L2 | ENTRY-01 |
| 40 | `entry_source_ref` | 录入来源凭证 | varchar(256) | 条件必填 | entry_mode 为 esign_callback 时为回写批次号；为 scan_ocr_review 时为扫描件对象键；manual 时为空 | 录入来源凭证，可回溯到原始回写批次或扫描件，支撑审计 | L3 | ENTRY-02 |
| 41 | `remark` | 备注 | text | 否 | 最长 500 字符 | 内部备注，不对外展示，不进入合同正文 | L2 | TEXT-01 |

## 4. 校验规则

规则编号与字段清单最后一列一一对应；`阻断` 表示拒绝保存，`告警` 表示入库但置复核标记。

| 规则编号 | 名称 | 判定表达式 | 级别 |
|---|---|---|---|
| SYS-01 | 主键唯一 | id 为 UUIDv4，同一 org_id 内唯一 | 阻断 |
| SYS-02 | 租户隔离 | 任何读写语句必须带 org_id 条件，缺失即拒绝 | 阻断 |
| SYS-03 | 时间戳只读 | created_at、updated_at、created_by 由系统写入，客户端传值一律忽略 | 阻断 |
| SYS-04 | 软删除 | deleted_at 非空的记录不参与列表、统计、签署与导出 | 阻断 |
| NO-01 | 合同编号格式 | 必须匹配 ^HT-[0-9]{4}-(MB\|LE\|ML)-[0-9]{6}$，且全表唯一 | 阻断 |
| TYPE-01 | 类型与场地联动 | contract_type 为 lease 或 membership_lease 时 site_id 必填；为 membership 时 site_id 允许为空 | 阻断 |
| STATUS-01 | 状态与签署联动 | esign_status 变为 signed 时 contract_status 只能从 pending_sign 变为 active，不得跳过 pending_sign | 阻断 |
| VER-01 | 版本递增 | 金额、日期、条款摘要任一变更时 version_no 必须加 1，且旧版本只读 | 阻断 |
| PARTY-01 | 甲方主体一致 | party_a_name 与 party_a_uscc 必须与签署主体档案逐字一致，含全角半角差异视为不一致 | 阻断 |
| PARTY-02 | 乙方主体一致 | party_b_name 与会员档案名称一致；不一致时置复核标记并要求上传佐证 | 告警转人工 |
| PII-01 | 联系方式脱敏 | 联系电话在列表、导出与日志中只保留前 3 位与后 4 位；联系人姓名在非合同角色界面只显示姓氏 | 阻断 |
| USCC-01 | 统一社会信用代码校验 | 长度 18；前 17 位字符集为 0-9 与 A-Z 去掉 I、O、S、V、Z；第 18 位校验码按 GB 32100-2015 加权算法计算，不通过即拒绝保存 | 阻断 |
| DATE-01 | 服务期合法 | service_end_date 必须晚于 service_start_date，跨度不超过 10 年 | 阻断 |
| DATE-02 | 签约日期合法 | sign_date 不得晚于录入当日，不得早于 created_at 的日期部分 | 阻断 |
| AMT-01 | 金额勾稽 | 不含税金额等于含税金额除以 1 加税率后四舍五入取整；税额等于含税金额减不含税金额；三者允许 1 分以内舍入误差，超出即拒绝 | 阻断 |
| PAY-01 | 付款节点勾稽 | payment_nodes 节点数 1 至 12；ratio_bp 合计等于 10000；amount_cents 合计等于 amount_tax_inclusive；due_date 不得晚于 service_end_date | 阻断 |
| QUOTE-01 | 报价单引用 | quote_id 非空时必须存在于同 org_id；quote_no 与报价单当前编号一致，改版后保留快照值 | 告警 |
| ESIGN-01 | 电子签状态机 | 只允许 ESIGN_TRANSITIONS 中 from 与 to 的组合；其余组合一律拒绝；禁止直接 UPDATE 该列，只能通过状态迁移接口 | 阻断 |
| ESIGN-02 | 流程实例号必填 | esign_status 为 signing 或 signed 时 esign_flow_id 不得为空 | 阻断 |
| ESIGN-03 | 签署与撤销时间必填 | esign_status 为 signed 时 esign_signed_at 必填；为 revoked 时 esign_revoked_at 必填 | 阻断 |
| ESIGN-04 | 撤销留痕 | 任何进入 revoked 的迁移必须携带 esign_revoke_reason，长度 10 至 200 字符 | 阻断 |
| OBJ-01 | 原件只存对象键 | original_object_key 不得以 http 或 https 开头，不得包含问号与井号查询片段；数据库 CHECK 约束该列不得匹配 http 前缀 | 阻断 |
| OBJ-02 | 禁止公开链接 | 任何表、接口与日志均不得持久化公开可访问的原件地址；对外只返回短时签名地址且不入库 | 阻断 |
| OBJ-03 | 原件完整性 | original_sha256 与 original_size_bytes 须与上传对象一致；对象键中的哈希前缀须等于 original_sha256 前 16 位 | 阻断 |
| TEXT-01 | 文本长度与字符集 | 条款摘要类字段去除首尾空白后长度须在区间内；禁止表情符号与不可见控制字符 | 阻断 |
| ENTRY-01 | 录入方式枚举 | entry_mode 只允许 esign_callback、scan_ocr_review、manual 三个值 | 阻断 |
| ENTRY-02 | 来源凭证 | entry_mode 非 manual 时 entry_source_ref 必填；scan_ocr_review 必须同时记录复核人 created_by | 阻断 |

### 4.1 关键规则的可执行实现

规则不是纸面文字：`spec/validators.py` 提供与规则同名的判定函数，`tests/test_rules.py` 逐条断言其正反例。

```python
USCC_CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"  # 31 chars, I O S V Z excluded
USCC_WEIGHTS = [1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28]

def uscc_check_char(first17: str) -> str:
    total = 0
    for idx, ch in enumerate(first17):
        total += USCC_CHARSET.find(ch) * USCC_WEIGHTS[idx]
    return USCC_CHARSET[(31 - total % 31) % 31]

def check_object_key(key: str) -> str:
    if key.startswith("http://") or key.startswith("https://"):
        raise RuleViolation("OBJ-01", "object key must not be a URL")
    if "?" in key or "#" in key:
        raise RuleViolation("OBJ-01", "object key must not carry query or fragment")
    return key
```

## 5. 电子签状态枚举

共 4 个状态，库内以英文常量存储，`terminal=True` 表示终态（不再流转）。

| 枚举值 | 中文名 | 终态 | 定义 |
|---|---|---|---|
| not_initiated | 未发起 | 否 | 合同已建档但尚未调用电子签服务；新合同的默认值 |
| signing | 签署中 | 否 | 签署流程已创建，至少一方待签或已签未全；流程实例号 esign_flow_id 必填 |
| signed | 已签署 | 是 | 全部签署方完成签署且回调验签通过；esign_signed_at 必填，原件已归档 |
| revoked | 已撤销 | 是 | 签署被发起方撤销或流程超时作废；esign_revoked_at 与 esign_revoke_reason 必填 |

### 5.1 状态流转条件

表内 4 个状态共 6 条迁移定义，其中 4 条允许、2 条为显式禁止（用于说明为什么不能回流与复用）。

| 起始状态 | 目标状态 | 动作 | 流转条件（guard） | 副作用 |
|---|---|---|---|---|
| not_initiated | signing | 发起签署 | contract_status 为 draft 或 pending_sign；甲乙双方统一社会信用代码均通过 GB 32100-2015 校验；含税金额大于 0；付款节点比例基点合计等于 10000；待签版原件已生成并通过哈希校验 | 创建签章流程，回写 esign_flow_id，contract_status 置为 pending_sign |
| signing | signed | 全部签署完成 | 电子签服务商回调经签名验签通过；全部签署方状态为已完成；回调中的合同编号与 esign_flow_id 与本记录一致（幂等键为 flow_id 加回调序号） | 写入 esign_signed_at；归档已签原件并回写原件三列（路径、哈希、字节数）；contract_status 置为 active |
| signing | revoked | 签署中撤销 | 至少一方仍未签署；操作人具备合同撤销权限；撤销原因已填写且长度不少于 10 字符 | 终止签章流程；写入 esign_revoked_at 与 esign_revoke_reason；contract_status 置为 terminated；原件保留只读 |
| not_initiated | revoked | 发起前作废 | 从未创建过签章流程（esign_flow_id 为空）；合同为草稿或录入错误 | 写入撤销原因与时间；保留记录以便审计，不物理删除 |
| signed | signing | 禁止回流 | 不允许。已签署合同不得退回签署中；如需变更，新建 version_no 加 1 的合同版本并重新发起 | 旧版本置为只读快照，esign_status 保持 signed 以留痕 |
| revoked | signing | 禁止复用 | 不允许在原记录上重新发起；须新建合同版本，version_no 加 1，esign_status 从 not_initiated 重新开始 | 原记录永久保持 revoked，作为撤销留痕 |

流转图的文字版（Mermaid 源，便于贴进评审材料）：

```mermaid
stateDiagram-v2
    [*] --> not_initiated
    not_initiated --> signing: 发起签署（主体/金额/节点校验通过）
    not_initiated --> revoked: 发起前作废（留原因）
    signing --> signed: 全部签署完成且回调验签通过
    signing --> revoked: 签署中撤销（未全签、有权限、填原因）
    signed --> [*]
    revoked --> [*]
```

约束（ESIGN-01）：`esign_status` 不允许被普通 UPDATE 改写，只能调用状态迁移接口；接口按上表做白名单校验，
表外组合（如 `signed` 直接回到 `signing`）一律返回 409 并记录审计日志。

## 6. 原件存储与访问（只存对象存储路径，不存公开链接）

### 6.1 存储约定

| 项 | 约定 |
|---|---|
| 存储位置 | 私有对象存储桶，桶策略为禁止匿名读，不开启公共读 |
| 库内字段 | `original_object_key` 只存**对象键**，形如 `contracts/{org_id}/{YYYY}/{contract_no}/{sha256 前 16 位}.pdf` |
| 禁止内容 | 不得存 `http://` / `https://` 开头的地址、不得存带 `?` 或 `#` 的签名地址、不得存 CDN 公开地址 |
| 完整性 | 同时存 `original_sha256` 与 `original_size_bytes`，上传后回读校验，不一致即回滚 |
| 生命周期 | 已签署原件保留期不少于合同终止后 5 年；撤销合同的原件同样保留只读 |

数据库侧的兜底约束（PostgreSQL）：

```sql
ALTER TABLE contract ADD CONSTRAINT ck_contract_object_key_not_url
  CHECK (original_object_key IS NULL OR (
    original_object_key NOT LIKE "http://%" AND
    original_object_key NOT LIKE "https://%" AND
    position("?" in original_object_key) = 0 AND
    position("#" in original_object_key) = 0));
```

### 6.2 访问方式：临时签名，签名不入库

1. 用户在前端点「查看原件」，后端先校验会话身份、`org_id` 与合同查看权限。
2. 后端用只有服务端持有的签名密钥（从环境变量读取）对 `对象键 + 过期时间戳` 计算 HMAC-SHA256 签名，生成有效期 **300 秒**（上限 900 秒）的临时地址。
3. 临时地址一次性返回给调用方，**不写库、不写日志、不进缓存**；接口响应头带 `Cache-Control: no-store`。
4. 对象存储侧校验签名与过期时间，过期即拒绝；访问行为记入审计日志（只记对象键的脱敏形式与访问者，不记签名串）。

签名实现（`spec/presign.py`，签名密钥由环境变量提供，示例只用占位值）：

```python
def presign(self, key: str, ttl_seconds: int = 300) -> PresignedLink:
    if key.startswith("http://") or key.startswith("https://"):
        raise ValueError("presign expects an object key, not a URL")
    if not 1 <= ttl_seconds <= 900:
        raise ValueError("ttl must be between 1 and 900 seconds")
    expires_at = int(self._clock()) + ttl_seconds
    return PresignedLink(key=key, expires_at=expires_at,
                         signature=self._sign(key, expires_at), ttl_seconds=ttl_seconds)
```

### 6.3 反例（必须被拒绝）

| 输入 | 结果 | 命中的规则 |
|---|---|---|
| `https://files.example.test/c/HT-2026-MB-000123.pdf` | 拒绝 | OBJ-01 原件只存对象键 |
| `contracts/.../x.pdf?X-Amz-Signature=...` | 拒绝 | OBJ-01 不得携带查询片段 |
| `contracts/.../x.pdf` 但 `original_sha256` 为空 | 拒绝 | OBJ-03 原件完整性 |

## 7. 录入方式

| 枚举值 | 中文 | 来源凭证 `entry_source_ref` | 复核要求 |
|---|---|---|---|
| `esign_callback` | 电子签回写 | 回写批次号 | 系统自动校验回调签名，无需人工复核 |
| `scan_ocr_review` | 扫描件识别后核对 | 扫描件对象键 | **必须**人工逐项核对金额、日期、主体，`created_by` 记录复核人 |
| `manual` | 手工 | 可空（建议填工单号） | 金额或期限变更时走二次审批 |

## 8. 与其它工单的对接点

| 对接对象 | 方向 | 约定 |
|---|---|---|
| 会员档案 | 读 | `party_b_name` / `party_b_uscc` 与会员档案比对，不一致转复核（PARTY-02） |
| 报价单 | 读 | `quote_id` / `quote_no` 引用；报价单改版不回写已签合同 |
| 电子签服务 | 双向 | 发起签署写 `esign_flow_id`；回调按 `flow_id + 序号` 幂等 |
| 对象存储 | 写/读 | 只传对象键；读取一律现签临时地址 |
| 财务对账 | 读 | 以 `amount_tax_inclusive` 与 `payment_nodes` 为唯一口径 |

本单为字典与枚举初稿，不含接口实现；对接未落地时以本文档的字段名与枚举值为准，可先按此建表与写 mock。
