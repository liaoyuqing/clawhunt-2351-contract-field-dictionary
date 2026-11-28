"""Build the Excel deliverable from spec.contract_fields (openpyxl)."""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from spec import contract_fields as cf

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "dist"
OUT_FILE = OUT_DIR / "contract_field_dictionary.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(name="Microsoft YaHei", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Microsoft YaHei", size=10)
MONO_FONT = Font(name="Consolas", size=10)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

FIELD_COLUMNS = [
    ("序号", 6),
    ("字段名（列名）", 26),
    ("中文名", 20),
    ("数据类型", 16),
    ("必填", 14),
    ("取值域 / 格式", 62),
    ("说明", 52),
    ("敏感级别", 10),
    ("校验规则", 12),
]


def _write_header(ws, columns):
    for idx, (title, width) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=idx, value=title)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "C2"


def _body(cell, mono=False):
    cell.font = MONO_FONT if mono else BODY_FONT
    cell.alignment = Alignment(vertical="top", wrap_text=True)
    cell.border = BORDER


def build_field_sheet(wb):
    ws = wb.active
    ws.title = "合同字段字典"
    _write_header(ws, FIELD_COLUMNS)
    for row_idx, f in enumerate(cf.FIELDS, start=2):
        column, label, dtype, required, domain, desc, sens, rule = f
        values = [row_idx - 1, column, label, dtype, required, domain, desc, sens, rule]
        for col_idx, value in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            _body(cell, mono=(col_idx in (2, 4)))
            if col_idx == 1:
                cell.alignment = Alignment(horizontal="center", vertical="top")
            if col_idx == 8:
                cell.alignment = Alignment(horizontal="center", vertical="top")
    ws.auto_filter.ref = f"A1:I{len(cf.FIELDS) + 1}"



def build_esign_sheet(wb):
    ws = wb.create_sheet("电子签状态枚举")
    _write_header(ws, [("枚举值", 20), ("中文名", 12), ("终态", 8), ("定义", 62)])
    for row_idx, (code, label, terminal, desc) in enumerate(cf.ESIGN_STATES, start=2):
        for col_idx, value in enumerate([code, label, "是" if terminal else "否", desc], start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            _body(cell, mono=(col_idx == 1))
    start = len(cf.ESIGN_STATES) + 3
    title = ws.cell(row=start, column=1, value="状态流转条件")
    title.font = Font(name="Microsoft YaHei", size=11, bold=True)
    trans_header = ["起始状态", "目标状态", "动作", "流转条件（guard）", "副作用"]
    widths = [20, 20, 16, 66, 52]
    for idx, (title_text, width) in enumerate(zip(trans_header, widths), start=1):
        cell = ws.cell(row=start + 1, column=idx, value=title_text)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(idx)].width = max(width, 12)
    for row_idx, t in enumerate(cf.ESIGN_TRANSITIONS, start=start + 2):
        for col_idx, value in enumerate(t, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            _body(cell, mono=(col_idx in (1, 2)))



def build_rules_sheet(wb):
    ws = wb.create_sheet("校验规则")
    _write_header(ws, [("规则编号", 12), ("名称", 22), ("判定表达式", 80), ("级别", 12)])
    for row_idx, rule in enumerate(cf.RULES, start=2):
        for col_idx, value in enumerate(rule, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            _body(cell, mono=(col_idx == 1))


def build_notes_sheet(wb):
    ws = wb.create_sheet("说明与约定")
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 96
    rows = [
        ("文档版本", cf.SPEC_VERSION),
        ("字段总数", str(cf.field_count())),
        ("电子签状态数", str(len(cf.ESIGN_STATES))),
        ("状态迁移条目", str(len(cf.ESIGN_TRANSITIONS))),
        ("校验规则条数", str(len(cf.RULES))),
        ("金额口径", "一律以分为单位的整数（bigint）存储；税率单独用 numeric(5,4) 小数存储"),
        ("原件存储", "original_object_key 只存对象存储路径（键），不存公开链接；访问时临时签名，有效期 300 秒，签名不入库"),
        ("敏感级别", "；".join(f"{k}={v}" for k, v in cf.SENSITIVITY.items())),
        ("数据来源", "本文件由 scripts/build_xlsx.py 从 spec/contract_fields.py 生成，与 Markdown 版同源，不要手改"),
        ("测试数据", "全部为虚构示例，不含任何真实企业或个人信息"),
    ]
    for idx, (key, value) in enumerate(rows, start=1):
        k = ws.cell(row=idx, column=1, value=key)
        k.font = Font(name="Microsoft YaHei", size=10, bold=True)
        k.alignment = Alignment(vertical="top", wrap_text=True)
        k.border = BORDER
        v = ws.cell(row=idx, column=2, value=value)
        v.font = BODY_FONT
        v.alignment = Alignment(vertical="top", wrap_text=True)
        v.border = BORDER


def _make_deterministic(path):
    """Rewrite the xlsx zip with fixed entry timestamps so the bytes are reproducible."""
    import re
    import zipfile
    tmp = path.with_suffix(".tmp")
    stamp = re.compile(r"<dcterms:modified[^>]*>[^<]*</dcterms:modified>")
    fixed_node = (
        '<dcterms:modified xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:modified>'
    )
    with zipfile.ZipFile(path, "r") as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                data = stamp.sub(fixed_node, data.decode("utf-8")).encode("utf-8")
            fixed = zipfile.ZipInfo(info.filename, date_time=(1980, 1, 1, 0, 0, 0))
            fixed.compress_type = zipfile.ZIP_DEFLATED
            fixed.external_attr = info.external_attr
            dst.writestr(fixed, data)
    tmp.replace(path)


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    import datetime

    wb = Workbook()
    fixed = datetime.datetime(2026, 1, 1, 0, 0, 0)
    wb.properties.created = fixed
    wb.properties.modified = fixed
    wb.properties.creator = "contract-field-dictionary"
    wb.properties.lastModifiedBy = "contract-field-dictionary"
    build_field_sheet(wb)
    build_esign_sheet(wb)
    build_rules_sheet(wb)
    build_notes_sheet(wb)
    wb.save(OUT_FILE)
    _make_deterministic(OUT_FILE)
    return OUT_FILE


def main():
    path = build()
    print(f"wrote {path.relative_to(ROOT)} {path.stat().st_size} bytes")
    print(f"sheets: 4, fields: {cf.field_count()}, states: {len(cf.ESIGN_STATES)}, rules: {len(cf.RULES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
