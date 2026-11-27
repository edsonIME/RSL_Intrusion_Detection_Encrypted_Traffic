#!/usr/bin/env python3
"""Per-study D4 profile: how the Table 3 "highest class" rule was reached.

For every primary study in S1 (population = P) the script lists the class of
each evaluation dataset under the Table 3 rule (Yes -> High, Partial ->
Partial, No -> Low; n/c and unlisted datasets carry no information unless
encrypted by construction) and derives a *profile* of the study:

  uniform   every classifiable dataset has the same class and no dataset is
            uncharacterised (the study's D4 is unambiguous);
  mixed     classifiable datasets of different classes (D4 = the highest,
            so the study also evaluates on datasets of a lower class);
  partly characterised
            at least one dataset is uncharacterised (n/c, or outside Table 2
            and not encrypted by construction) and at least one is classified;
  NR        no evaluation dataset can be classified.

The dataset classes are those of Table 2 of the manuscript (Enc. column) plus
the by-construction exceptions of the Table 3 rule; the derived D4 is
re-checked against the S1 column at the same time.  Output: a CSV with one row per study and a summary on stdout.

Usage:
    python d4_profile.py --s1 S1.xlsx --out d4_profile.csv
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

import openpyxl

# Table 2 "Enc." classes and the by-construction exceptions used by the Table 3 rule.
TABLE2_CLASS = {"KDD CUP 99": "No", "NSL-KDD": "No", "Kyoto 2006+": "No", "UNSW-NB15": "n/c",
                "ISCXVPN2016": "No", "ISCXTor2016": "Partial", "USTC-TFC2016": "No", "CICIDS2017": "n/c",
                "CSE-CIC-IDS2018": "n/c", "Bot-IoT": "No", "CIRA-CIC-DoHBrw-2020": "Yes", "HIKARI-2021": "Yes",
                "CICIoT2022": "n/c", "X-IIoTID": "n/c", "CSTNET-TLS1.3": "Yes"}
BY_CONSTRUCTION_HIGH = {"CESNET-QUIC22", "DAQUIC", "other:VPN time-series dataset (Kotak et al., Zenodo 13301379)",
                        "other:DoH-Tunnel-Traffic-HKD", "other:DoH-DGA-Malware-Traffic-HKD", "other:Android DoH dataset (authors)",
                        "other:NUDT_MobileTraffic", "other:Encrypted traffic feature dataset (Rehman and Nam 2023)"}
PRIVATE_HIGH_BY_DOCUMENTATION = {"kumar2023machine", "sharma2025hybrid"}  # private TLS-only captures, coded High from the papers' own description


def d4_rule(d1: str, key: str) -> str:
    """Apply the Table 3 rule to a D1 string (highest class; NR when nothing is classifiable)."""
    order = {"High": 3, "Partial": 2, "Low": 1}
    best = None
    for name in [x.strip() for x in str(d1).split(";")]:
        cls = dataset_class(name, key)
        if cls and (best is None or order[cls] > order[best]):
            best = cls
    return best or "NR"

ORDER = {"High": 3, "Partial": 2, "Low": 1}


def dataset_class(name: str, key: str) -> str | None:
    """Class of one dataset under the Table 3 rule (None = no information)."""
    if name in TABLE2_CLASS:
        return {"Yes": "High", "Partial": "Partial", "No": "Low", "n/c": None}[TABLE2_CLASS[name]]
    if name in BY_CONSTRUCTION_HIGH or (name == "private" and key in PRIVATE_HIGH_BY_DOCUMENTATION):
        return "High"
    return None


def profile(d1: str, key: str) -> tuple[str, str, str]:
    """Return (derived D4, profile, per-dataset classes as text)."""
    names = [x.strip() for x in str(d1).split(";") if x.strip()]
    classes = {n: dataset_class(n, key) for n in names}
    text = "; ".join(f"{n} = {c or 'n/c'}" for n, c in classes.items())
    known = [c for c in classes.values() if c]
    if not known:
        return "NR", "NR", text
    d4 = max(known, key=ORDER.__getitem__)
    if len(known) < len(classes):
        prof = "partly characterised"
    elif len(set(known)) > 1:
        prof = "mixed"
    else:
        prof = "uniform"
    return d4, prof, text


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--s1", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    wb = openpyxl.load_workbook(args.s1, data_only=True)
    ws = wb["Coding"]
    hdr = {c.value: i for i, c in enumerate(ws[1], 1) if c.value}
    rows = []
    for r in range(3, ws.max_row + 1):
        if ws.cell(r, hdr["population"]).value != "P":
            continue
        key = ws.cell(r, hdr["key"]).value
        ref = ws.cell(r, hdr["ref_no"]).value
        d1 = ws.cell(r, hdr["D1_datasets"]).value
        d4_s1 = ws.cell(r, hdr["D4_enc_fraction_class"]).value
        d4, prof, text = profile(d1, key)
        assert d4 == d4_rule(d1, key) == d4_s1, (key, d4, d4_rule(d1, key), d4_s1)
        lower = sorted({c for c in (dataset_class(n.strip(), key) for n in str(d1).split(";")) if c and ORDER[c] < ORDER.get(d4, 0)},
                       key=ORDER.__getitem__)
        rows.append({"key": key, "ref_no": ref, "D1_datasets": d1, "D4": d4_s1, "D4_profile": prof,
                     "n_datasets": len([x for x in str(d1).split(";") if x.strip()]),
                     "lower_classes_also_evaluated": ", ".join(lower),
                     "dataset_classes": text})

    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    print(f"{len(rows)} primary studies; D4 column of S1 reproduced for all of them")
    print("profile counts:", dict(Counter(r["D4_profile"] for r in rows)))
    print("profile by D4 class:")
    for d4 in ("High", "Partial", "Low", "NR"):
        sub = [r for r in rows if r["D4"] == d4]
        print(f"  {d4:8s} n={len(sub):2d}  ", dict(Counter(r["D4_profile"] for r in sub)))
    print("multi-dataset studies:", sum(1 for r in rows if r["n_datasets"] > 1),
          "| single-dataset:", sum(1 for r in rows if r["n_datasets"] == 1))
    print("\nstudies whose D4 exceeds the class of at least one of their datasets:")
    for r in rows:
        if r["lower_classes_also_evaluated"]:
            print(f"  [{r['ref_no']}] {r['key']:26s} D4={r['D4']:7s} also on: {r['lower_classes_also_evaluated']:12s} | {r['dataset_classes']}")
    print("\nstudies with at least one uncharacterised dataset (profile = partly characterised):")
    for r in rows:
        if r["D4_profile"] == "partly characterised":
            print(f"  [{r['ref_no']}] {r['key']:26s} D4={r['D4']:7s} | {r['dataset_classes']}")


if __name__ == "__main__":
    main()
