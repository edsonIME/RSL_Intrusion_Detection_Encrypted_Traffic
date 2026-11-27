#!/usr/bin/env python3
"""Post-review adjustments to Supplementary Material S1 (candidate v2.0.1).

Starting from the clean second-round workbook (the file committed as
supplementary/Supplementary_Material_S1_Corpus_Coding.xlsx), this script

  1. refreshes ``ref_no`` (Coding sheet) with the reference-list numbers of the
     compiled revised manuscript, read from its ``template.aux`` (``\\bibcite``
     entries).  The previous values followed the numbering of an earlier
     version of the manuscript and matched neither the reviewed nor the revised
     reference list.  Rows whose BibTeX key is not cited keep an empty cell;
  2. appends two columns to the Coding sheet, filled for the 39 primary studies:
       D4_dataset_classes  the class of every evaluation dataset listed in
                           D1_datasets under the Table 3 rule
                           (e.g. "ISCXVPN2016 = Low; CSTNET-TLS1.3 = High");
       D4_profile          uniform | mixed | partly characterised | NR (see d4_profile.py);
  3. documents both variables in the Codebook sheet and records the changes in
     the Legend sheet (version line and a new revision-log section).

Formulas (validity_class, nominal_flag, Prevalence COUNTIFS) are untouched:
the new columns are appended after the last column, so no reference shifts.
A CSV change log lists every modified cell.

Usage:
    python edit_s1_round2b.py --src S1.xlsx --aux template.aux --out S1_v2.0.1.xlsx
                              --log S1_change_log_v2.0.1.csv [--date YYYY-MM-DD]
"""

import argparse
import copy
import csv
import re
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d4_profile import profile  # noqa: E402  (same rule and dictionaries as the cross-check)

NEW_COLUMNS = [
    ("D4_dataset_classes",
     "Class of each evaluation dataset listed in D1_datasets under the Table 3 rule",
     "text (dataset = High|Partial|Low|n/c; '; '-separated)",
     "For every dataset in D1_datasets: Table 2 class mapped Yes -> High, Partial -> Partial, "
     "No -> Low; n/c for datasets marked n/c in Table 2 or not listed there, unless the "
     "documentation establishes encryption by construction (then High). "
     "D4_enc_fraction_class is the highest class in this list.",
     "Manuscript Table 2 (Enc. column); dataset documentation",
     "Transparency of the D4 rule for multi-dataset studies"),
    ("D4_profile",
     "How the D4 class was reached",
     "uniform|mixed|partly characterised|NR",
     "uniform: all classifiable datasets share one class and none is uncharacterised; "
     "mixed: classifiable datasets of different classes (D4 is the highest, so the study also "
     "evaluates on datasets of a lower class); partly characterised: at least one dataset is uncharacterised "
     "(n/c) and at least one is classified; NR: no evaluation dataset can be classified.",
     "Derived from D4_dataset_classes",
     "Transparency of the D4 rule for multi-dataset studies"),
]


def header_map(ws) -> dict[str, int]:
    return {c.value: c.column for c in ws[1] if c.value is not None}


def clone_style(src, dst) -> None:
    if src.has_style:
        dst.font = copy.copy(src.font)
        dst.fill = copy.copy(src.fill)
        dst.border = copy.copy(src.border)
        dst.alignment = copy.copy(src.alignment)
        dst.number_format = src.number_format


def fitted_height(text: str, chars_per_line: int = 105, line_pt: float = 15.0) -> float:
    return line_pt * max(1, -(-len(text) // chars_per_line))


def bibcite_map(aux: Path) -> dict[str, int]:
    out = {}
    for line in aux.read_text(errors="ignore").splitlines():
        m = re.match(r"\\bibcite\{([^}]+)\}\{(\d+)\}", line)
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def refresh_ref_no(ws, numbers: dict[str, int], log: list) -> tuple[int, int]:
    col = header_map(ws)
    changed = filled = 0
    for r in range(3, ws.max_row + 1):
        key = ws.cell(r, col["key"]).value
        if not key:
            continue
        cell = ws.cell(r, col["ref_no"])
        new = numbers.get(key)
        if new is None:
            continue  # not cited in the compiled manuscript: leave as is (empty)
        filled += 1
        if cell.value != new:
            log.append(("Coding", cell.coordinate, "ref_no", key, cell.value, new))
            cell.value = new
            changed += 1
    return filled, changed


def add_d4_columns(ws, log: list) -> dict[str, int]:
    col = header_map(ws)
    last = ws.max_column
    hdr_src = ws.cell(1, col["D4_enc_fraction_class"])
    counts = {}
    for i, (name, *_rest) in enumerate(NEW_COLUMNS, start=1):
        c = last + i
        ws.cell(1, c).value = name
        clone_style(hdr_src, ws.cell(1, c))
        ws.column_dimensions[openpyxl.utils.get_column_letter(c)].width = 60 if i == 1 else 12
        log.append(("Coding", ws.cell(1, c).coordinate, "header", name, None, name))
    for r in range(3, ws.max_row + 1):
        if ws.cell(r, col["population"]).value != "P":
            continue
        key = ws.cell(r, col["key"]).value
        d1 = ws.cell(r, col["D1_datasets"]).value
        d4, prof, text = profile(d1, key)
        assert d4 == ws.cell(r, col["D4_enc_fraction_class"]).value, (key, d4)
        for i, value in enumerate((text, prof), start=1):
            cell = ws.cell(r, last + i)
            cell.value = value
            clone_style(ws.cell(r, col["D4_enc_fraction_class"]), cell)
            log.append(("Coding", cell.coordinate, NEW_COLUMNS[i - 1][0], key, None, value))
        counts[prof] = counts.get(prof, 0) + 1
    return counts


def add_codebook_rows(ws, log: list) -> None:
    col = header_map(ws)
    src_row = next(r for r in range(2, ws.max_row + 1) if ws.cell(r, col["Variable"]).value == "D4_enc_fraction_class")
    insert_at = src_row + 1
    ws.insert_rows(insert_at, amount=len(NEW_COLUMNS))
    for i, (name, question, allowed, criterion, where, purpose) in enumerate(NEW_COLUMNS):
        r = insert_at + i
        values = {"Block": "D", "Variable": name, "Question": question, "Allowed values": allowed,
                  "Operational criterion": criterion, "Where to look": where, "Analysis / purpose": purpose}
        for h, v in values.items():
            cell = ws.cell(r, col[h])
            cell.value = v
            clone_style(ws.cell(src_row, col[h]), cell)
        ws.row_dimensions[r].height = max(30, fitted_height(criterion, chars_per_line=60))
        log.append(("Codebook", f"A{r}:G{r}", "new variable", name, None, criterion))


def update_legend(ws, date: str, counts: dict[str, int], ref_stats: tuple[int, int], log: list) -> None:
    old = ws["B2"].value
    new = (f"Corpus coding for the IJIS second-round revision, v2.0.1 ({date}): adds the per-dataset "
           f"D4 columns and refreshes ref_no; coding values unchanged since the version of 2026-11-27")
    ws["B2"].value = new
    ws.row_dimensions[2].height = fitted_height(new)
    log.append(("Legend", "B2", "Version", "", old, new))
    header_a, header_b, entry_a, entry_b = ws["A19"], ws["B19"], ws["A20"], ws["B20"]
    start = ws.max_row + 2
    ws.cell(start, 1).value = f"Revision log — post-review adjustments ({date})"
    clone_style(header_a, ws.cell(start, 1)); clone_style(header_b, ws.cell(start, 2))
    ws.merge_cells(start_row=start, start_column=1, end_row=start, end_column=2)
    ws.row_dimensions[start].height = ws.row_dimensions[19].height
    filled, changed = ref_stats
    lines = [
        ("ref_no",
         f"Refreshed with the reference-list numbers of the compiled revised manuscript ({filled} cited "
         f"keys numbered, {changed} values changed). The previous numbers followed an earlier version of "
         f"the reference list. The BibTeX key remains the stable identifier."),
        ("D4_dataset_classes / D4_profile",
         "Two columns appended to the Coding sheet (after basis_V6) for the 39 primary studies: the class "
         "of every evaluation dataset under the Table 3 rule, and the profile of the study (uniform "
         f"{counts.get('uniform', 0)}, mixed {counts.get('mixed', 0)}, partly characterised {counts.get('partly characterised', 0)}, "
         f"NR {counts.get('NR', 0)}). D4_enc_fraction_class is unchanged (High 11 / Partial 3 / Low 14 / NR 11); "
         "the new columns only make explicit how the highest-class rule was applied to studies that use "
         "several datasets."),
        ("Codebook", "Definitions of D4_dataset_classes and D4_profile added after D4_enc_fraction_class."),
        ("Formulas", "validity_class, nominal_flag and all Prevalence formulas unchanged; no coded value changed."),
    ]
    r = start
    for label, text in lines:
        r += 1
        ws.cell(r, 1).value = label
        ws.cell(r, 2).value = text
        clone_style(entry_a, ws.cell(r, 1)); clone_style(entry_b, ws.cell(r, 2))
        ws.row_dimensions[r].height = fitted_height(text)
        log.append(("Legend", f"A{r}:B{r}", "revision log", label, None, text))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--aux", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--log", required=True, type=Path)
    ap.add_argument("--date", default="2026-11-27")
    args = ap.parse_args()

    wb = openpyxl.load_workbook(args.src)  # formulas preserved (no data_only)
    log: list = []
    numbers = bibcite_map(args.aux)
    ref_stats = refresh_ref_no(wb["Coding"], numbers, log)
    counts = add_d4_columns(wb["Coding"], log)
    add_codebook_rows(wb["Codebook"], log)
    update_legend(wb["Legend"], args.date, counts, ref_stats, log)
    wb.save(args.out)

    with args.log.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sheet", "cell", "column", "key", "old", "new"])
        w.writerows(log)
    print(f"ref_no: {ref_stats[0]} cited keys numbered, {ref_stats[1]} changed | D4 profiles: {counts}")
    print(f"written {args.out} and {args.log} ({len(log)} logged changes)")


if __name__ == "__main__":
    main()
