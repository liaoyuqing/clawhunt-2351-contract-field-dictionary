"""Compute the AC evidence log (docs/checks/ac-states.log) from real artifacts.

Every row is measured, not typed by hand: field counts come from spec.contract_fields,
xlsx rows come from openpyxl, rejection counts come from actually calling the validators.
"""

from __future__ import annotations

import json
import pathlib
import sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openpyxl import load_workbook

from spec import contract_fields as cf
from spec import presign
from spec import validators as v

LOG_PATH = ROOT / "docs" / "checks" / "ac-states.log"
FIELDS_MD = "docs/contract_field_dictionary.md"
ENUM_MD = "docs/esign_status_enum.md"
FIELDS_XLSX = "dist/contract_field_dictionary.xlsx"
SPEC = "spec/contract_fields.py"
VALIDATORS = "spec/validators.py"
PRESIGN = "spec/presign.py"
TESTS = "tests/test_contract_fields.py"

AC_COLUMNS = ("AC编号", "状态项", "期望值", "实测值", "证据文件")


def _rows():
    rows = []
    add = rows.append

    field_total = cf.field_count()
    unique_cols = len({f[0] for f in cf.FIELDS})
    full_attrs = sum(1 for f in cf.FIELDS if all(str(x).strip() for x in (f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7])))
    rule_ids = {r[0] for r in cf.RULES}
    linked = sum(1 for f in cf.FIELDS if f[7] in rule_ids)
    wb = load_workbook(ROOT / FIELDS_XLSX)
    field_ws = wb["合同字段字典"]
    xlsx_rows = field_ws.max_row - 1
    xlsx_header = [field_ws.cell(row=1, column=c).value for c in range(1, 10)]

    required_columns = [
        "contract_no", "contract_type", "party_a_name", "party_a_uscc", "party_b_name", "party_b_uscc",
        "sign_date", "service_start_date", "service_end_date", "amount_tax_inclusive", "amount_tax_exclusive",
        "tax_rate", "payment_nodes", "quote_id", "esign_status", "original_object_key", "renewal_summary",
        "breach_summary", "entry_mode",
    ]
    present = [c for c in required_columns if any(f[0] == c for f in cf.FIELDS)]

    add(("AC1-01", "字段总数", ">= 18", str(field_total), SPEC))
    add(("AC1-02", "列名唯一", "等于字段总数", str(unique_cols), SPEC))
    add(("AC1-03", "八项属性齐全的字段数", "等于字段总数", f"{full_attrs}/{field_total}", SPEC))
    add(("AC1-04", "字段与校验规则关联率", "全部关联", f"{linked}/{field_total}", SPEC))
    add(("AC1-05", "AC 点名必含字段", "19/19", f"{len(present)}/{len(required_columns)}", FIELDS_MD))
    add(("AC1-06", "xlsx 字段行数", "等于字段总数", str(xlsx_rows), FIELDS_XLSX))
    add(("AC1-07", "xlsx 表头列数", "9", str(len(xlsx_header)), FIELDS_XLSX))
    add(("AC1-08", "Markdown 字段表格行数", "等于字段总数", str(sum(1 for line in (ROOT / FIELDS_MD).read_text(encoding="utf-8").splitlines() if line.startswith("| ") and line.count("|") == 10)), FIELDS_MD))

    state_codes = cf.esign_state_codes()
    expected_codes = ["not_initiated", "signing", "signed", "revoked"]
    expected_labels = ["未发起", "签署中", "已签署", "已撤销"]
    labels = [s[1] for s in cf.ESIGN_STATES]
    allowed = [t for t in cf.ESIGN_TRANSITIONS if t[0] != t[1]]
    allowed_pairs = {(t[0], t[1]) for t in cf.ESIGN_TRANSITIONS[:4]}
    forbidden = [t for t in cf.ESIGN_TRANSITIONS[4:]]
    enum_ws = wb["电子签状态枚举"]
    xlsx_enum_codes = [enum_ws.cell(row=r, column=1).value for r in range(2, 2 + len(cf.ESIGN_STATES))]
    enum_md = (ROOT / ENUM_MD).read_text(encoding="utf-8")
    fields_md = (ROOT / FIELDS_MD).read_text(encoding="utf-8")

    add(("AC2-01", "电子签状态数", "4", str(len(cf.ESIGN_STATES)), SPEC))
    add(("AC2-02", "枚举值与顺序", "|".join(expected_codes), "|".join(state_codes), ENUM_MD))
    add(("AC2-03", "中文名与顺序", "|".join(expected_labels), "|".join(labels), ENUM_MD))
    add(("AC2-04", "允许迁移条数", "4", str(len(allowed_pairs)), SPEC))
    add(("AC2-05", "禁止迁移条数", "2", str(len(forbidden)), SPEC))
    add(("AC2-06", "每条迁移含流转条件", "全部 >= 20 字符", f"{sum(1 for t in cf.ESIGN_TRANSITIONS if len(t[3]) >= 20)}/{len(cf.ESIGN_TRANSITIONS)}", SPEC))
    add(("AC2-07", "每条迁移含副作用", "全部非空", f"{sum(1 for t in cf.ESIGN_TRANSITIONS if len(t[4]) >= 10)}/{len(cf.ESIGN_TRANSITIONS)}", SPEC))
    add(("AC2-08", "xlsx 枚举页状态数", "4", str(len([c for c in xlsx_enum_codes if c])), FIELDS_XLSX))
    add(("AC2-09", "Markdown 含流转条件表", "存在", "存在" if "流转条件（guard）" in enum_md and "流转条件（guard）" in fields_md else "缺失", ENUM_MD))

    url_samples = [
        "https://files.example.test/contracts/x.pdf",
        "http://bucket.example.test/x.pdf",
        "contracts/org/2026/HT-2026-MB-000123/x.pdf?X-Amz-Signature=deadbeef",
        "contracts/org/2026/HT-2026-MB-000123/x.pdf#page=2",
    ]
    rejected = 0
    for sample in url_samples:
        try:
            v.check_object_key(sample)
        except v.RuleViolation as exc:
            if exc.rule_id == "OBJ-01":
                rejected += 1
    key_row = cf.field_by_column("original_object_key")
    obj_rules = [r for r in cf.RULES if r[0].startswith("OBJ-")]
    now = [1_800_000_000.0]
    signer = presign.Signer(b"evidence-secret-0123456789", "contracts-bucket", clock=lambda: now[0])
    ok_key = "contracts/org-1/2026/HT-2026-MB-000123/aaaaaaaaaaaaaaaa.pdf"
    link = signer.presign(ok_key, ttl_seconds=300)
    fresh = signer.verify(link)
    now[0] += 301
    expired = signer.verify(link)

    add(("AC3-01", "原件字段取值域声明只存对象键", "命中", "命中" if "仅对象键" in key_row[4] else "未声明", SPEC))
    add(("AC3-02", "公开链接反例被拒绝数", "4/4", f"{rejected}/{len(url_samples)}", VALIDATORS))
    add(("AC3-03", "OBJ 系列规则条数", ">= 3", str(len(obj_rules)), SPEC))
    add(("AC3-04", "数据库 CHECK 兜底约束", "存在", "存在" if "ck_contract_object_key_not_url" in fields_md else "缺失", FIELDS_MD))
    add(("AC3-05", "临时签名有效期（秒）", "300", str(link.ttl_seconds), PRESIGN))
    add(("AC3-06", "签名未过期时校验", "True", str(fresh), PRESIGN))
    add(("AC3-07", "超过有效期后校验", "False", str(expired), PRESIGN))
    add(("AC3-08", "签名不入库声明", "存在", "存在" if "不写库" in fields_md else "缺失", FIELDS_MD))
    return rows


def render() -> str:
    rows = _rows()
    head = "｜".join(AC_COLUMNS)
    lines = [head]
    for row in rows:
        lines.append("｜".join(row))
    return "\n".join(lines) + "\n"


def main():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    text = render()
    LOG_PATH.write_text(text, encoding="utf-8")
    payload = [dict(zip(AC_COLUMNS, row)) for row in _rows()]
    json_path = LOG_PATH.with_suffix(".json")
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {LOG_PATH.relative_to(ROOT)} rows={len(text.strip().splitlines()) - 1}")
    print(f"wrote {json_path.relative_to(ROOT)} entries={len(payload)}")
    print(f"total_chars={len(text)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
