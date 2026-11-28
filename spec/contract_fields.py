"""Contract object field dictionary - single source of truth.

Both the Markdown deliverable (docs/contract_field_dictionary.md) and the Excel
deliverable (dist/contract_field_dictionary.xlsx) are rendered from this data,
so the two formats cannot drift apart.
"""

SPEC_VERSION = "1.0.0"

# Sensitivity legend
SENSITIVITY = {
    "L1": "L1 低敏：系统元数据，可在内部系统间流转",
    "L2": "L2 内部：业务标识与条款文本，限本租户内查看",
    "L3": "L3 敏感：企业/个人可识别信息，导出需审批，界面脱敏展示",
    "L4": "L4 高敏：金额与联系方式，仅财务/合同角色可见，日志与导出全量脱敏",
}

# (column, label_zh, data_type, required, value_domain, description, sensitivity, rule_id)
FIELDS = [
    ("id", "主键", "uuid", "是", "UUIDv4，36 字符小写文本", "合同记录主键，全局唯一，由应用生成", "L1", "SYS-01"),
    ("org_id", "租户组织", "uuid", "是", "FK org(id)，非空", "租户组织标识；任何读写语句都必须带此列条件", "L1", "SYS-02"),
    ("site_id", "会员空间场地", "uuid", "条件必填", "FK site(id)；contract_type 为 lease 或 membership_lease 时必填，membership 可空", "合同对应的会员空间场地，租赁类合同的核心标的", "L1", "TYPE-01"),
    ("created_at", "创建时间", "timestamptz", "是", "UTC；ISO 8601 带时区", "记录创建时间，由数据库默认值写入，不接受客户端赋值", "L1", "SYS-03"),
    ("created_by", "创建人", "uuid", "是", "FK user(id)；系统回写时为回写服务账号", "创建人；手工录入时即录入人，扫描件核对时为复核人", "L2", "SYS-03"),
    ("updated_at", "更新时间", "timestamptz", "是", "UTC；ISO 8601 带时区", "最后更新时间，由触发器维护，任何列变更都会刷新", "L1", "SYS-03"),
    ("deleted_at", "软删除时间", "timestamptz", "否", "NULL 表示未删除；非 NULL 为删除时刻（UTC）", "软删除标记；非空记录不进入业务查询、统计与签署，物理行保留", "L1", "SYS-04"),
    ("contract_no", "合同编号", "varchar(32)", "是", "唯一；格式 HT-{YYYY}-{MB|LE|ML}-{6 位流水}，MB=会籍、LE=租赁、ML=会籍加租赁", "合同业务编号，对外引用与原件归档目录均以此为准", "L2", "NO-01"),
    ("contract_type", "合同类型", "varchar(16)", "是", "membership 会籍 / lease 租赁 / membership_lease 会籍加租赁", "决定必填字段集合与计价方式；含租赁分量时必须提供 site_id 与租期条款", "L2", "TYPE-01"),
    ("contract_status", "合同状态", "varchar(16)", "是", "draft 草稿 / pending_sign 待签署 / active 生效中 / expired 已到期 / terminated 已终止", "合同生命周期状态；与电子签状态解耦，签署完成只推动本列走向 active", "L2", "STATUS-01"),
    ("version_no", "版本号", "smallint", "是", "1 至 999，默认 1", "合同版本号；金额、条款、期限任一变更即加 1，旧版本留存只读快照", "L2", "VER-01"),
    ("party_a_name", "甲方名称", "varchar(128)", "是", "企业全称，2 至 128 字符，不含首尾空白", "甲方（会员空间运营方）名称，须与电子签签署主体逐字一致", "L2", "PARTY-01"),
    ("party_a_uscc", "甲方统一社会信用代码", "char(18)", "是", "18 位；字符集 0-9 与 A-Z，不含 I、O、S、V、Z；末位校验码按 GB 32100-2015", "甲方统一社会信用代码，用于签署主体核验与开票", "L3", "USCC-01"),
    ("party_b_name", "乙方名称", "varchar(128)", "是", "企业全称，2 至 128 字符", "乙方（会员企业）名称，须与会员档案名称一致", "L2", "PARTY-02"),
    ("party_b_uscc", "乙方统一社会信用代码", "char(18)", "是", "同 party_a_uscc 的校验规则", "乙方统一社会信用代码；与会员档案不一致时转人工复核并留痕", "L3", "USCC-01"),
    ("party_b_contact_name", "乙方联系人", "varchar(64)", "是", "2 至 32 字符", "乙方签约联系人姓名", "L3", "PII-01"),
    ("party_b_contact_phone", "乙方联系电话", "varchar(32)", "是", "11 位大陆手机号，或 E.164 格式（加号开头，总长不超过 16）", "乙方签约联系电话；列表与导出脱敏为前 3 位加后 4 位，中间以 4 个星号代替", "L4", "PII-01"),
    ("party_b_contact_email", "乙方联系邮箱", "varchar(128)", "否", "RFC 5322 邮箱，最长 128 字符", "乙方联系邮箱，用于签署通知与对账单送达", "L3", "PII-01"),
    ("sign_date", "签约日期", "date", "是", "YYYY-MM-DD；不得晚于录入当日，不得早于合同创建日", "签约日期，取最后一方完成签署之日；纸签合同取双方签章日", "L2", "DATE-02"),
    ("service_start_date", "服务开始日期", "date", "是", "YYYY-MM-DD", "服务起始日期；合同状态 active 的生效起点，允许早于签约日（补签场景）", "L2", "DATE-01"),
    ("service_end_date", "服务结束日期", "date", "是", "YYYY-MM-DD；须晚于 service_start_date，跨度不超过 10 年", "服务结束日期；会籍类默认 12 个月，租赁类按租期填写", "L2", "DATE-01"),
    ("amount_tax_inclusive", "含税金额", "bigint", "是", "整数分，大于等于 0，上限 10000000000000（即 1000 亿元）", "含税总金额（分）；合同金额唯一权威值，报价与收款均以此为勾稽基准", "L4", "AMT-01"),
    ("amount_tax_exclusive", "不含税金额", "bigint", "是", "整数分，大于等于 0，且不超过含税金额", "不含税金额（分）；与含税金额、税率满足勾稽规则 AMT-01", "L4", "AMT-01"),
    ("tax_rate", "税率", "numeric(5,4)", "是", "取值集 0.0000、0.0300、0.0600、0.0900、0.1300；0.0600 表示 6%", "增值税税率，以小数而非百分数存储，避免 6 与 0.06 混淆", "L2", "AMT-01"),
    ("tax_amount", "税额", "bigint", "是（计算列）", "整数分，大于等于 0", "税额（分），等于含税金额减不含税金额；由应用层计算写入，不接受手工录入", "L4", "AMT-01"),
    ("payment_nodes", "付款节点", "jsonb", "是", "数组，1 至 12 个节点；每项含 seq 序号、trigger 触发条件、due_date 应付日期、ratio_bp 比例基点、amount_cents 节点金额（分）", "付款节点计划；各节点金额之和须等于含税金额，比例基点之和须等于 10000", "L4", "PAY-01"),
    ("quote_id", "关联报价单主键", "uuid", "否", "FK quote(id)；续约合同与直签合同可空", "关联报价单主键；金额与条款以报价单为来源，变更需重新走审批", "L2", "QUOTE-01"),
    ("quote_no", "关联报价单编号", "varchar(32)", "否", "报价单编号，最长 32 字符", "报价单编号的冗余快照；报价单后续改版不影响已签合同文本", "L2", "QUOTE-01"),
    ("esign_status", "电子签状态", "varchar(16)", "是", "not_initiated 未发起 / signing 签署中 / signed 已签署 / revoked 已撤销；默认 not_initiated", "电子签独立状态机，只允许 ESIGN_TRANSITIONS 中列明的流转", "L2", "ESIGN-01"),
    ("esign_flow_id", "电子签流程实例号", "varchar(64)", "条件必填", "1 至 64 字符；esign_status 为 signing 或 signed 时必填", "电子签服务商流程实例号，用于回调幂等与对账", "L3", "ESIGN-02"),
    ("esign_signed_at", "电子签完成时间", "timestamptz", "条件必填", "UTC；esign_status 为 signed 时必填，且不得晚于 sign_date 加 1 天", "最后一方完成签署的时间；回调验签通过后写入", "L2", "ESIGN-03"),
    ("esign_revoked_at", "电子签撤销时间", "timestamptz", "条件必填", "UTC；esign_status 为 revoked 时必填", "撤销时刻，用于审计追溯", "L2", "ESIGN-03"),
    ("esign_revoke_reason", "电子签撤销原因", "varchar(200)", "条件必填", "10 至 200 字符；esign_status 为 revoked 时必填", "撤销原因，撤销动作必须留痕，不允许静默撤销", "L2", "ESIGN-04"),
    ("original_object_key", "原件存储路径", "varchar(512)", "条件必填", "仅对象键，禁止 http 或 https 前缀；格式 contracts/{org_id}/{YYYY}/{contract_no}/{sha256 前 16 位}.pdf", "合同原件在对象存储中的路径（键）；只存路径不存公开链接，访问时临时签名，详见对象存储章节", "L3", "OBJ-01"),
    ("original_sha256", "原件哈希", "char(64)", "条件必填", "64 位小写十六进制；与 original_object_key 同时存在", "原件哈希，用于完整性校验与重复件识别", "L2", "OBJ-03"),
    ("original_size_bytes", "原件字节数", "bigint", "条件必填", "大于 0，上限 52428800（50 MiB）", "原件字节数，用于配额校验与下载前预检", "L1", "OBJ-03"),
    ("renewal_summary", "续约条款摘要", "text", "是", "10 至 2000 字符纯文本，不得含换行以外的控制字符", "续约条款摘要：续约窗口、涨幅上限、通知方式与默认续约规则", "L2", "TEXT-01"),
    ("breach_summary", "违约条款摘要", "text", "是", "10 至 2000 字符纯文本", "违约条款摘要：违约金计算基数、逾期天数口径、解除条件", "L2", "TEXT-01"),
    ("entry_mode", "录入方式", "varchar(16)", "是", "esign_callback 电子签回写 / scan_ocr_review 扫描件识别后核对 / manual 手工", "录入方式，决定 entry_source_ref 的取值来源与是否强制复核", "L2", "ENTRY-01"),
    ("entry_source_ref", "录入来源凭证", "varchar(256)", "条件必填", "entry_mode 为 esign_callback 时为回写批次号；为 scan_ocr_review 时为扫描件对象键；manual 时为空", "录入来源凭证，可回溯到原始回写批次或扫描件，支撑审计", "L3", "ENTRY-02"),
    ("remark", "备注", "text", "否", "最长 500 字符", "内部备注，不对外展示，不进入合同正文", "L2", "TEXT-01"),
]

# 电子签状态枚举（4 个）
# (code, label_zh, terminal, description)
ESIGN_STATES = [
    ("not_initiated", "未发起", False, "合同已建档但尚未调用电子签服务；新合同的默认值"),
    ("signing", "签署中", False, "签署流程已创建，至少一方待签或已签未全；流程实例号 esign_flow_id 必填"),
    ("signed", "已签署", True, "全部签署方完成签署且回调验签通过；esign_signed_at 必填，原件已归档"),
    ("revoked", "已撤销", True, "签署被发起方撤销或流程超时作废；esign_revoked_at 与 esign_revoke_reason 必填"),
]

# (from_state, to_state, action, guard, side_effect)
ESIGN_TRANSITIONS = [
    ("not_initiated", "signing", "发起签署", "contract_status 为 draft 或 pending_sign；甲乙双方统一社会信用代码均通过 GB 32100-2015 校验；含税金额大于 0；付款节点比例基点合计等于 10000；待签版原件已生成并通过哈希校验", "创建签章流程，回写 esign_flow_id，contract_status 置为 pending_sign"),
    ("signing", "signed", "全部签署完成", "电子签服务商回调经签名验签通过；全部签署方状态为已完成；回调中的合同编号与 esign_flow_id 与本记录一致（幂等键为 flow_id 加回调序号）", "写入 esign_signed_at；归档已签原件并回写原件三列（路径、哈希、字节数）；contract_status 置为 active"),
    ("signing", "revoked", "签署中撤销", "至少一方仍未签署；操作人具备合同撤销权限；撤销原因已填写且长度不少于 10 字符", "终止签章流程；写入 esign_revoked_at 与 esign_revoke_reason；contract_status 置为 terminated；原件保留只读"),
    ("not_initiated", "revoked", "发起前作废", "从未创建过签章流程（esign_flow_id 为空）；合同为草稿或录入错误", "写入撤销原因与时间；保留记录以便审计，不物理删除"),
    ("signed", "signing", "禁止回流", "不允许。已签署合同不得退回签署中；如需变更，新建 version_no 加 1 的合同版本并重新发起", "旧版本置为只读快照，esign_status 保持 signed 以留痕"),
    ("revoked", "signing", "禁止复用", "不允许在原记录上重新发起；须新建合同版本，version_no 加 1，esign_status 从 not_initiated 重新开始", "原记录永久保持 revoked，作为撤销留痕"),
]

# (rule_id, title, expression_zh, level)
RULES = [
    ("SYS-01", "主键唯一", "id 为 UUIDv4，同一 org_id 内唯一", "阻断"),
    ("SYS-02", "租户隔离", "任何读写语句必须带 org_id 条件，缺失即拒绝", "阻断"),
    ("SYS-03", "时间戳只读", "created_at、updated_at、created_by 由系统写入，客户端传值一律忽略", "阻断"),
    ("SYS-04", "软删除", "deleted_at 非空的记录不参与列表、统计、签署与导出", "阻断"),
    ("NO-01", "合同编号格式", "必须匹配 ^HT-[0-9]{4}-(MB|LE|ML)-[0-9]{6}$，且全表唯一", "阻断"),
    ("TYPE-01", "类型与场地联动", "contract_type 为 lease 或 membership_lease 时 site_id 必填；为 membership 时 site_id 允许为空", "阻断"),
    ("STATUS-01", "状态与签署联动", "esign_status 变为 signed 时 contract_status 只能从 pending_sign 变为 active，不得跳过 pending_sign", "阻断"),
    ("VER-01", "版本递增", "金额、日期、条款摘要任一变更时 version_no 必须加 1，且旧版本只读", "阻断"),
    ("PARTY-01", "甲方主体一致", "party_a_name 与 party_a_uscc 必须与签署主体档案逐字一致，含全角半角差异视为不一致", "阻断"),
    ("PARTY-02", "乙方主体一致", "party_b_name 与会员档案名称一致；不一致时置复核标记并要求上传佐证", "告警转人工"),
    ("PII-01", "联系方式脱敏", "联系电话在列表、导出与日志中只保留前 3 位与后 4 位；联系人姓名在非合同角色界面只显示姓氏", "阻断"),
    ("USCC-01", "统一社会信用代码校验", "长度 18；前 17 位字符集为 0-9 与 A-Z 去掉 I、O、S、V、Z；第 18 位校验码按 GB 32100-2015 加权算法计算，不通过即拒绝保存", "阻断"),
    ("DATE-01", "服务期合法", "service_end_date 必须晚于 service_start_date，跨度不超过 10 年", "阻断"),
    ("DATE-02", "签约日期合法", "sign_date 不得晚于录入当日，不得早于 created_at 的日期部分", "阻断"),
    ("AMT-01", "金额勾稽", "不含税金额等于含税金额除以 1 加税率后四舍五入取整；税额等于含税金额减不含税金额；三者允许 1 分以内舍入误差，超出即拒绝", "阻断"),
    ("PAY-01", "付款节点勾稽", "payment_nodes 节点数 1 至 12；ratio_bp 合计等于 10000；amount_cents 合计等于 amount_tax_inclusive；due_date 不得晚于 service_end_date", "阻断"),
    ("QUOTE-01", "报价单引用", "quote_id 非空时必须存在于同 org_id；quote_no 与报价单当前编号一致，改版后保留快照值", "告警"),
    ("ESIGN-01", "电子签状态机", "只允许 ESIGN_TRANSITIONS 中 from 与 to 的组合；其余组合一律拒绝；禁止直接 UPDATE 该列，只能通过状态迁移接口", "阻断"),
    ("ESIGN-02", "流程实例号必填", "esign_status 为 signing 或 signed 时 esign_flow_id 不得为空", "阻断"),
    ("ESIGN-03", "签署与撤销时间必填", "esign_status 为 signed 时 esign_signed_at 必填；为 revoked 时 esign_revoked_at 必填", "阻断"),
    ("ESIGN-04", "撤销留痕", "任何进入 revoked 的迁移必须携带 esign_revoke_reason，长度 10 至 200 字符", "阻断"),
    ("OBJ-01", "原件只存对象键", "original_object_key 不得以 http 或 https 开头，不得包含问号与井号查询片段；数据库 CHECK 约束该列不得匹配 http 前缀", "阻断"),
    ("OBJ-02", "禁止公开链接", "任何表、接口与日志均不得持久化公开可访问的原件地址；对外只返回短时签名地址且不入库", "阻断"),
    ("OBJ-03", "原件完整性", "original_sha256 与 original_size_bytes 须与上传对象一致；对象键中的哈希前缀须等于 original_sha256 前 16 位", "阻断"),
    ("TEXT-01", "文本长度与字符集", "条款摘要类字段去除首尾空白后长度须在区间内；禁止表情符号与不可见控制字符", "阻断"),
    ("ENTRY-01", "录入方式枚举", "entry_mode 只允许 esign_callback、scan_ocr_review、manual 三个值", "阻断"),
    ("ENTRY-02", "来源凭证", "entry_mode 非 manual 时 entry_source_ref 必填；scan_ocr_review 必须同时记录复核人 created_by", "阻断"),
]

def field_count():
    return len(FIELDS)

def field_by_column(column):
    for row in FIELDS:
        if row[0] == column:
            return row
    raise KeyError(column)

def esign_state_codes():
    return [s[0] for s in ESIGN_STATES]

def transition_pairs():
    return [(t[0], t[1]) for t in ESIGN_TRANSITIONS]
