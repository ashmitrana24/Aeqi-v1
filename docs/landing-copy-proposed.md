# Proposed Landing Page Copy & Metric Captions

> Superseded by [landing-claims.md](landing-claims.md) (2026-12-27). Kept for history: the 87.0% figure and the scanned-file text below are no longer used.

This document delivers the honest captions and contextual descriptions proposed for the Aeqi landing page, focusing on the evaluation metrics (specifically the **87.0% Unseen CUAD** benchmark) and ensuring complete transparency, rigor, and alignment with `docs/style-guide.md`.

---

## 1. Context & Technical Grounding: The 87.0% CUAD Metric

### Source & Benchmark Evidence
- **Benchmark source**: `README.md` (Module 4 Evaluation Table) and `DECISIONS.md` (Line 266).
- **Dataset evaluated**: 100 sample contracts sampled from the Contract Understanding Atticus Dataset (CUAD), representing unseen, real-world commercial contracts.
- **Observed Distribution**:
  - **Low Risk**: 87.0% (87/100 contracts)
  - **Medium Risk**: 13.0% (13/100 contracts) — flagged solely for minor non-standard definitions or unconventional formatting clauses
  - **High Risk**: 0.0% (0/100 contracts)

### What the Metric Proves
The **87.0%** figure is **NOT** an accuracy or recall score on detecting tampering (our synthetic tampering recall ranges from 85.1% to 100.0% as shown in the other benchmark rows). Rather, it proves **low false alarm rates on real-world legal agreements**. In legal contract review, an automated system that flags clean standard agreements as suspicious or high-risk creates noise and causes alert fatigue for legal teams. The 87% Low Risk / 0% High Risk result validates that Aeqi does not sound false alarms on standard, un-tampered commercial agreements.

---

## 2. Proposed Copy & Captions for the Landing Page

### Benchmarks Section Header & Subtitle
- **Current Header**: `EVALUATION & BENCHMARKS`
- **Current Subtitle**: `Transparent test results on synthetic anomalies and real commercial contracts.`
- **Proposed Refined Subtitle**:
  > *Empirically evaluated across synthetic tamper datasets and 100 unseen real-world commercial contracts from CUAD to verify high detection sensitivity with minimal false alarms.*

---

### Benchmark Cards / Rows Proposed Copy

#### Metric 1: Figure / Word Mismatch
- **Number**: `100.0%`
- **Label**: `Figure vs. Word Discrepancy Recall`
- **Proposed Caption / Subtitle**:
  > *33 of 33 synthetic contract modifications where numerical figures contradict written amounts were successfully detected and highlighted.*

#### Metric 2: Chronological Date Conflicts
- **Number**: `100.0%`
- **Label**: `Date Shift & Inversion Recall`
- **Proposed Caption / Subtitle**:
  > *34 of 34 altered contracts featuring chronological impossibilities (e.g., termination preceding execution date) correctly identified.*

#### Metric 3: PDF Forensics Precision
- **Number**: `100.0%`
- **Label**: `PDF Forensics Precision`
- **Proposed Caption / Subtitle**:
  > *Zero false positives (100% precision) across structural PDF checks: detecting hidden text layers, font inconsistencies, and post-signing alterations.*

#### Metric 4: Party Swap Anomaly Recall
- **Number**: `85.1%`
- **Label**: `Party Swap Anomaly Recall`
- **Proposed Caption / Subtitle**:
  > *40 of 47 synthetic party swaps and undefined corporate entity references detected without human intervention.*

#### Metric 5: Unseen CUAD Low-Risk Baseline
- **Number**: `87.0%`
- **Label**: `Unseen CUAD Clean Agreement Baseline`
- **Proposed Caption / Subtitle**:
  > *87.0% of 100 unseen real-world CUAD agreements classified as Low Risk (0% High Risk, 13% Medium for minor non-standard clauses), confirming low false alarms on clean legal agreements.*

---

## 3. Limits & Educational Disclaimer Copy

### Disclaimers & Limits Grid
To ensure ethical clarity and avoid overselling AI capabilities:

1. **Flags for Human Review**:
   > *Aeqi is an evidence-based contract workbench designed for legal professionals and educational review. It highlights structural, mathematical, and chronological anomalies to accelerate human review. It does not provide legal advice or guarantee contract enforceability.*

2. **Language Scope**:
   > *Models and heuristic parsers are evaluated on standard English-language commercial agreements. Multilingual agreements or non-standard civil law codifications may yield degraded extraction.*

3. **OCR & Scan Fidelity**:
   > *While scanned PDFs are processed via optical character recognition (OCR), heavily degraded, low-DPI, or handwritten annotations may experience reduced accuracy compared to digitally generated PDFs.*

4. **Privacy-Preserving Architecture**:
   > *Local deterministic parsing and integrity checks run locally without external APIs. When conversational explanation is activated, party entities are masked and hidden text layers are never transmitted.*
