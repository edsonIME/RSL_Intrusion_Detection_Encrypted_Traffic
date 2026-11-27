# S1 round-2 tools

`edit_s1_round2.py` applies the second-round edits to the previous
`Supplementary_Material_S1_Corpus_Coding.xlsx` (D4 recode under the revised
Table 3 rule, yang2023application de-tabulated, liu2025transeca evidence wording,
Codebook D4 rule, Prevalence COUNTIFS formulas restored, Legend revision log).
`verify_s1_round2.py` re-checks the result independently (distributions,
Prevalence counts vs. Python counts, cell-by-cell diff against the original).
`S1_change_log.csv` (one row per changed cell) is the output of the edit script.

## Post-review adjustments (v2.0.1)

`d4_profile.py` lists, for every primary study, the class of each evaluation
dataset under the Table 3 rule and the profile of the study (uniform, mixed,
partly characterised, NR); it re-derives D4 and checks it against the S1 column.
`edit_s1_round2b.py` applies the v2.0.1 adjustments to the second-round
workbook: it appends the columns `D4_dataset_classes` and `D4_profile` to the
Coding sheet (39 primary studies), documents them in the Codebook, refreshes
`ref_no` with the reference numbers of the compiled revised manuscript (read
from its `template.aux`) and records the changes in the Legend sheet. No coded
value, formula or Prevalence count changes. `S1_change_log_v2.0.1.csv` is its
cell-by-cell output.

Cached formula values were refreshed with LibreOffice after editing.
