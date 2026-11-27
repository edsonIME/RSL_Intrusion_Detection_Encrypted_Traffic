# S1 round-2 tools

`edit_s1_round2.py` applies the second-round edits to the previous
`Supplementary_Material_S1_Corpus_Coding.xlsx` (D4 recode under the revised
Table 3 rule, yang2023application de-tabulated, liu2025transeca evidence wording,
Codebook D4 rule, Prevalence COUNTIFS formulas restored, Legend revision log).
`verify_s1_round2.py` re-checks the result independently (distributions,
Prevalence counts vs. Python counts, cell-by-cell diff against the original).
`S1_change_log.csv` (one row per changed cell) is the output of the edit script.

Cached formula values were refreshed with LibreOffice after editing.
