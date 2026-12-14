# Intrusion Detection in Encrypted Network Traffic: A Systematic Review and Validity-Oriented Analysis of Learning-Based Approaches

**Edson Barbosa de Souza · Paulo César Pellanda · Ronaldo Moreira Salles**

*International Journal of Information Security* (Springer Nature) — revised Round-2 manuscript (2026; under review, not yet a published article).

This repository provides the **systematic-review audit materials** and the **code, records, and reproducibility documentation for the illustrative validity-oriented case study in Section 7.2**. The review and the case study are distinct components: the review examines the methodological validity of a literature corpus, while the empirical component evaluates two composite implementations of one published DNS-over-HTTPS (DoH) detection protocol.

**Corresponding author:** Edson Barbosa de Souza — edsonbsouza@ime.eb.br

| Author (manuscript order) | Affiliation in the revised manuscript |
| --- | --- |
| Edson Barbosa de Souza | Dept. of Defense Engineering, Military Institute of Engineering (IME), Rio de Janeiro, Brazil |
| Paulo César Pellanda | Dept. of Defense Engineering, Military Institute of Engineering (IME), Rio de Janeiro, Brazil |
| Ronaldo Moreira Salles | CIICESI, ESTG, Polytechnic of Porto (IPP), Porto, Portugal |

**Reproducibility snapshot cited by the manuscript and response letter:** [`a0379ec5b266`](https://github.com/edsonIME/RSL_Intrusion_Detection_Encrypted_Traffic/commit/a0379ec5b266c90ce4bc3b5ae7e075ea5f4bc9a6), tag `v2.0.2-ijis-round2`.

> **Versioning notice.** The commit above fixes the **research artifacts referred to by the submitted manuscript**, not any later edits to this README. A newly committed README or a correction to citation metadata creates a new repository revision; it does not retroactively modify the cited commit. Preserve that snapshot and update the manuscript's commit reference only if the authors intentionally designate a new complete release snapshot.

> **Note on S2 (added 14 Dec 2026).** The PRISMA 2020 checklist (S2) contained in snapshot `a0379ec5b266` predates the second-round changes to the manuscript. Its location column follows an earlier numbering of sections, tables and appendices; item 25 states that the manuscript has no funding statement (it now has one: CAPES, Finance Code 001); and item 20a gives 14 nominal and 6 substantive encrypted-traffic claims (now 15 and 5). The corrected checklist, aligned with the manuscript under review, is in tag `v2.0.3-ijis-round2` ([S2 at that tag](https://github.com/edsonIME/RSL_Intrusion_Detection_Encrypted_Traffic/blob/v2.0.3-ijis-round2/supplementary/Supplementary_Material_S2_PRISMA_2020_Checklist.xlsx)); [`S2_change_log.csv`](supplementary/S2_change_log.csv) lists every changed cell. The tag differs from the cited snapshot only in S2, its change log, `README.md` and `CITATION.cff`; code, results, S1 and S3 are unchanged.

## Abstract — reproduced from the final manuscript

Privacy-preserving transport protocols such as TLS 1.3 and QUIC limit payload visibility, and learning-based intrusion detectors for encrypted traffic often report performance under unrealistic assumptions. This paper presents a systematic review of 87 records from 2020–2026 (39 primary and 41 secondary studies, 7 dataset or methodology papers), following PRISMA (Preferred Reporting Items for Systematic Reviews and Meta-Analyses) and focused on methodological validity: input representation, validation and model-selection protocols, preprocessing, resampling, splitting and dataset characteristics. A complementary validity-oriented case study re-implements Task 2 of a published DNS-over-HTTPS (DoH) detection protocol under two composite instantiations across 30 matched Monte Carlo repetitions with per-epoch and per-run logging: a baseline with pre-split feature ranking and scaling and test-set model selection, and a validity-oriented protocol with training-only preprocessing, validation-set model selection and a held-out test set. The two protocols yielded statistically equivalent estimates (F1 $0.9990\pm0.0002$ versus $0.9990\pm0.0003$; paired difference $+0.00001$, 95% CI $[-0.00011,+0.00014]$), and the realised bias of selecting the reporting epoch on the test partition was $5\times10^{-5}$. On this benchmark the at-risk choices did not measurably inflate the reported performance relative to the validity-oriented protocol; near-ceiling figures are consistent with the separability of the dataset rather than with evaluation artefacts, and are correspondingly weak evidence of generalisation. A validity-aware taxonomy and best practices for reproducible evaluation are also proposed. Overall, reported detection performance is shaped by dataset characteristics and under-reported protocol choices; stricter validation is needed before reported figures can be read as evidence of generalisation.

**Keywords (exactly as in the revised manuscript):** Encrypted-traffic intrusion detection; Intrusion detection systems; Deep learning; Data leakage; Validation protocols; Shortcut learning.

## 1. Scope and contributions

The systematic literature review (SLR) covers **87 records from 2020–2026**: **39 primary experimental studies**, **41 secondary studies**, and **7 dataset, benchmark-audit, or methodology papers**. These are mutually exclusive categories; background-only references are not part of the 87-record corpus. Thirty-four of the 39 primary studies are discussed individually in manuscript **Tables 4–7**, and the remaining five are represented in the **39-study corpus-level validity matrix (Table 8)**.

The paper's contributions include:

1. A review of learning-based intrusion detection in encrypted network traffic, including dataset realism, encrypted-traffic claims, validation design, and reporting practices.
2. A two-layer taxonomy separating **research scope** (A, B1, B2) from **operational validity and reporting evidence** (V1–V9 and D1–D4).
3. An auditable assessment of 39 primary studies, with a study-level evidence record in Supplementary Material S1.
4. Prescriptive guidance and a reproducibility checklist (manuscript Appendix G, Table 23).
5. An illustrative, **Task-2-specific** DoH case study comparing two composite evaluation protocols across 30 matched Monte Carlo repetitions, supported by per-run, per-epoch, per-sample, and model-checkpoint artifacts.

The case study is **not** a full reproduction of the published multi-task MTL-DoHTA system, a causal ablation of individual preprocessing choices, or an external-deployment validation. Near-ceiling benchmark performance is not presented as proof of generalization.

## 2. Review protocol and research questions

The manuscript follows **PRISMA 2020** and uses a **Population–Intervention–Comparison–Outcome (PICO)** framework (Section 3). The review protocol **was not prospectively registered**. Initial searches were performed in **May 2025**; alerts subsequently identified eligible additions through the 2026 manuscript window. The exact source-specific query execution dates and individual alert-update dates were not retained (manuscript Section 3.5 and Appendix C).

### Research Questions (verbatim from Section 3.2)

1. **RQ1:** Which ML and DL architectures and techniques have been used for intrusion detection in encrypted network traffic?
2. **RQ2:** Among the approaches identified in RQ1, which appear most promising, and what limitations are reported?
3. **RQ3:** Which public datasets are most frequently used in recent studies, and what limitations do they present for encrypted-traffic intrusion detection?
4. **RQ4:** Which evaluation metrics are most commonly used to assess and compare the performance of the proposed intrusion detection systems?
5. **RQ5:** What challenges and limitations are reported in terms of computational cost, privacy, scalability, and generalization to real traffic for the identified approaches?

### Bibliographic sources, search scope, and eligibility

The four bibliographic sources are **Scopus**, **IEEE Xplore Digital Library**, **Web of Science**, and **Google Scholar**. The initial query sets distinguish reviews from broader document searches (the odd- and even-numbered queries in manuscript Appendix A, Listings 1–8). The initial Google Scholar interface query used a **2020–2025** publication-year restriction; the **final review corpus** spans **2020–2026** after subsequent updates. These are not interchangeable date ranges.

The review considers English-language peer-reviewed works from 2020 onward concerning learning-based intrusion/anomaly detection in network traffic, including methodological supporting studies relevant to encrypted traffic. Studies lacking reproducible experiments, lacking a relevant intrusion-detection connection, unavailable in full text, or restricted to narrowly domain-specific assumptions with limited transfer to general TCP/IP settings were excluded according to Section 3.3. Citation count was **not** an eligibility or quality filter.

Title/abstract screening and full-text assessment were performed by the **first author**; **10 uncertain records** were discussed with coauthors and resolved by consensus. There was no independent duplicate screening, no corresponding inter-rater agreement statistic, and no prospectively registered protocol. These are acknowledged review limitations, not claims of a multi-reviewer blinded screening process.

### Exact PRISMA 2020 flow (manuscript Figure 1)

**Identification: eight searches across four sources.** The figures below are the individual counts printed in the manuscript's PRISMA diagram; the two query types within each source are not additional independent databases.

| Bibliographic source | Review-only query | All-document query | Subtotal |
| --- | ---: | ---: | ---: |
| Scopus | 433 | 23,751 | 24,184 |
| IEEE Xplore | 1,795 | 19,135 | 20,930 |
| Web of Science | 643 | 21,870 | 22,513 |
| Google Scholar | 511 | 7,960 | 8,471 |
| **Total identified** | **3,382** | **72,716** | **76,098** |

| PRISMA stage | Records | Arithmetic / interpretation |
| --- | ---: | --- |
| Identified from database searches | 76,098 | Sum of all eight query counts |
| Duplicate records removed before screening | 500 | DOI/title duplicate checking |
| Records screened | 75,598 | 76,098 − 500 |
| Records excluded at screening | 74,599 | Title/abstract screening |
| Reports sought for retrieval | 999 | 75,598 − 74,599 |
| Reports not retrieved | 201 | Full texts unavailable; author contact attempts reported |
| Reports assessed for eligibility | 798 | 999 − 201 |
| Reports excluded at full-text stage | 711 | Out of scope or domain-specific |
| **Records included** | **87** | **798 − 711** |
| Primary experimental studies | 39 | Studies with a trained and evaluated detector/classifier and reported metrics |
| Secondary studies | 41 | Literature reviews and secondary syntheses |
| Dataset / benchmark-audit / methodology papers | 7 | Supporting studies included in the 87-record corpus |

The year-by-year counts shown in manuscript Figure 2 are **2020: 9; 2021: 11; 2022: 9; 2023: 14; 2024: 12; 2025: 31; 2026: 1**, summing to 87. The 2026 entry does not imply that the original May 2025 search already included 2026 publications.

The [PRISMA 2020 checklist (S2)](supplementary/Supplementary_Material_S2_PRISMA_2020_Checklist.xlsx) is the completed checklist; it should not be confused with the manuscript's PRISMA flowchart (Figure 1).

## 3. Research-scope taxonomy and validity coding

The manuscript defines two complementary levels of analysis in Section 5:

**Level 1 — research scope (Figure 4; 39 primary studies):**

| Scope | Exact operational focus | Studies |
| --- | --- | ---: |
| **A** | General IDS without an encrypted-traffic focus | **19** |
| **B1** | Encrypted-traffic IDS with attack/malicious detection as the target | **7** |
| **B2** | Encrypted-traffic classification with a non-IDS target | **13** |
| **Total** | | **39** |

**Level 2 — operational coding (manuscript Table 3).** The full decision rules and evidentiary justifications are in S1 and the manuscript; the following is a compact index, not a replacement for the codebook.

| Code | Dimension | Allowed values / operational meaning |
| --- | --- | --- |
| **V1** | Identifier/header-artifact exposure | Y / N / NR; IP/MAC, L4 ports, identity hostnames/SNI, ASN, TCP sequence/acknowledgment fields, absolute timestamps or unmasked raw headers |
| **V2** | Validation/model-selection protocol | Y / N / NR; whether model selection is separated from the final test |
| **V2 type** | Validation mechanism | holdout-val / k-fold / nested-cv / none / NR |
| **V3** | Data-dependent preprocessing scope | Y / N / NR / NA; whether fitted transformations precede partitioning or use evaluation data |
| **V4** | Resampling scope | Y / N / NR / NA; whether over-/under-sampling touches evaluation data |
| **V5** | Train/test split strategy | random / temporal / grouped / NR |
| **V5b** | Deduplication | Y / N / NR |
| **V6** | Strict cross-dataset evaluation | Y / N; training and testing on distinct datasets/captures |
| **V7** | Reported evaluation metrics | Free-text record of metrics |
| **V7a** | Accuracy only | Y / N |
| **V7b** | FPR/FAR or confusion matrix reported | Y / N |
| **V8** | Run-to-run uncertainty | Y / N |
| **V9** | Public code availability | Y / N / on-request |
| **D1** | Evaluation datasets | Standardized dataset names |
| **D2** | Availability of evaluation data | Y / N / mixed |
| **D3** | Explicit encrypted-traffic applicability claim | Y / N |
| **D4** | Encrypted share of evaluation data | High / Partial / Low / NR |

Derived **validity class** for a primary study:

- **At-risk** when `V1=Y`, `V2=N`, `V3=Y`, **or** `V4=Y`.
- **Indeterminate** when no at-risk criterion applies but at least one of `V1`, `V2`, or `V3` is `NR`.
- **Sound** otherwise **under this operational coding rule**; the label is not an external guarantee of validity.

Derived **encrypted-traffic claim status** applies to studies with `D3=Y`: **nominal** if the validity class is at-risk **or** `D4=Low`, **substantive** otherwise. Consequently, **substantive** and **sound** are different classifications.

**D4 is not a pooled percentage across a study's datasets.** Use the highest known class among the evaluation datasets. Manuscript Table 2 defines encrypted-session classes as **Yes ≥ 50%**, **Partial 10–50%**, **No < 10%**, and **n/c** when not characterized. Their D4 equivalents are respectively **High**, **Partial**, **Low**, and (when no usable classification exists) **NR**. A dataset absent from Table 2 is treated as High only if its documentation establishes encryption by construction (for example QUIC, DoH, VPN-tunneled or TLS-only); a measured share takes priority. Datasets with `n/c` contribute no class. S1 records the component dataset classes and the resulting profile in `D4_dataset_classes` and `D4_profile`.

### Corpus-level findings (39 primary studies)

| Validity class | Studies | Percentage |
| --- | ---: | ---: |
| At-risk | 23 | 59.0% |
| Indeterminate | 14 | 35.9% |
| Sound | 2 | 5.1% |

| D4 encrypted share | Studies | Percentage |
| --- | ---: | ---: |
| High | 11 | 28.2% |
| Partial | 3 | 7.7% |
| Low | 14 | 35.9% |
| NR | 11 | 28.2% |

Among the **20** primary studies explicitly claiming encrypted-traffic applicability, the derived claim status is **15 nominal (75.0%)** and **5 substantive (25.0%)**. Of the 39 studies, 31 used publicly available evaluation data, six private data, and two mixed sources.

Additional findings matching manuscript Tables 9–11: **30** random, **2** temporal, **2** grouped and **5** unreported split strategies; **3** explicit deduplication reports; **2** strict cross-dataset evaluations; **1** study reporting accuracy alone; **7** reporting FPR/FAR or a confusion matrix; **1** reporting run-to-run variability; and **6** releasing public source code. These counts concern what the papers reported, not causal demonstrations that each methodological choice inflated results.

## 4. Datasets in the revised manuscript (Table 2)

The following table mirrors **all 15 named rows** of the manuscript's dataset comparison, including its published-year field, encryption-share classification, realism assessment, encrypted-attack relevance, and number of **primary corpus studies using that dataset**. The `Studies` column must **not** be interpreted as the total number of publications in the literature. `n/c` means *not characterized*; `Med` means one of background traffic or attacks is generated/synthetic.

| Dataset | Enc. | Year | Traffic | Realism | Enc-IDS | Studies | Manuscript's notes |
| --- | --- | ---: | --- | --- | --- | ---: | --- |
| KDD CUP 99 | No | 1999 | Simulated TCP/IP (DARPA) | Low | No | 5 | Obsolete; redundant records |
| NSL-KDD | No | 2009 | Simulated TCP/IP | Low | No | 7 | Refined KDD; still dated |
| Kyoto 2006+ | No | 2011 | Honeypot, real | High | No | 2 | Real but 2006–2009; alert-based labels |
| UNSW-NB15 | n/c | 2015 | Hybrid (IXIA-generated) | Med | Limited | 14 | Modern attack categories; label issues reported |
| ISCXVPN2016 | No (1.1%) | 2016 | VPN / non-VPN | Med | No | 9 | Predominantly plaintext; not attack-centric |
| ISCXTor2016 | Partial (10.7%) | 2017 | Tor / non-Tor | Med | No | 4 | No attack labels |
| USTC-TFC2016 | No (5.3%) | 2017 | Benign apps + malware (CTU) | Med | Limited | 6 | Malware families; low encrypted share |
| CICIDS2017 | n/c | 2017 | Lab, B-profile background | Med | Limited | 9 | Includes HTTPS; flow/labelling issues |
| CSE-CIC-IDS2018 | n/c | 2018 | Enterprise-like, AWS | Med | Limited | 1 | Inherits CICFlowMeter limitations |
| Bot-IoT | No | 2019 | Simulated IoT + botnet | Low | No | 1 | IoT scanning/DDoS; plaintext |
| CIRA-CIC-DoHBrw-2020 | Yes (by design) | 2020 | DoH via browsers; tunnelling tools | Med | Yes | 3 | Fully HTTPS; browser-only benign traffic; saturated (Section 7.2) |
| HIKARI-2021 | Yes (100%) | 2021 | Real background + synthetic encrypted attacks | Med | Yes | 0 | Modern encrypted setting; 7% malicious |
| CICIoT2022 | n/c | 2022 | Real IoT devices, lab | Med | Limited | 4 | Device profiling; attack states |
| X-IIoTID | n/c | 2022 | IIoT testbed | Med | Limited | 1 | Multi-layer IIoT attacks |
| CSTNET-TLS1.3 | Yes (100%) | 2022 | TLS 1.3 web traffic | Med | No | 1 | No attacks; application identification |

Additional single-study datasets named in the manuscript's Table 2 note include **CIC-DDoS-2019**, **CIC-IoV-2024**, **CESNET-QUIC22**, **DAQUIC**, and **NUDT MobileTraffic**; the note also mentions other single-study datasets, including private captures (11 studies). Dataset naming is intentionally preserved from the revised LaTeX rather than inferred from common alternative spellings.

**Important distinctions:** CIRA-CIC-DoHBrw-2020 is treated as fully HTTPS by construction for the DoH task; **HIKARI-2021 has zero usages among the 39 primary studies tabulated here**, although the manuscript discusses it as a relevant dataset. ISCXVPN2016 is classified **No (1.1%)**, ISCXTor2016 **Partial (10.7%)**, and USTC-TFC2016 **No (5.3%)**, in accordance with the finalized Table 2, not with earlier drafts.

## 5. Illustrative validity-oriented case study — Section 7.2

### Task and experimental scope

The empirical study re-implements **Task 2 (benign versus malicious DNS-over-HTTPS traffic)** from the methodological description of MTL-DoHTA by Jung *et al.* and compares two **composite instantiations** on **CIRA-CIC-DoHBrw-2020**. It operates on the same 29 DoHlyzer-derived numerical traffic statistics and selects 25 features using Random-Forest importance scores. The two instantiations do **not** contrast identifier-rich versus identifier-free representations: strong identifiers are excluded in **both**.

A **full reproduction of the original multi-task system is not claimed**. The published reference's Task-2 F1 is **0.9988**; its 0.9905 figure refers to an average over three tasks and must not be substituted for Task 2.

### Dataset and partitions (manuscript Table 14)

Input consists of two locally prepared Layer-2 Task-2 CSV files (not redistributed): **269,643** flows, **19,807 benign** and **249,836 malicious**. The benign count matches the published dataset table; the malicious count exceeds the sum of the three tunneling tools in the reference by **86 flows**. The paper documents the discrepancy and does **not** invent an explanation for its origin.

| Component | Baseline | Validity-oriented |
| --- | --- | --- |
| Target | Task 2: benign vs. malicious DoH | Task 2: benign vs. malicious DoH |
| Split | Stratified 80/20 train/test | Stratified 70/15/15 train/validation/test |
| Training | 215,714 (15,846 benign; 199,868 malicious) | 188,750 (13,865 benign; 174,885 malicious) |
| Validation | Not used | 40,446 (2,971 benign; 37,475 malicious) |
| Test | 53,929 (3,961 benign; 49,968 malicious) | 40,447 (2,971 benign; 37,476 malicious) |
| Random-Forest selection | Fit before split | Fit on training only |
| Min–Max scaling | Fit before split | Fit on training only; apply to validation/test |
| Reporting-epoch selection | Best test-set F1 | Best validation-set F1 |
| Test use | Epoch selection and final evaluation | Final evaluation only; diagnostic F1 logged after each selection decision, never used to select |
| Resampling | None | None |
| Decision rule | `argmax` over two logits; no threshold tuning | Same |
| Monte Carlo evaluation | 30 seeds (42–71) | 30 seeds (42–71) |
| Logging | Selection-set loss/F1/AUC per epoch; final test confusion matrix/AUC; per-sample outputs and checkpoint | Same, plus diagnostic held-out test F1 per epoch |

Both protocols use **50 epochs**, **batch size 32**, **learning rate 0.001**, **dropout 0.3**, and **200 Random-Forest estimators** in the released configuration. The malicious class is positive. No class rebalancing and no post-hoc decision threshold optimization are performed. Non-finite feature values are replaced by zero and values are clipped to **±10⁹**, without dropping rows.

### Corrected case-study results (manuscript Tables 15–17)

Values are **mean ± sample standard deviation across 30 seeds**; performance here is a property of this benchmark and experimental design.

| Evaluation setting | Runs | F1 | ROC AUC | Recall | Precision | FPR | Selected epoch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Jung et al., Task 2 (reported) | — | 0.9988 | — | — | — | — | — |
| Baseline | 30 | 0.9990 ± 0.0002 | 0.9996 ± 0.0002 | 0.9991 ± 0.0003 | 0.9990 ± 0.0003 | 0.0130 ± 0.0037 | 44.1 ± 4.4 |
| Validity-oriented | 30 | 0.9990 ± 0.0003 | 0.9997 ± 0.0002 | 0.9991 ± 0.0004 | 0.9989 ± 0.0004 | 0.0133 ± 0.0044 | 45.6 ± 4.2 |

**Primary paired analysis, as highlighted in the manuscript:** baseline minus validity-oriented **ΔF1 = +0.00001 ± 0.00033**, **95% confidence interval [−0.00011, +0.00014]**, **Wilcoxon signed-rank p = 0.87**, and **TOST p = 3.7 × 10⁻⁹ for the declared ±0.0005 F1 margin**. The F1 equivalence conclusion is **conditional** on that margin and this Monte Carlo design; the TOST equivalence test was **not** applied to AUC, recall, precision, or FPR. A wider **±0.001** sensitivity margin also gives TOST p = **2.1 × 10⁻¹⁶** as reported in the response letter; it is not the main margin featured in the revised paper.

Label-independent reference scores on the same test partitions: **F1 = 0.9619** when all flows are predicted malicious, and **F1 = 0.6495** under independent Bernoulli(0.5) malicious predictions.

Mean confusion-matrix counts (malicious = positive):

| Protocol | Test flows | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 53,929 | 3,909.4 ± 14.6 | 51.6 ± 14.6 | 45.3 ± 14.4 | 49,922.7 ± 14.4 |
| Validity-oriented | 40,447 | 2,931.4 ± 13.2 | 39.6 ± 13.2 | 33.9 ± 13.6 | 37,442.1 ± 13.6 |

The held-out test F1 of the validity-oriented protocol was logged **for diagnostic purposes only**, never for model selection. On those same runs, the mean test F1 at the validation-selected epoch was **0.99902 ± 0.00027**, while the maximum over the 50 epochs was **0.99907 ± 0.00027**. Their mean difference was **0.00005** (maximum within a seed **0.00023**). The test/validation F1 trajectories correlate at **r = 0.994** within runs; the epoch selections coincide in **14 of 30** seeds.

The mean Jaccard overlap of selected feature sets was **0.957** (minimum **0.852**), with identical sets in **14/30** seeds. Min–Max ranges differed for **236/733** comparable feature–seed pairs, reaching **74%** relative range difference at the extreme. Consequently, pre-split scaling does transfer extrema from held-out data, but its isolated effect cannot be estimated from this composite contrast.

**Interpretation:** the observed protocols were statistically equivalent in F1 within the specified margin on this benchmark. This is a **null result**, not evidence that all leakage risks are harmless or that the model generalizes to other captures. Both protocols may share shortcut features, duplicate flows, or dataset-specific biases. The single-component empirical estimate concerns test-based epoch selection; other protocol components were not individually ablated.

### Withdrawn historical results — do not cite as current findings

An earlier validity-oriented result file (F1 **0.6496 ± 0.0021**) was mathematically incompatible with the near-perfect AUC reported alongside it and **could not be reproduced by the released implementation**. The precise provenance of the historical file remains unknown. **Every finding depending on that file was withdrawn** and replaced by the instrumented 60-run campaign. The old files remain **only as an audit trail** under [`results/archived_superseded/`](results/archived_superseded/); see [`ERRATUM.md`](results/archived_superseded/ERRATUM.md). The old and corrected figures must not be mixed.

## 6. Repository contents and supplementary-material map

The paths below document the research-artifact layout represented by the cited repository snapshot. The **paper LaTeX source and the reviewer-response document are supplied separately for journal submission**; do not mistake this research-code repository for a complete journal submission package.

```text
.
├── README.md
├── CITATION.cff
├── LICENSE
├── requirements.txt
├── .gitignore
├── data/
│   └── README.md                         # Dataset acquisition, input schema, counts, hashes
├── src/
│   ├── common.py                         # Shared dataset/model/training procedures
│   ├── baseline_protocol.py              # Released composite baseline protocol
│   ├── validity_oriented_protocol.py     # Released validity-oriented protocol
│   ├── run_protocol_instrumented.py      # Instrumented 60-run campaign
│   ├── aggregate_results.py             # Tables, paired tests, summary curves
│   ├── make_synthetic_smoke_data.py      # Non-evidentiary synthetic pipeline smoke test
│   └── summarize_results.py             # Historical first-revision summaries only
├── analysis/
│   ├── full_analysis.py                  # Full precision; Tables 14–17; diagnostic checks
│   ├── feature_stability.py              # Selected features and scaler audit trail
│   └── make_figure.py                   # Figure 5: per-epoch loss/F1 curves
├── notebooks/
│   ├── 01_baseline_protocol.ipynb
│   ├── 02_validity_oriented_protocol.ipynb
│   └── 03_instrumented_rerun.ipynb
├── results/
│   ├── README.md
│   ├── instrumented/
│   │   ├── baseline/
│   │   │   ├── runs.csv
│   │   │   ├── epochs.csv
│   │   │   ├── run_config.json
│   │   │   ├── per_sample/              # seed_42.npz ... seed_71.npz
│   │   │   └── checkpoints/             # seed_42.pt ... seed_71.pt
│   │   ├── validity/
│   │   │   ├── runs.csv
│   │   │   ├── epochs.csv
│   │   │   ├── run_config.json
│   │   │   ├── per_sample/
│   │   │   └── checkpoints/
│   │   └── summary/                       # Generated result tables, curves, checks
│   └── archived_superseded/
│       └── ERRATUM.md                     # Plus withdrawn first-revision result files
├── supplementary/
│   ├── Supplementary_Material_S1_Corpus_Coding.xlsx
│   ├── Supplementary_Material_S2_PRISMA_2020_Checklist.xlsx
│   ├── Supplementary_Material_S3_Case_Study_Records.zip
│   ├── S1_change_log.csv
│   ├── S1_change_log_v2.0.1.csv
│   └── s1_round2_tools/                   # S1 recoding and verification scripts
├── docs/
│   └── INSTRUMENTED_RERUN.md             # Field definitions and audit checks
├── figures/                               # Outputs generated by analysis scripts
└── tools/                                 # Additional repository tooling
```

**Status of S1–S3 and corresponding claims in the manuscript and response letter:**

| Manuscript label | Exact repository file | What it documents | Primary manuscript location |
| --- | --- | --- | --- |
| **S1 — Corpus Coding** | [`supplementary/Supplementary_Material_S1_Corpus_Coding.xlsx`](supplementary/Supplementary_Material_S1_Corpus_Coding.xlsx) | Evidence-linked study-level coding for the 39 primary studies; V1–V9, D1–D4, derived classes, `D4_dataset_classes` and `D4_profile` | Sections 5 and 6.3; Tables 3, 8–11 |
| **S2 — PRISMA Checklist** | [`supplementary/Supplementary_Material_S2_PRISMA_2020_Checklist.xlsx`](supplementary/Supplementary_Material_S2_PRISMA_2020_Checklist.xlsx) | Completed PRISMA 2020 reporting checklist (aligned with the manuscript under review on 14 Dec 2026; see the *Note on S2* above) | Section 3.1; related to Figure 1 and Section 3.5 |
| **S3 — Case Study Records** | [`supplementary/Supplementary_Material_S3_Case_Study_Records.zip`](supplementary/Supplementary_Material_S3_Case_Study_Records.zip) | Per-seed `runs.csv`, per-epoch `epochs.csv`, and configuration records for both protocols | Section 7.2; Tables 14–17, Figure 5; reviewer-response Appendices A and B |

**Additional audit artifacts described in the rebuttal:**

- [`S1_change_log.csv`](supplementary/S1_change_log.csv), [`S1_change_log_v2.0.1.csv`](supplementary/S1_change_log_v2.0.1.csv), and [`s1_round2_tools/`](supplementary/s1_round2_tools/) document and implement the S1 corrections, including the revised D4 decision rule and refreshed reference numbers.
- [`S2_change_log.csv`](supplementary/S2_change_log.csv), added after the second-round submission and therefore not described in the rebuttal, lists cell by cell the corrections made to S2 on 14 Dec 2026 (locations; items 2, 14, 16b, 17, 20a, 25 and 27; status list and colours).
- [`results/instrumented/baseline/`](results/instrumented/baseline/) and [`results/instrumented/validity/`](results/instrumented/validity/) contain full run/epoch records, diagnostic outputs, selected features/scaler parameters, per-sample files (`.npz`) and checkpoints (`.pt`). **The ZIP S3 is not presented as a substitute for the separate per-sample/checkpoint archives.**
- [`results/instrumented/summary/`](results/instrumented/summary/) provides aggregated tables and curves produced by the analysis scripts.
- [`results/archived_superseded/ERRATUM.md`](results/archived_superseded/ERRATUM.md) records the withdrawal and provenance limitations of the historical validity-oriented figures.
- [`data/README.md`](data/README.md) records source input hashes and preprocessing assumptions; [`docs/INSTRUMENTED_RERUN.md`](docs/INSTRUMENTED_RERUN.md) specifies the output schema and checks.

S1–S3 are **research supplementary materials** available in the repository. Whether they are also uploaded and designated as publisher-hosted *Supplementary Information* is a **separate journal-submission action**, not established by their presence on GitHub.

## 7. Obtaining and verifying the data

The dataset is **not redistributed** with this software. Obtain CIRA-CIC-DoHBrw-2020 from the original provider (Canadian Institute for Cybersecurity) and prepare the two Layer-2 CSV files with the expected names:

```text
data/
├── l2-benign.csv
└── l2-malicious.csv
```

The instrumented campaign used these exact file sizes and hashes, documented in [`data/README.md`](data/README.md):

| Input file | Data rows (excluding header) | SHA-256 |
| --- | ---: | --- |
| `l2-benign.csv` | 19,807 | `f5a96b741f1a2eeed65fe8f909c062205067a11ec0d2a2a0943e7748aa5191ff` |
| `l2-malicious.csv` | 249,836 | `fcee1ecf8c73ae144565f934c1aedfff40b9d99ad7ddde9c7a764c7e9bd772fa` |

These hashes serve to detect a mismatch with the files used in the reported runs; obtaining a CSV with the same number of rows alone is insufficient to establish byte-for-byte input identity.

Both protocols exclude `SourceIP`, `DestinationIP`, `SourcePort`, `DestinationPort`, `TimeStamp`, and `Label` from the feature matrix when present. After excluding metadata and the locally constructed binary target, the scripts expect **29 numeric candidate features**. Raw input fields are not suitable for the scripts until they satisfy this schema; see [`data/README.md`](data/README.md). The same deterministic sanitization (non-finite to zero; clipping to ±10⁹) applies to both protocols, without removing records.

Dataset source cited in the manuscript: MontazeriShatoori, M., Davidson, L., Kaur, G., and Lashkari, A. H. (2020), *Detection of DoH tunnels using time-series classification of encrypted traffic*, IEEE DASC/PiCom/CBDCom/CyberSciTech, pp. 63–70. The provider's dataset terms govern the inputs, not this repository's MIT license.

## 8. Software environment and execution

### Recorded environment

The logged campaigns identify **Ubuntu 24.04.4 LTS**, **Python 3.10.16**, **PyTorch 2.7.1 (CUDA 12.6)**, **scikit-learn 1.6.1**, **NumPy 2.1.3**, **pandas 2.3.1**, and an **NVIDIA A2 GPU**. Versions are also stored in the instrumented `run_config.json` files. Computation time and exact GPU behavior depend on the machine and environment.

### Environment setup

Run the following commands in a terminal from the repository root. These are **invocations of the repository's Python programs**, not new analysis code:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the PyTorch CUDA 12.6 build identified in the recorded environment:

```bash
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126
```

### Instrumented evaluation used for reported results

```bash
python src/run_protocol_instrumented.py --protocol baseline --data-dir data --seeds 42-71 --out-dir results/instrumented/baseline
python src/run_protocol_instrumented.py --protocol validity --data-dir data --seeds 42-71 --out-dir results/instrumented/validity --log-test-per-epoch
python src/aggregate_results.py --root results/instrumented
```

The runner is restartable and records a run only when its expected outputs have been generated. `--log-test-per-epoch` is used on the validity-oriented protocol **only to quantify the realized effect of selecting an epoch on the test partition**; it does not feed the validation-based model-selection rule.

### Recompute metrics and figures from committed artifacts, without retraining

```bash
python analysis/full_analysis.py results/instrumented results/archived_superseded
python analysis/feature_stability.py results/instrumented
python analysis/make_figure.py results/instrumented figures
```

The first command checks per-run metrics against per-sample predictions, summarizes Tables 14–17, runs paired tests and compares the earlier superseded results. The second audits feature selection and fitted Min–Max ranges per comparable feature and seed. The third produces the manuscript's **Figure 5** (`fig_epoch_curves.pdf` / `.png`). Exact column definitions and consistency checks are described in [`docs/INSTRUMENTED_RERUN.md`](docs/INSTRUMENTED_RERUN.md).

### Protocol scripts (summary CSV output)

```bash
python src/baseline_protocol.py --data-dir data --output results/baseline_protocol_mccv_new.csv --runs 30 --base-seed 42
python src/validity_oriented_protocol.py --data-dir data --output results/validity_oriented_protocol_mccv_new.csv --runs 30 --base-seed 42
```

These released scripts implement the component protocols imported unchanged by the instrumented runner; the published figures are derived from the **instrumented re-execution**, not from the historical CSVs in `results/archived_superseded/`.

### Synthetic smoke test (not evidence for the paper)

```bash
python src/make_synthetic_smoke_data.py --out-dir data_smoke
python src/run_protocol_instrumented.py --protocol validity --data-dir data_smoke --seeds 42-43 --epochs 2 --rf-estimators 20 --out-dir results/smoke/validity
python src/aggregate_results.py --root results/smoke
```

Synthetic smoke-test results are for checking the pipeline only and **must not** be mixed with the real-data figures reported in Section 7.2.

### Interactive notebooks

The notebooks `notebooks/01_baseline_protocol.ipynb`, `notebooks/02_validity_oriented_protocol.ipynb`, and `notebooks/03_instrumented_rerun.ipynb` are interactive companions. The **canonical executable implementations** are the corresponding scripts under `src/`.

## 9. Reproducibility and interpretation checklist

- [ ] Obtain the correct data files and verify their SHA-256 hashes.
- [ ] Preserve the source protocol and numerical sanitization; keep all 29 statistical candidate features before the selected 25-feature reduction.
- [ ] Run 30 matched seeds, 42–71, with the declared 50-epoch training budget.
- [ ] Keep the baseline's intentionally at-risk protocol separate from the validity-oriented protocol.
- [ ] Keep the validity-oriented test partition out of selection/tuning; diagnostic per-epoch logging is not permission to select on the test set.
- [ ] Check per-seed `TN`, `FP`, `FN`, `TP`, F1, AUC, selected epoch, and per-sample records.
- [ ] Verify predicted class against the positive-class probability decision boundary and verify AUC bounds implied by the observed ROC operating point.
- [ ] Report the paired F1 difference, uncertainty, and the **±0.0005** equivalence margin explicitly.
- [ ] Do not interpret near-ceiling F1 as demonstrated real-world generalization or an observed absence of every possible leakage pathway.
- [ ] Do not reuse the withdrawn first-revision validity-oriented file as a current result.

## 10. Citation and bibliographic metadata

The article title below is **identical to `\title{...}` in the revised `template.tex`**, and the author sequence is **identical to `\author{...}`** in the same source. The article remains a **revised manuscript under review**: no DOI, volume, issue, or final page numbers are asserted.

```bibtex
@article{souza_encrypted_traffic_slr_2026,
  author  = {Edson Barbosa de Souza and Paulo C{\'e}sar Pellanda and Ronaldo Moreira Salles},
  title   = {Intrusion Detection in Encrypted Network Traffic: A Systematic Review and Validity-Oriented Analysis of Learning-Based Approaches},
  journal = {International Journal of Information Security},
  year    = {2026},
  note    = {Revised Round-2 manuscript under review; update bibliographic metadata after publication}
}
```

**Citation metadata warning:** the `CITATION.cff` file in the published `a0379ec5b266` snapshot currently lists the coauthors in a different order and gives an affiliation for Ronaldo Moreira Salles that differs from the manuscript. This README uses the **manuscript-authoritative order and affiliations**. Correct `CITATION.cff` separately in a new commit after approval from all authors; a README update alone does not repair the GitHub citation interface.

## 11. License, provenance and scientific limitations

The software is released under the repository's **MIT License**. The underlying dataset is not part of that software license and is not redistributed.

The SLR has limits, including first-author screening rather than independent duplicate screening, incomplete preservation of all query/alert dates, and an unregistered protocol; these are acknowledged in the final manuscript. The empirical case study is limited to one dataset, one feature representation/model, and two composite protocol instantiations. Its evidence is **conditional on the examined benchmark and the recorded procedures** and cannot isolate the causal effect of scaling, feature selection, or shared dataset confounds.

To audit the withdrawn results, consult the retained [`ERRATUM.md`](results/archived_superseded/ERRATUM.md). To recompute the current results, use the instrumented run records, per-sample files, checkpoints, versioned code, and the input-data hashes. Do not cite the archived first-revision validity-oriented F1 as if it were an accepted current measurement.
