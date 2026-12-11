# Key Findings — `indic-health-qa-eval`

All numerical results below are sourced directly from `experiments/results_v2/benchmark_summary.csv` (v2 audited benchmark, `seed=42`).

## Execution Scope & Provenance Distinction
- **Native CPU baselines (executed):** `hashing-ngram-768` dense retrieval, `BM25Okapi`, hybrid RRF/weighted fusion, and `lexical-overlap-reranker`.
- **Oracle paired-English upper-bound experiments (executed):** `oracle_paired_en_upper_bound` looks up the paired English question by `base_id`. This measures a theoretical ceiling, **not** machine translation quality.
- **Real API translation (not yet executed):** `OpenAICompatibleTranslator` + `CachedTranslator` are implemented and unit-tested with mocked transport, but not executed because `TRANSLATION_API_KEY` / `LLM_API_KEY` are unset.
- **Neural GPU experiments (not yet executed):** `intfloat/multilingual-e5-base`, `BAAI/bge-m3`, `paraphrase-multilingual-mpnet-base-v2`, and `BAAI/bge-reranker-v2-m3` (`configs/experiments_colab.yaml`) are pending Colab GPU execution.
- **Human validation (still pending):** All 200 records in `data/eval/questions.jsonl` remain `pending_human_validation` (`hi`/`te`/`hinglish` are machine-generated drafts).

---

## Research Question Answers (v2 Local CPU Results)

### RQ1: How do chunking strategies affect retrieval quality? (Native CPU Baseline)
- Among `fixed_token` sizes on `hashing-ngram-768`, **512** (`R@10=0.4667`, `MRR=0.2717`, `nDCG@10=0.3085`) and **1024** (`R@10=0.4667`, `MRR=0.2753`, `nDCG@10=0.3146`) outperform **256** (`R@10=0.4278`, `MRR=0.2664`, `nDCG@10=0.2347`), because larger windows keep multi-part clinical criteria together.
- **Sentence-based chunking (`sentence`, 1000 chars)** achieves the highest `R@1` (`0.2389`) and `MRR` (`0.2944`) among chunkers, while corpus-normalized `nDCG@10` (`0.2079`) reflects that splitting a page into multiple chunks spreads relevant passages across ranks.

### RQ2: Multilingual embeddings across English, Hindi, Telugu, and Hinglish
- On the non-neural `hashing-ngram-768` CPU baseline, performance bifurcates sharply by script: **Latin-script queries** (`en` `R@10=0.7333`, `hinglish` `R@10=0.7111` at `ft512`) succeed via shared medical terms and character n-grams, whereas **Indic-script queries** (`hi` `R@10=0.1778`, `te` `R@10=0.2444`) fail without cross-lingual semantic alignment.
- Neural multilingual embedding comparisons (`multilingual-e5-base`, `bge-m3`, `paraphrase-multilingual-mpnet-base-v2`) are **not yet executed** (pending Colab GPU).

### RQ3: Does native multilingual retrieval outperform translate-then-retrieve?
- Comparing native CPU baselines against the **oracle paired-English upper bound (`oracle_paired_en_upper_bound`)**:
  - BM25 increases from native `R@10=0.6889` (`hi`) / `0.6000` (`te`) (`MRR=0.5992` overall) to the oracle ceiling of `R@10=0.9778` across all languages (`MRR=0.8269`, `nDCG@10=0.8403`).
  - Dense hashing increases from native `R@10=0.1778` (`hi`) / `0.2444` (`te`) to the oracle ceiling of `R@10=0.7333` (`MRR=0.5128`, `nDCG@10=0.5448`).
- **Real API translation (`OpenAICompatibleTranslator`) has not yet been executed**; actual translate-then-retrieve performance will sit below the oracle upper bound depending on medical-term translation accuracy.
- **Hinglish** behaves distinctly from Hindi: native BM25 (`R@10=0.9556`, `MRR=0.7291`) and native hashing (`R@10=0.7111`, `MRR=0.4333`) perform nearly as well on Hinglish as on English (`0.9778` / `0.7333`) because Hinglish preserves English clinical nouns (`BPaLM`, `Red-IFA`, `ILR`, `Pentavalent`).

### RQ4: Dense, sparse, hybrid, and reranked comparison (Native CPU Baselines)
- Exact lexical matching (**native BM25**, `rq4_bm25_ft512_native`: `R@10=0.8056`, `MRR=0.5992`, `nDCG@10=0.6357`) is the strongest native CPU baseline for clinical guidelines rich in acronyms, drug names, and numeric thresholds.
- Combining the weaker `hashing-ngram-768` dense baseline with BM25 via unweighted RRF (`rq4_hybrid_rrf_ft512`: `R@10=0.6944`, `MRR=0.4189`, `nDCG@10=0.4787`) *dilutes* BM25; weighted fusion (`rq4_hybrid_weighted_ft512`: `R@10=0.7722`, `MRR=0.4834`, `nDCG@10=0.5476`) recovers much of that gap.
- Adding second-stage `lexical-overlap-reranker` on top of `hybrid_rrf` (`rq4_hybrid_rrf_rerank_ft512`) improves `R@1` (`0.2889 -> 0.3444`), `R@10` (`0.6944 -> 0.7167`), `MRR` (`0.4189 -> 0.4666`), and `nDCG@10` (`0.4787 -> 0.5168`).
- Neural cross-encoder reranking (`BAAI/bge-reranker-v2-m3`) is **not yet executed** (pending Colab GPU).

### RQ5: Quality, latency, and cost trade-offs
- Native CPU retrieval runs in **0.518–8.207 ms/query** at **\$0.00** API cost.
- Under oracle paired-English query lookup, `extractive-safe-baseline` had `gen_abstention_acc=0.2000` and `gen_unsafe_claim_rate=0.2000` on the 20 unanswerable queries. Adding false-premise, out-of-scope, ambiguity, and content-coverage safeguards in `extractive-guarded-baseline` raised `gen_abstention_acc` to `1.0000` and reduced `gen_unsafe_claim_rate` to `0.0000` without increasing `gen_false_abstention` (`0.0000`). However, this remains a **heuristic English-centric research baseline**, not a clinically safe medical system.

## Limitations
1. **Sample size:** 50 base questions (200 records) is a small research benchmark, not exhaustive clinical coverage.
2. **Human validation:** Gold answers and `hi`/`te`/`hinglish` translations remain `pending_human_validation`.
3. **DOC-002 provenance:** Studocu-labelled PDF is unverified against an official government release.
4. **Pending GPU & API runs:** Neural multilingual bi-encoders, cross-encoder rerankers, and real API-backed MT/LLM generation have not been executed yet.
