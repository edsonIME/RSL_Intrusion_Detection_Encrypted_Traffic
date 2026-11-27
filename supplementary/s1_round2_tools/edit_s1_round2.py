"""Apply the round-2 revision edits to Supplementary Material S1 (corpus coding workbook).

The script takes the S1 workbook distributed with the first revised manuscript
(``Supplementary_Material_S1_Corpus_Coding.xlsx``) and produces the version that
accompanies the second-round resubmission. Every edit is deterministic and is
recorded both in the workbook itself (Legend sheet, "Revision log" section, and
the ``coding_notes`` column of each changed row) and in a machine-readable change
log written next to the output files.

Edits applied
-------------
Coding sheet
  * ``D4_enc_fraction_class`` is recoded for the primary studies whose value
    changes under the revised Table 3 rule (highest class among the evaluation
    datasets characterised in Table 2; datasets outside Table 2 are High only
    when encryption holds by construction; NR when nothing can be classified).
    The basis of every recode is appended to ``coding_notes``.
  * ``yang2023application`` (a secondary study) loses its ``in_tables_3_6 = Y``
    flag and moves from group G4 to G2, because its row was removed from the
    synthesis tables in the revised manuscript.
  * The ``evidence`` text of ``liu2025transeca`` is made consistent with its
    ``V1 = NR`` coding (the paper does not state whether IP/ports are removed).
  * Two stray empty formulas in the blank spacer row (AL2:AM2) are cleared.
  * ``validity_class`` and ``nominal_flag`` remain formulas; their cached values
    are refreshed afterwards by LibreOffice (``recalc.py``), so the
    ``nominal_flag`` of ``liu2025transeca`` becomes "nominal" automatically.

Codebook sheet
  * The operational criterion of ``D4_enc_fraction_class`` is replaced by the
    revised rule (identical in substance to the manuscript's Table 3).

Legend sheet
  * The version line is updated and a "Revision log" section is appended.

Prevalence sheet
  * The distributed file stored cached numbers with *empty* formula elements in
    columns C-D (rows 11-69), so the sheet was not actually formula-driven as
    the Legend states. Proper ``COUNTIFS`` formulas are restored; every count
    other than D4 and ``nominal_flag`` reproduces the previously cached value
    (checked by ``verify_s1_round2.py``).

Two output variants are written:
  * ``<stem>.xlsx``                      - audit cell-notes removed (recommended
                                           for the public supplementary file);
  * ``<stem>_with_audit_notes.xlsx``     - identical content, internal audit
                                           notes (cell comments) preserved.
The inventory of the removed notes is exported to ``S1_audit_notes_inventory.csv``.

Usage::

    python edit_s1_round2.py --input Supplementary_Material_S1_Corpus_Coding.xlsx \
        --out-dir out/ [--date 2026-11-27]
"""

from __future__ import annotations

import argparse
import copy
import csv
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

# ---------------------------------------------------------------------------
# 1. The D4 recode list.
#
# Each entry: BibTeX key -> (old value, new value, basis).  The basis strings
# quote the "Enc." column of Table 2 of the manuscript (measured shares from
# Wickramasinghe et al. in parentheses) or the by-construction criterion for
# datasets outside Table 2.  Rows absent from this list keep their value.
# ---------------------------------------------------------------------------
D4_RECODE: dict[str, tuple[str, str, str]] = {
    "lotfollahi2020deep": ("Partial", "Low", "ISCXVPN2016 = No (1.1%); USTC-TFC2016 = No (5.3%)"),
    "he2020image": ("Partial", "Low", "ISCXVPN2016 = No (1.1%)"),
    "kotak2025vpn": ("Partial", "High",
                     "own VPN time-series dataset (Zenodo 13301379) is a VPN-tunnelled capture, "
                     "i.e. encrypted by construction -> High; ISCXVPN2016 = No (1.1%)"),
    "elhefnawy2020hybrid": ("NR", "Low", "KDD CUP 99 = No; UNSW-NB15 = n/c"),
    "abirami2020building": ("NR", "Low", "KDD CUP 99 = No; NSL-KDD = No; Kyoto 2006+ = No"),
    "bagyalakshmi2020ddos": ("NR", "Low", "NSL-KDD = No"),
    "mahbooba2021explainable": ("NR", "Low", "KDD CUP 99 = No"),
    "gu2021effective": ("NR", "Low", "NSL-KDD = No; Kyoto 2006+ = No; UNSW-NB15 = n/c; CICIDS2017 = n/c"),
    "zou2023hc": ("NR", "Low", "NSL-KDD = No; UNSW-NB15 = n/c"),
    "mulyanto2020effectiveness": ("NR", "Low", "NSL-KDD = No; Bot-IoT = No; UNSW-NB15 = n/c"),
    "liu2021gan": ("NR", "Low", "NSL-KDD = No; UNSW-NB15 = n/c; CICIDS2017 = n/c"),
    "andresini2021nearest": ("NR", "Low", "KDD CUP 99 = No; UNSW-NB15 = n/c; CICIDS2017 = n/c"),
    "wang2021deep": ("NR", "Low", "KDD CUP 99 = No; NSL-KDD = No; UNSW-NB15 = n/c; CICIDS2017 = n/c"),
    "mali2025encrypted": ("High", "Partial",
                          "ISCXTor2016 = Partial (10.7%); UNSW-NB15 = n/c; "
                          "phishing dataset not characterised (carries no information)"),
    "li2025encryptovision": ("Partial", "High",
                             "CESNET-QUIC22 = encrypted QUIC by construction -> High; "
                             "USTC-TFC2016 = No (5.3%); ISCXVPN2016 = No (1.1%); CICIoT2022 = n/c"),
    "shen2025robust": ("Partial", "High",
                       "CIRA-CIC-DoHBrw-2020 = Yes (by design); USTC-TFC2016 = No (5.3%); "
                       "CICIDS2017 = n/c; CIC-DDoS-2019 and CIC-IoV-2024 not characterised"),
    "dong2025cnn": ("Partial", "NR", "CICIDS2017 = n/c (no evaluation dataset can be classified)"),
    "yin2025btrformer": ("Partial", "High",
                         "CSTNET-TLS1.3 = Yes (100%); ISCXTor2016 = Partial (10.7%); "
                         "ISCXVPN2016 = No (1.1%); USTC-TFC2016 = No (5.3%); CICIoT2022 = n/c"),
    "li2025st": ("Partial", "Low", "USTC-TFC2016 = No (5.3%); ISCXVPN2016 = No (1.1%); CICIoT2022 = n/c"),
    "liu2025transeca": ("Partial", "Low", "ISCXVPN2016 = No (1.1%)"),
}

# Expected marginal distribution after the recode (manuscript Table 10).
EXPECTED_D4 = {"High": 11, "Partial": 3, "Low": 14, "NR": 11}

# ---------------------------------------------------------------------------
# 2. Text replacements.
# ---------------------------------------------------------------------------
D4_RULE_TEXT = (
    "Highest class among the evaluation datasets characterised in Table 2 of the manuscript "
    "(Enc. column): Yes -> High; Partial -> Partial; No -> Low. Datasets marked n/c in Table 2 "
    "carry no information. Datasets not listed in Table 2 are classified High only when their "
    "documentation establishes encryption by construction (QUIC, DoH, VPN-tunnelled or TLS-only "
    "captures) and are otherwise ignored; where a measured encrypted share exists it takes "
    "precedence over documentation. NR when no evaluation dataset can be classified. "
    "Table 2 thresholds: Yes = share of encrypted sessions >= 50%; Partial = 10-50%; No = < 10%."
)
D4_WHERE_TO_LOOK = "Manuscript Table 2 (Enc. column); dataset documentation for datasets outside Table 2"

LIU_EVIDENCE_OLD_PREFIX = "Final packet/header representation does not remove IP/ports; standard metrics reported."
LIU_EVIDENCE_NEW_PREFIX = (
    "Whether IP addresses and ports are removed from the 784-byte representation is not stated "
    "(V1 = NR); standard metrics reported."
)

YANG_CONTEXT_NEW = (
    "Secondary (review) study: cited in the Sec. 6 narrative only; its row was removed from "
    "Tables 3-6 in the second-round revision because the paper reports no experiments of its own"
)


def header_map(ws) -> dict[str, int]:
    """Return {column header: 1-based column index} for the first row of a sheet."""

    return {c.value: c.column for c in ws[1] if c.value is not None}


def find_row(ws, key_col: int, key: str) -> int:
    """Return the row number whose key column equals ``key`` (exactly one match expected)."""

    rows = [r for r in range(2, ws.max_row + 1) if ws.cell(row=r, column=key_col).value == key]
    if len(rows) != 1:
        raise KeyError(f"key {key!r}: expected exactly one row, found {rows}")
    return rows[0]


def append_note(ws, row: int, col: int, text: str) -> None:
    """Append ``text`` to a notes cell, separating from existing content with ' | '."""

    cur = ws.cell(row=row, column=col).value
    ws.cell(row=row, column=col).value = text if cur in (None, "") else f"{cur} | {text}"


def clone_style(src, dst) -> None:
    """Copy the visual style of cell ``src`` onto cell ``dst``."""

    if src.has_style:
        dst.font = copy.copy(src.font)
        dst.fill = copy.copy(src.fill)
        dst.border = copy.copy(src.border)
        dst.alignment = copy.copy(src.alignment)
        dst.number_format = src.number_format
        dst.protection = copy.copy(src.protection)


# ---------------------------------------------------------------------------
# 3. Sheet-level edit functions.  Each returns a list of (sheet, cell, column,
#    key, old, new) tuples for the change log.
# ---------------------------------------------------------------------------
def edit_coding(ws, date: str) -> list[tuple]:
    """Apply the Coding-sheet edits; return the change-log rows."""

    log: list[tuple] = []
    col = header_map(ws)
    key_col = col["key"]

    def set_cell(row: int, name: str, new, key: str) -> None:
        cell = ws.cell(row=row, column=col[name])
        old = cell.value
        if old != new:
            cell.value = new
            log.append(("Coding", cell.coordinate, name, key, old, new))

    # 3a. D4 recode with an audit note per row.
    for key, (old_expected, new, basis) in D4_RECODE.items():
        row = find_row(ws, key_col, key)
        if ws.cell(row=row, column=col["population"]).value != "P":
            raise ValueError(f"{key}: not a primary study")
        old = ws.cell(row=row, column=col["D4_enc_fraction_class"]).value
        if old != old_expected:
            raise ValueError(f"{key}: D4 is {old!r}, expected {old_expected!r} before recoding")
        set_cell(row, "D4_enc_fraction_class", new, key)
        note = (f"D4 recoded in the second-round revision ({date}) under the revised Table 3 rule: "
                f"{old} -> {new}. Basis (Table 2 Enc. column / dataset documentation): {basis}.")
        old_note = ws.cell(row=row, column=col["coding_notes"]).value
        append_note(ws, row, col["coding_notes"], note)
        log.append(("Coding", ws.cell(row=row, column=col["coding_notes"]).coordinate, "coding_notes",
                    key, old_note, ws.cell(row=row, column=col["coding_notes"]).value))

    # 3b. yang2023application: secondary study, no longer tabulated.
    row = find_row(ws, key_col, "yang2023application")
    if ws.cell(row=row, column=col["population"]).value != "S":
        raise ValueError("yang2023application: expected population S")
    set_cell(row, "in_tables_3_6", "N", "yang2023application")
    set_cell(row, "group", "G2", "yang2023application")
    set_cell(row, "Corpus role / context", YANG_CONTEXT_NEW, "yang2023application")
    old_note = ws.cell(row=row, column=col["coding_notes"]).value
    append_note(ws, row, col["coding_notes"],
                f"Second-round revision ({date}): row removed from Tables 3-6 (secondary study); "
                "in_tables_3_6 set to N and group set to G2.")
    log.append(("Coding", ws.cell(row=row, column=col["coding_notes"]).coordinate, "coding_notes",
                "yang2023application", old_note, ws.cell(row=row, column=col["coding_notes"]).value))

    # 3c. liu2025transeca: evidence text consistent with V1 = NR.
    row = find_row(ws, key_col, "liu2025transeca")
    ev = ws.cell(row=row, column=col["evidence"]).value or ""
    if not ev.startswith(LIU_EVIDENCE_OLD_PREFIX):
        raise ValueError("liu2025transeca: evidence text does not start with the expected clause")
    set_cell(row, "evidence", LIU_EVIDENCE_NEW_PREFIX + ev[len(LIU_EVIDENCE_OLD_PREFIX):], "liu2025transeca")
    old_note = ws.cell(row=row, column=col["coding_notes"]).value
    append_note(ws, row, col["coding_notes"],
                f"Second-round revision ({date}): evidence wording aligned with V1 = NR "
                "(header inclusion and anonymisation not stated in the paper).")
    log.append(("Coding", ws.cell(row=row, column=col["coding_notes"]).coordinate, "coding_notes",
                "liu2025transeca", old_note, ws.cell(row=row, column=col["coding_notes"]).value))

    # 3d. Clear the two empty formulas in the blank spacer row (AL2:AM2).
    for name in ("validity_class", "nominal_flag"):
        cell = ws.cell(row=2, column=col[name])
        if isinstance(cell.value, str) and cell.value.strip() == "=":
            log.append(("Coding", cell.coordinate, name, "(blank spacer row)", cell.value, None))
            cell.value = None
    return log


def edit_codebook(ws) -> list[tuple]:
    """Replace the D4 operational criterion in the Codebook sheet."""

    log: list[tuple] = []
    col = header_map(ws)
    row = find_row(ws, col["Variable"], "D4_enc_fraction_class")
    for name, new in (("Operational criterion", D4_RULE_TEXT), ("Where to look", D4_WHERE_TO_LOOK)):
        cell = ws.cell(row=row, column=col[name])
        if cell.value != new:
            log.append(("Codebook", cell.coordinate, name, "D4_enc_fraction_class", cell.value, new))
            cell.value = new
    return log


def edit_legend(ws, date: str, extra_lines: list[tuple[str, str]]) -> list[tuple]:
    """Update the version line and append a 'Revision log' section to the Legend sheet."""

    log: list[tuple] = []
    # Version line (row 2, column B).
    cell = ws["B2"]
    old = cell.value
    new = (f"Corpus coding for the IJIS second-round revision ({date}); supersedes the version "
           f"of 2026-09-09 (see the Revision log below)")
    cell.value = new
    log.append(("Legend", "B2", "Version", "", old, new))

    # Section header + entries, styled like the existing 'Derived classifications' block.
    header_src_a, header_src_b = ws["A19"], ws["B19"]
    entry_src_a, entry_src_b = ws["A20"], ws["B20"]
    start = ws.max_row + 2  # leave one blank row, as between the existing sections
    ws.cell(row=start, column=1).value = f"Revision log — second-round revision ({date})"
    clone_style(header_src_a, ws.cell(row=start, column=1))
    clone_style(header_src_b, ws.cell(row=start, column=2))
    ws.merge_cells(start_row=start, start_column=1, end_row=start, end_column=2)
    ws.row_dimensions[start].height = ws.row_dimensions[19].height
    log.append(("Legend", f"A{start}", "section header", "", None, ws.cell(row=start, column=1).value))

    lines = [
        ("D4_enc_fraction_class",
         "Recoded for the 39 primary studies under the revised Table 3 rule (highest class among the "
         "evaluation datasets characterised in Table 2; datasets outside Table 2 are High only when "
         "encrypted by construction; NR when nothing can be classified). 20 rows changed; distribution "
         "now High 11 / Partial 3 / Low 14 / NR 11 (previously High 8 / Partial 11 / Low 0 / NR 20). "
         "The basis of every changed row is recorded in coding_notes."),
        ("nominal_flag",
         "Unchanged formula; liu2025transeca changes from substantive to nominal because D4 = Low. "
         "Encrypted-traffic claim classification now 15 nominal / 5 substantive (previously 14 / 6)."),
        ("yang2023application",
         "Secondary (review) study: in_tables_3_6 set to N and group set to G2; its row was removed "
         "from Tables 3-6 in the revised manuscript. Corpus counts (39 P / 41 S / 7 M) unchanged."),
        ("liu2025transeca",
         "Evidence wording aligned with the V1 = NR coding: whether IP addresses and ports are removed "
         "from the 784-byte representation is not stated in the paper."),
        ("Codebook",
         "Operational criterion of D4_enc_fraction_class replaced by the revised rule."),
        ("Prevalence",
         "COUNTIFS formulas restored in columns C-D (the previous file stored cached values in cells "
         "whose formula element was empty). All counts other than D4 and nominal_flag reproduce the "
         "previous values."),
        ("Coding",
         "Empty formula cells AL2:AM2 (blank spacer row) cleared."),
    ] + extra_lines
    r = start
    for label, text in lines:
        r += 1
        ws.cell(row=r, column=1).value = label
        ws.cell(row=r, column=2).value = text
        clone_style(entry_src_a, ws.cell(row=r, column=1))
        clone_style(entry_src_b, ws.cell(row=r, column=2))
        ws.row_dimensions[r].height = fitted_height(text)
        log.append(("Legend", f"A{r}:B{r}", "revision log", label, None, text))

    # Existing rows whose column-B text is longer than one line but whose height
    # is fixed at 15 pt (rows 2, 10, 20, 21) are clipped on screen; give them a
    # fitted height (formatting only, content untouched).
    for rr in range(2, start):
        text = ws.cell(row=rr, column=2).value
        if isinstance(text, str) and ws.cell(row=rr, column=2).alignment.wrap_text:
            ws.row_dimensions[rr].height = max(ws.row_dimensions[rr].height or 15, fitted_height(text))
    return log


def fitted_height(text: str, chars_per_line: int = 105, line_pt: float = 15.0) -> float:
    """Row height (points) that shows ``text`` wrapped in the 95-character-wide column B."""

    lines = max(1, -(-len(text) // chars_per_line))  # ceiling division
    return line_pt * lines


def restore_prevalence_formulas(ws_prev, ws_coding) -> list[tuple]:
    """Write COUNTIFS formulas into Prevalence!C11:D69 (count and share of the primary studies)."""

    log: list[tuple] = []
    coding_cols = header_map(ws_coding)
    first, last = 3, ws_coding.max_row  # data rows of the Coding sheet (row 2 is a blank spacer)
    pop_range = f"Coding!$E${first}:$E${last}"
    for r in range(11, ws_prev.max_row + 1):
        var = ws_prev.cell(row=r, column=1).value
        val = ws_prev.cell(row=r, column=2).value
        if var is None or val is None:
            continue
        if var not in coding_cols:
            raise KeyError(f"Prevalence row {r}: variable {var!r} not found in the Coding header")
        letter = get_column_letter(coding_cols[var])
        count_f = f'=COUNTIFS({pop_range},"P",Coding!${letter}${first}:${letter}${last},$B{r})'
        share_f = f"=IF($B$2=0,\"\",C{r}/$B$2)"
        for c, formula in ((3, count_f), (4, share_f)):
            cell = ws_prev.cell(row=r, column=c)
            old = cell.value
            cell.value = formula
            log.append(("Prevalence", cell.coordinate, var, val, old, formula))
    return log


def export_comments(ws, path: Path) -> int:
    """Write every cell note of ``ws`` to a CSV and return how many were exported."""

    col_names = {c.column: c.value for c in ws[1]}
    rows = []
    for row in ws.iter_rows():
        for cell in row:
            if cell.comment:
                rows.append((cell.coordinate, col_names.get(cell.column), ws.cell(row=cell.row, column=1).value,
                             cell.comment.author, cell.comment.text))
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cell", "column", "key", "author", "note"])
        w.writerows(rows)
    return len(rows)


def strip_comments(ws) -> int:
    """Remove every cell note from ``ws``; return how many were removed."""

    n = 0
    for row in ws.iter_rows():
        for cell in row:
            if cell.comment:
                cell.comment = None
                n += 1
    return n


def write_log(path: Path, log: list[tuple]) -> None:
    """Write the change log (one row per changed cell) as CSV."""

    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sheet", "cell", "column", "key", "old_value", "new_value"])
        w.writerows(log)


def main() -> None:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--input", required=True, type=Path, help="original S1 workbook")
    parser.add_argument("--out-dir", required=True, type=Path, help="directory for the outputs")
    parser.add_argument("--date", default="2026-11-27", help="revision date written into the workbook")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    stem = args.input.stem
    out_clean = args.out_dir / f"{stem}.xlsx"
    out_notes = args.out_dir / f"{stem}_with_audit_notes.xlsx"
    inventory = args.out_dir / "S1_audit_notes_inventory.csv"
    change_log = args.out_dir / "S1_change_log.csv"

    # --- variant 1: audit notes preserved -----------------------------------
    wb = load_workbook(args.input)
    log = []
    log += edit_coding(wb["Coding"], args.date)
    log += edit_codebook(wb["Codebook"])
    log += restore_prevalence_formulas(wb["Prevalence"], wb["Coding"])
    log += edit_legend(wb["Legend"], args.date, extra_lines=[])
    n_notes = export_comments(wb["Coding"], inventory)
    wb.save(out_notes)

    # --- variant 2: audit notes removed (same edits, plus one more log line) --
    wb = load_workbook(args.input)
    log2 = []
    log2 += edit_coding(wb["Coding"], args.date)
    log2 += edit_codebook(wb["Codebook"])
    log2 += restore_prevalence_formulas(wb["Prevalence"], wb["Coding"])
    removed = strip_comments(wb["Coding"])
    log2 += edit_legend(wb["Legend"], args.date, extra_lines=[
        ("Cell notes",
         f"{removed} internal audit notes (cell comments) removed from the Coding sheet; the full "
         "inventory is kept by the authors in S1_audit_notes_inventory.csv.")])
    wb.save(out_clean)
    write_log(change_log, log2)

    # --- summary --------------------------------------------------------------
    n_d4 = sum(1 for s, c, name, *_ in log2 if s == "Coding" and name == "D4_enc_fraction_class")
    print(f"D4 recodes applied        : {n_d4} (expected {len(D4_RECODE)})")
    print(f"audit notes exported      : {n_notes} -> {inventory}")
    print(f"audit notes removed       : {removed} (clean variant only)")
    print(f"changed cells (clean)     : {len(log2)} -> {change_log}")
    print(f"written                   : {out_clean}\n                            {out_notes}")
    print("NOTE: run recalc.py on both workbooks so that cached formula values are refreshed.")


if __name__ == "__main__":
    main()
