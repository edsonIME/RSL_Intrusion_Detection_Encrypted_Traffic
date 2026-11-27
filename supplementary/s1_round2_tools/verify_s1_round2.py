"""Independent verification of the edited S1 workbook (second-round revision).

The script compares the edited workbook(s) produced by ``edit_s1_round2.py`` with
the original file and checks, from the *cached* values written by LibreOffice:

1. the D4 distribution over the 39 primary studies (expected High 11 / Partial 3 /
   Low 14 / NR 11), the validity classes (at-risk 23 / indeterminate 14 / sound 2)
   and the encrypted-traffic claim classification (nominal 15 / substantive 5);
2. that every Prevalence count is identical to an independent Python count over
   the Coding sheet, and identical to the value cached in the original file for
   every variable other than D4 and nominal_flag;
3. that no cell outside the intended edit set changed (cell-by-cell diff of all
   four sheets against the original);
4. that workbook features survived the round trip (data validations, merged
   ranges, column widths) and that the audit notes are present/absent as intended.

Usage::

    python verify_s1_round2.py --original S1_original.xlsx --edited S1_edited.xlsx \
        [--expect-notes 0|68]
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

EXPECTED_D4 = {"High": 11, "Partial": 3, "Low": 14, "NR": 11}
EXPECTED_CLASS = {"at-risk": 23, "indeterminate": 14, "sound": 2}
EXPECTED_FLAG = {"nominal": 15, "substantive": 5}
# Columns whose cells may legitimately differ from the original in the Coding sheet.
EDITABLE_CODING_COLS = {"D4_enc_fraction_class", "coding_notes", "in_tables_3_6", "group",
                        "Corpus role / context", "evidence", "validity_class", "nominal_flag"}


def header_map(ws) -> dict[str, int]:
    """{header: 1-based column index} for row 1."""

    return {c.value: c.column for c in ws[1] if c.value is not None}


def primary_rows(ws, col):
    """Row numbers of the primary studies (population == 'P')."""

    return [r for r in range(3, ws.max_row + 1) if ws.cell(row=r, column=col["population"]).value == "P"]


def check(cond: bool, msg: str, failures: list[str]) -> None:
    """Record a failed check without stopping the run."""

    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        failures.append(msg)


def main() -> None:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--original", required=True, type=Path)
    parser.add_argument("--edited", required=True, type=Path)
    parser.add_argument("--expect-notes", type=int, default=0, help="expected number of cell notes in Coding")
    args = parser.parse_args()
    failures: list[str] = []

    orig_v = load_workbook(args.original, data_only=True)
    new_v = load_workbook(args.edited, data_only=True)
    new_f = load_workbook(args.edited)  # formulas + comments + features

    ws, wsf = new_v["Coding"], new_f["Coding"]
    col = header_map(ws)
    prim = primary_rows(ws, col)

    # ---- 1. distributions ----------------------------------------------------
    print("1. Distributions over the primary studies")
    d4 = Counter(ws.cell(row=r, column=col["D4_enc_fraction_class"]).value for r in prim)
    cls = Counter(ws.cell(row=r, column=col["validity_class"]).value for r in prim)
    flag = Counter(ws.cell(row=r, column=col["nominal_flag"]).value for r in prim if
                   ws.cell(row=r, column=col["nominal_flag"]).value)
    check(len(prim) == 39, f"39 primary studies (found {len(prim)})", failures)
    check(dict(d4) == EXPECTED_D4, f"D4 distribution {dict(d4)} == {EXPECTED_D4}", failures)
    check(dict(cls) == EXPECTED_CLASS, f"validity classes {dict(cls)} == {EXPECTED_CLASS}", failures)
    check(dict(flag) == EXPECTED_FLAG, f"claim classification {dict(flag)} == {EXPECTED_FLAG}", failures)
    key_col = col["key"]
    rows_by_key = {ws.cell(row=r, column=key_col).value: r for r in range(3, ws.max_row + 1)}
    liu = rows_by_key["liu2025transeca"]
    check(ws.cell(row=liu, column=col["nominal_flag"]).value == "nominal",
          "liu2025transeca nominal_flag == 'nominal'", failures)
    check(ws.cell(row=liu, column=col["D4_enc_fraction_class"]).value == "Low",
          "liu2025transeca D4 == 'Low'", failures)
    yang = rows_by_key["yang2023application"]
    check(ws.cell(row=yang, column=col["in_tables_3_6"]).value == "N" and
          ws.cell(row=yang, column=col["group"]).value == "G2",
          "yang2023application in_tables_3_6 == 'N' and group == 'G2'", failures)
    tab = Counter(ws.cell(row=r, column=col["in_tables_3_6"]).value for r in prim)
    check(tab.get("Y") == 34, f"34 primary studies tabulated in Tables 3-6 (found {tab.get('Y')})", failures)

    # ---- 2. Prevalence sheet -------------------------------------------------
    print("2. Prevalence sheet: cached values vs independent counts and vs the original file")
    pv, po, pf = new_v["Prevalence"], orig_v["Prevalence"], new_f["Prevalence"]
    n_prim = len(prim)
    check(pv["B2"].value == 39 and pv["B5"].value == 87, f"B2 (P) = {pv['B2'].value}, B5 (P+M+S) = {pv['B5'].value}", failures)
    mismatches_py, mismatches_orig, n_rows = [], [], 0
    for r in range(11, pv.max_row + 1):
        var, val = pv.cell(row=r, column=1).value, pv.cell(row=r, column=2).value
        if var is None or val is None:
            continue
        n_rows += 1
        count_cached = pv.cell(row=r, column=3).value
        share_cached = pv.cell(row=r, column=4).value
        count_py = sum(1 for rr in prim if ws.cell(row=rr, column=col[var]).value == val)
        if count_cached != count_py or abs((share_cached or 0) - count_py / n_prim) > 1e-12:
            mismatches_py.append((r, var, val, count_cached, count_py))
        if var not in ("D4_enc_fraction_class", "nominal_flag"):
            if po.cell(row=r, column=3).value != count_cached:
                mismatches_orig.append((r, var, val, po.cell(row=r, column=3).value, count_cached))
        if not (isinstance(pf.cell(row=r, column=3).value, str) and pf.cell(row=r, column=3).value.startswith("=COUNTIFS")):
            mismatches_py.append((r, var, val, "no COUNTIFS formula", None))
    check(not mismatches_py, f"all {n_rows} Prevalence rows equal independent counts (mismatches: {mismatches_py})", failures)
    check(not mismatches_orig, f"non-D4/non-flag rows equal the original cached values (mismatches: {mismatches_orig})", failures)
    d4_rows = {pv.cell(row=r, column=2).value: pv.cell(row=r, column=3).value
               for r in range(11, pv.max_row + 1) if pv.cell(row=r, column=1).value == "D4_enc_fraction_class"}
    check(d4_rows == EXPECTED_D4, f"Prevalence D4 rows {d4_rows}", failures)

    # ---- 3. cell-by-cell diff against the original ---------------------------
    print("3. Cell-by-cell diff against the original (values)")
    unexpected = []
    orig_f = load_workbook(args.original)
    for name in ("Coding", "Codebook", "Legend", "Prevalence"):
        a, b = orig_f[name], new_f[name]
        hdr = header_map(a) if name in ("Coding", "Codebook") else {}
        inv = {v: k for k, v in hdr.items()}
        for r in range(1, max(a.max_row, b.max_row) + 1):
            for c in range(1, max(a.max_column, b.max_column) + 1):
                va, vb = a.cell(row=r, column=c).value, b.cell(row=r, column=c).value
                if va == vb:
                    continue
                colname = inv.get(c, get_column_letter(c))
                if name == "Coding" and colname in EDITABLE_CODING_COLS:
                    continue
                if name == "Codebook" and r == 29 and colname in ("Operational criterion", "Where to look"):
                    continue
                if name == "Legend" and (r == 2 or r > 22):
                    continue
                if name == "Prevalence" and r >= 11 and c in (3, 4):
                    continue
                unexpected.append((name, b.cell(row=r, column=c).coordinate, va, vb))
    check(not unexpected, f"no unexpected cell changes (found {len(unexpected)}: {unexpected[:5]})", failures)
    # Which Coding cells changed, by column (for the report).
    changed = Counter()
    a, b = orig_f["Coding"], new_f["Coding"]
    inv = {v: k for k, v in header_map(a).items()}
    for r in range(1, a.max_row + 1):
        for c in range(1, a.max_column + 1):
            if a.cell(row=r, column=c).value != b.cell(row=r, column=c).value:
                changed[inv.get(c, c)] += 1
    print("     changed Coding cells by column:", dict(changed))

    # ---- 4. workbook features --------------------------------------------------
    print("4. Workbook features")
    oc, nc = orig_f["Coding"], wsf
    check(len(nc.data_validations.dataValidation) == len(oc.data_validations.dataValidation) == 12,
          f"12 data validations kept ({len(nc.data_validations.dataValidation)})", failures)
    for name in ("Legend", "Prevalence"):
        om, nm = {str(x) for x in orig_f[name].merged_cells.ranges}, {str(x) for x in new_f[name].merged_cells.ranges}
        check(om <= nm, f"{name}: original merged ranges kept ({len(om)} -> {len(nm)})", failures)
    widths_ok = all(abs((oc.column_dimensions[get_column_letter(c)].width or 0) -
                        (nc.column_dimensions[get_column_letter(c)].width or 0)) < 1e-6
                    for c in range(1, oc.max_column + 1))
    check(widths_ok, "Coding column widths kept", failures)
    notes = sum(1 for row in nc.iter_rows() for cell in row if cell.comment)
    check(notes == args.expect_notes, f"cell notes in Coding = {notes} (expected {args.expect_notes})", failures)
    formulas = sum(1 for sh in new_f.worksheets for row in sh.iter_rows() for cell in row
                   if isinstance(cell.value, str) and cell.value.startswith("="))
    check(formulas == 311, f"311 formula cells in the workbook (found {formulas})", failures)
    errors = sum(1 for sh in new_v.worksheets for row in sh.iter_rows() for cell in row
                 if isinstance(cell.value, str) and cell.value.startswith("#"))
    check(errors == 0, f"no cached error values (found {errors})", failures)

    print("\nRESULT:", "ALL CHECKS PASSED" if not failures else f"{len(failures)} FAILED CHECK(S)")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
