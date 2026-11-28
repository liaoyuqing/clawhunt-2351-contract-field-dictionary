"""Tests for the contract field dictionary: coverage, xlsx/md consistency, rules."""

from __future__ import annotations

import pathlib
import sys

import pytest
from openpyxl import load_workbook

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spec import contract_fields as cf
from spec import presign
from spec import validators as v

AC_REQUIRED_COLUMNS = [
    "contract_no",
    "contract_type",
    "party_a_name",
    "party_a_uscc",
    "party_b_name",
    "party_b_uscc",
    "sign_date",
    "service_start_date",
    "service_end_date",
    "amount_tax_inclusive",
    "amount_tax_exclusive",
    "tax_rate",
    "payment_nodes",
    "quote_id",
    "esign_status",
    "original_object_key",
    "renewal_summary",
    "breach_summary",
    "entry_mode",
]


def test_field_count_at_least_18():
    assert cf.field_count() >= 18
    assert len({f[0] for f in cf.FIELDS}) == cf.field_count(), "column names must be unique"


@pytest.mark.parametrize("column", AC_REQUIRED_COLUMNS)
def test_required_columns_present(column):
    row = cf.field_by_column(column)
    assert row[1] and row[2] and row[3] and row[4] and row[5] and row[6] and row[7]


def test_every_field_has_full_attributes():
    for row in cf.FIELDS:
        assert len(row) == 8
        column, label, dtype, required, domain, desc, sens, rule = row
        assert column and label and dtype and required and domain and desc
        assert sens in cf.SENSITIVITY, f"{column} has unknown sensitivity {sens}"
        assert rule, f"{column} has no rule id"


def test_all_rules_referenced():
    rule_ids = {r[0] for r in cf.RULES}
    for row in cf.FIELDS:
        assert row[7] in rule_ids, f"{row[0]} references missing rule {row[7]}"


def test_four_esign_states():
    assert len(cf.ESIGN_STATES) == 4
    assert cf.esign_state_codes() == ["not_initiated", "signing", "signed", "revoked"]
    labels = [s[1] for s in cf.ESIGN_STATES]
    assert labels == ["未发起", "签署中", "已签署", "已撤销"]


def test_transition_conditons_are_documented():
    allowed = {("not_initiated", "signing"), ("signing", "signed"), ("signing", "revoked"), ("not_initiated", "revoked")}
    pairs = set(cf.transition_pairs())
    assert allowed.issubset(pairs)
    for t in cf.ESIGN_TRANSITIONS:
        assert t[0] in cf.esign_state_codes() and t[1] in cf.esign_state_codes()
        assert len(t[3]) >= 20, "guard must state the condition, not just a verb"
        assert len(t[4]) >= 10, "side effect must be stated"


def test_markdown_and_xlsx_agree():
    md = (ROOT / "docs" / "contract_field_dictionary.md").read_text(encoding="utf-8")
    wb = load_workbook(ROOT / "dist" / "contract_field_dictionary.xlsx")
    ws = wb["合同字段字典"]
    assert ws.max_row == cf.field_count() + 1
    for row_idx, f in enumerate(cf.FIELDS, start=2):
        assert ws.cell(row=row_idx, column=2).value == f[0]
        assert ws.cell(row=row_idx, column=8).value == f[6]
        assert f"`{f[0]}`" in md
    enum_md = (ROOT / "docs" / "esign_status_enum.md").read_text(encoding="utf-8")
    for code, label, _terminal, _desc in cf.ESIGN_STATES:
        assert code in enum_md and label in enum_md


def test_xlsx_has_four_sheets():
    wb = load_workbook(ROOT / "dist" / "contract_field_dictionary.xlsx")
    assert wb.sheetnames == ["合同字段字典", "电子签状态枚举", "校验规则", "说明与约定"]
    assert wb["校验规则"].max_row == len(cf.RULES) + 1



def test_uscc_accepts_valid_code():
    code = "91000000M0000001Y0"
    assert v.validate_uscc(code) == code
    assert v.uscc_check_char(code[:17]) == "0"


@pytest.mark.parametrize("bad", ["91000000M0000001Y1", "91000000M0000001Y", "91000000M0000001YI"])
def test_uscc_rejects_invalid_code(bad):
    with pytest.raises(v.RuleViolation) as exc:
        v.validate_uscc(bad)
    assert exc.value.rule_id == "USCC-01"


@pytest.mark.parametrize("good", ["HT-2026-MB-000123", "HT-2026-LE-000001", "HT-2026-ML-999999"])
def test_contract_no_accepts(good):
    assert v.validate_contract_no(good) == good


@pytest.mark.parametrize("bad", ["HT-26-MB-000123", "HT-2026-XX-000123", "HT-2026-MB-12345", "ht-2026-mb-000123"])
def test_contract_no_rejects(bad):
    with pytest.raises(v.RuleViolation) as exc:
        v.validate_contract_no(bad)
    assert exc.value.rule_id == "NO-01"


def test_amount_triplet_round_trip():
    inclusive = 1_200_000
    rate = 0.06
    exclusive = v.validate_amounts(inclusive, rate)
    tax = inclusive - exclusive
    v.check_amount_triplet(inclusive, exclusive, tax, rate)
    assert exclusive == 1_132_075
    assert tax == 67_925


def test_amount_triplet_rejects_mismatch():
    with pytest.raises(v.RuleViolation) as exc:
        v.check_amount_triplet(1_200_000, 1_000_000, 200_000, 0.06)
    assert exc.value.rule_id == "AMT-01"


def test_payment_nodes_require_100_percent():
    nodes = [{"seq": 1, "ratio_bp": 6000, "amount_cents": 600_000, "trigger": "签约", "due_date": "2026-01-15"},
             {"seq": 2, "ratio_bp": 4000, "amount_cents": 400_000, "trigger": "验收", "due_date": "2026-06-15"}]
    v.check_payment_nodes(nodes, 1_000_000)
    bad = [dict(n) for n in nodes]
    bad[0]["ratio_bp"] = 5000
    with pytest.raises(v.RuleViolation) as exc:
        v.check_payment_nodes(bad, 1_000_000)
    assert exc.value.rule_id == "PAY-01"


@pytest.mark.parametrize("bad_key", [
    "https://files.example.test/contracts/x.pdf",
    "http://bucket.example.test/x.pdf",
    "contracts/org/2026/HT-2026-MB-000123/abc.pdf?X-Amz-Signature=deadbeef",
    "contracts/org/2026/HT-2026-MB-000123/abc.pdf#page=2",
])
def test_object_key_rejects_public_links(bad_key):
    with pytest.raises(v.RuleViolation) as exc:
        v.check_object_key(bad_key)
    assert exc.value.rule_id == "OBJ-01"


def test_object_key_accepts_bare_key():
    key = "contracts/org-1/2026/HT-2026-MB-000123/aaaaaaaaaaaaaaaa.pdf"
    assert v.check_object_key(key) == key


def test_service_period_rule():
    from datetime import date
    v.check_service_period(date(2026, 1, 1), date(2027, 1, 1))
    with pytest.raises(v.RuleViolation):
        v.check_service_period(date(2026, 1, 1), date(2026, 1, 1))
    with pytest.raises(v.RuleViolation):
        v.check_service_period(date(2026, 1, 1), date(2040, 1, 1))


def test_contract_type_requires_site_for_lease():
    v.check_contract_type("membership", None)
    v.check_contract_type("lease", "site-1")
    with pytest.raises(v.RuleViolation) as exc:
        v.check_contract_type("membership_lease", None)
    assert exc.value.rule_id == "TYPE-01"


def test_entry_mode_requires_source_ref():
    v.check_entry_mode("manual", None)
    v.check_entry_mode("esign_callback", "batch-2026-001")
    with pytest.raises(v.RuleViolation) as exc:
        v.check_entry_mode("scan_ocr_review", None)
    assert exc.value.rule_id == "ENTRY-02"



def test_presign_round_trip_and_expiry():
    now = [1_800_000_000.0]
    signer = presign.Signer(b"unit-test-secret-0123456789", "contracts-bucket", clock=lambda: now[0])
    key = "contracts/org-1/2026/HT-2026-MB-000123/aaaaaaaaaaaaaaaa.pdf"
    link = signer.presign(key, ttl_seconds=300)
    assert signer.verify(link) is True
    now[0] += 301
    assert signer.verify(link) is False


def test_presign_rejects_url_input():
    signer = presign.Signer(b"unit-test-secret-0123456789", "contracts-bucket")
    with pytest.raises(ValueError):
        signer.presign("https://files.example.test/x.pdf")


def test_presign_ttl_bounds():
    signer = presign.Signer(b"unit-test-secret-0123456789", "contracts-bucket")
    with pytest.raises(ValueError):
        signer.presign("contracts/org/2026/x.pdf", ttl_seconds=0)
    with pytest.raises(ValueError):
        signer.presign("contracts/org/2026/x.pdf", ttl_seconds=901)


def test_tampered_signature_rejected():
    signer = presign.Signer(b"unit-test-secret-0123456789", "contracts-bucket", clock=lambda: 1_800_000_000.0)
    key = "contracts/org-1/2026/HT-2026-MB-000123/aaaaaaaaaaaaaaaa.pdf"
    link = signer.presign(key, ttl_seconds=300)
    forged = presign.PresignedLink(key=link.key, expires_at=link.expires_at, signature="0" * 64, ttl_seconds=300)
    assert signer.verify(forged) is False


def test_object_key_layout_embeds_hash_prefix():
    digest = "b" * 64
    key = presign.build_object_key("org-1", 2026, "HT-2026-MB-000123", digest)
    assert key == "contracts/org-1/2026/HT-2026-MB-000123/bbbbbbbbbbbbbbbb.pdf"


def test_redacted_key_hides_tenant():
    key = "contracts/11111111-2222-4333-8444-555555555555/2026/HT-2026-MB-000123/aaaaaaaaaaaaaaaa.pdf"
    out = presign.redact_key(key)
    assert "11111111" not in out
    assert out.endswith("aaaaaaaaaaaaaaaa.pdf")



def test_ac_evidence_log_matches_artifacts():
    log = (ROOT / "docs" / "checks" / "ac-states.log").read_text(encoding="utf-8").strip().splitlines()
    assert log[0] == "AC编号｜状态项｜期望值｜实测值｜证据文件"
    body = [line for line in log[1:] if line.strip()]
    assert len(body) >= 20
    acs = {line.split("｜")[0][:3] for line in body}
    assert acs == {"AC1", "AC2", "AC3"}
    for line in body:
        assert line.count("｜") == 4, line
    field_line = next(line for line in body if line.startswith("AC1-01"))
    assert field_line.split("｜")[3] == str(cf.field_count())
    for line in body:
        cells = line.split("｜")
        if cells[0] in ("AC3-06", "AC3-07"):
            continue
        assert cells[3] not in ("", "缺失"), line


def test_sample_contract_passes_all_rules():
    import json
    sample = json.loads((ROOT / "samples" / "sample_contract.json").read_text(encoding="utf-8"))
    v.validate_contract_no(sample["contract_no"])
    v.validate_uscc(sample["party_a_uscc"])
    v.validate_uscc(sample["party_b_uscc"])
    v.check_amount_triplet(sample["amount_tax_inclusive"], sample["amount_tax_exclusive"],
                           sample["tax_amount"], sample["tax_rate"])
    v.check_payment_nodes(sample["payment_nodes"], sample["amount_tax_inclusive"])
    v.check_object_key(sample["original_object_key"])
    v.check_contract_type(sample["contract_type"], sample["site_id"])
    v.check_entry_mode(sample["entry_mode"], sample["entry_source_ref"])
    from datetime import date
    v.check_service_period(date.fromisoformat(sample["service_start_date"]),
                           date.fromisoformat(sample["service_end_date"]))
    assert sample["esign_status"] in cf.esign_state_codes()
    assert set(sample.keys()) <= {f[0] for f in cf.FIELDS}, "sample must not invent columns"


def test_sample_columns_cover_required_fields():
    import json
    sample = json.loads((ROOT / "samples" / "sample_contract.json").read_text(encoding="utf-8"))
    for column in AC_REQUIRED_COLUMNS:
        assert column in sample, f"sample missing {column}"


def test_esign_transition_matrix_matches_whitelist():
    allowed = {("not_initiated", "signing"), ("signing", "signed"), ("signing", "revoked"), ("not_initiated", "revoked")}
    forbidden = {("signed", "signing"), ("revoked", "signing")}
    documented = set(cf.transition_pairs())
    assert documented == allowed | forbidden
    assert v.ALLOWED_ESIGN_TRANSITIONS == allowed
    assert v.FORBIDDEN_ESIGN_TRANSITIONS == forbidden
    for start in cf.esign_state_codes():
        for end in cf.esign_state_codes():
            pair = (start, end)
            if start == end:
                continue
            if pair in allowed:
                v.check_esign_transition(start, end)
            else:
                with pytest.raises(v.RuleViolation) as exc:
                    v.check_esign_transition(start, end)
                assert exc.value.rule_id == "ESIGN-01"


def test_xlsx_byte_reproducible(tmp_path):
    import shutil
    from scripts import build_xlsx
    built = build_xlsx.build()
    first = built.read_bytes()
    built.unlink()
    built = build_xlsx.build()
    second = built.read_bytes()
    assert first == second
    assert len(first) > 10000


def test_markdown_is_regenerated_from_spec(tmp_path):
    import importlib
    from scripts import build_md
    importlib.reload(build_md)
    expected_fields = build_md.render_field_dictionary()
    expected_enum = build_md.render_esign_enum()
    assert (ROOT / "docs" / "contract_field_dictionary.md").read_text(encoding="utf-8") == expected_fields
    assert (ROOT / "docs" / "esign_status_enum.md").read_text(encoding="utf-8") == expected_enum


def test_no_public_url_in_field_domain():
    for row in cf.FIELDS:
        if row[0] == "original_object_key":
            continue
        assert "https://files" not in row[4]
    key_row = cf.field_by_column("original_object_key")
    assert "禁止 http 或 https 前缀" in key_row[4]
    assert "临时签名" in key_row[5]


def test_sensitivity_levels_all_used():
    used = {row[6] for row in cf.FIELDS}
    assert used == set(cf.SENSITIVITY.keys())
