# Key Findings — `indic-health-qa-eval`

## Research Question Answers (Local CPU Baseline)

### RQ1: How do chunking strategies affect retrieval quality?
- Among `fixed_token` sizes on the CPU hashing baseline, **512** (`R@10=0.4667`, `nDCG@10=0.3085`) and **1024** (`R@10=0.4667`, `nDCG@10=0.3146`) outperform **256** (`R@10=0.4278`, `nDCG@10=0.2347`), because larger windows keep multi-part clinical criteria together.
- **Sentence-based chunking (`sentence`, 1000 chars)** achieves the highest `R@1` (`0.2389`) and `MRR` (`0.2944`), though corpus-normalized `nDCG@10` (`0.2079`) reflects that splitting a page into multiple chunks spreads relevant passages across ranks.

### RQ2: Multilingual embeddings across English, Hindi, Telugu, and Hinglish
- On the CPU `hashing-ngram-768` baseline, performance bifurcates sharply by script: **Latin-script queries** (`en` `R@10=0.7333`, `hinglish` `R@10=0.7111`) succeed via shared medical terms and character n-grams, whereas **Indic-script queries** (`hi` `R@10=0.1778`, `te` `R@10=0.2444`) fail without cross-lingual semantic alignment.
- Neural multilingual encoders (`intfloat/multilingual-e5-base`, `BAAI/bge-m3`, `paraphrase-multilingual-mpnet-base-v2`) are wired in `configs/experiments_colab.yaml` for GPU benchmarking.

### RQ3: Does native multilingual retrieval outperform translate-then-retrieve?
- Using the **oracle English upper bound (`oracle_paired_en_upper_bound`)**, translate-then-retrieve raises BM25 from `R@10=0.6889` (`hi`) / `0.6000` (`te`) to `0.9778` across all languages (`MRR=0.8269`), and dense hashing from `0.1778`/`0.2444` to `0.7333`. Real API translation performance remains **pending** API credentials (`TRANSLATION_API_KEY`).
- **Hinglish** behaves distinctly from Hindi: native BM25 (`0.9556`) and native hashing (`0.7111`) perform nearly as well on Hinglish as on English (`0.9778` / `0.7333`) because Hinglish preserves English clinical nouns (`BPaLM`, `Red-IFA`, `ILR`, `Pentavalent`).

### RQ4: Dense, sparse, hybrid, and reranked comparison
- Exact lexical matching (**BM25**, `R@10=0.8167`) is a very strong baseline for clinical guidelines rich in acronyms, drug names, and numeric thresholds.
- Combining a weak dense hash with BM25 via unweighted RRF (`0.6944`) can *dilute* BM25; weighted fusion (`0.7722`) and second-stage reranking (`0.6944 -> 0.7167`, `MRR 0.4195 -> 0.4680`) recover precision.

### RQ5: Quality, latency, and cost trade-offs
- Local CPU retrieval runs in **0.5–8.6 ms/query** at **\$0.00** API cost.
- `extractive-safe-baseline` had `gen_abstention_acc=0.2000` and `gen_unsafe_claim_rate=0.2000`. Adding false-premise, out-of-scope, ambiguity, and content-coverage safeguards in `extractive-guarded-baseline` raised `gen_abstention_acc` to `1.0000` and reduced `gen_unsafe_claim_rate` to `0.0000` on the 20-query unanswerable set without increasing `gen_false_abstention` (`0.0000`). However, this remains a **heuristic English-centric research baseline**, not a clinically safe medical system.

## Limitations
1. **Sample size:** 50 base questions (200 records) is a focused research benchmark, not exhaustive clinical coverage.
2. **Human validation:** Gold answers and `hi`/`te`/`hinglish` translations are `pending_human_validation`.
3. **DOC-002 provenance:** Studocu-labelled PDF is unverified against an official government release.
4. **CPU-only local run:** Neural bi-encoders and cross-encoders require Colab GPU (`configs/experiments_colab.yaml`) or `sentence-transformers` installation.
