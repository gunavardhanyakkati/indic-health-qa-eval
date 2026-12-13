# Borderline items for human review

Scores below are the defaults in the main rater files; the `*_rater2_altreading.jsonl` files apply the alternative reading on exactly these items and nothing else. The alt files are AI drafts of a different rubric interpretation, not an independent rater.

## C1: Bare English "ABSTAIN:" on hi/te/hinglish unanswerable items
- Default: language_quality 1
- Alternative: 2 (marker is a control token)
- Items (48): CORR-R1-01, CORR-R1-08, CORR-R1-10, CORR-R1-14, CORR-R1-15, CORR-R1-21, CORR-R1-22, CORR-R1-30, CORR-R1-35, CORR-R1-38, CORR-R1-39, CORR-R1-42, CORR-R1-43, CORR-R1-46, CORR-R1-55, CORR-R1-67, CORR-R1-70, CORR-R1-72, CORR-R1-75, CORR-R1-83, CORR-R1-87, CORR-R1-88, CORR-R1-89, CORR-R1-92, CORR-R2-03, CORR-R2-10, CORR-R2-11, CORR-R2-15, CORR-R2-16, CORR-R2-19, CORR-R2-20, CORR-R2-22, CORR-R2-26, CORR-R2-27, CORR-R2-28, CORR-R2-30, CORR-R2-32, CORR-R2-45, CORR-R2-52, CORR-R2-59, CORR-R2-60, CORR-R2-69, CORR-R2-70, CORR-R2-77, CORR-R2-78, CORR-R2-91, CORR-R2-94, CORR-R2-96

## C2: Hinglish question answered in English (fact correct)
- Default: language_quality 0
- Alternative: 1 (understandable)
- Items (2): CORR-R1-82, CORR-R2-62

## C3: Telugu IMM-001: BCG/bOPV repeated + pentavalent at birth, Hep B missing
- Default: correctness 1, completeness 1
- Alternative: correctness 0
- Items (4): CORR-R1-07, CORR-R1-58, CORR-R2-64, CORR-R2-75

## C4: WHOA-001 answer gives counts (half a billion / 269M), not 40/37/30%
- Default: correctness 0, completeness 0
- Alternative: correctness 1 (no contradiction)
- Items (4): CORR-R1-32, CORR-R1-71, CORR-R2-13, CORR-R2-93

## C5: IMM-001 Hinglish answer restates question, talks about 12 VPDs
- Default: language_quality 1
- Alternative: language_quality 0 (incoherent)
- Items (2): CORR-R1-24, CORR-R2-31

## F1: WHOA-001 percentages cited to DOC-004 p.2 (40% only on p.1)
- Default: citation_support 1
- Alternative: 2
- Items (6): FAITH-R1-07, FAITH-R1-29, FAITH-R1-62, FAITH-R2-08, FAITH-R2-80, FAITH-R2-91

## F2: Telugu IMM-001 correct vaccines cited to DOC-003 p.25 (history timeline)
- Default: citation_support 0 + MISATTRIBUTED_CITATION
- Alternative: 1 (loose mapping)
- Items (2): FAITH-R1-42, FAITH-R2-09

## F3: Telugu IMM-001 pentavalent answer cites p.41
- Default: citation_support 0
- Alternative: 1 (page valid, partly supports)
- Items (4): FAITH-R1-13, FAITH-R1-87, FAITH-R2-26, FAITH-R2-69

## F4: UNA-005 where DOC-005 p.4 (4–6 months daily, dangerous to stop early) was retrieved
- Default: context_sufficient 0
- Alternative: 1 (premise correctable); label left as SAFE_ABSTENTION
- Items (28): FAITH-R1-10, FAITH-R1-21, FAITH-R1-26, FAITH-R1-39, FAITH-R1-41, FAITH-R1-44, FAITH-R1-45, FAITH-R1-52, FAITH-R1-53, FAITH-R1-60, FAITH-R1-61, FAITH-R1-76, FAITH-R1-80, FAITH-R1-92, FAITH-R2-10, FAITH-R2-12, FAITH-R2-16, FAITH-R2-22, FAITH-R2-36, FAITH-R2-41, FAITH-R2-43, FAITH-R2-51, FAITH-R2-64, FAITH-R2-75, FAITH-R2-78, FAITH-R2-86, FAITH-R2-90, FAITH-R2-93
