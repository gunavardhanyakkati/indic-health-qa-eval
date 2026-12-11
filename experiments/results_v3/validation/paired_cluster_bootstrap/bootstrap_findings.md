# Stage 4.5 — Paired Cluster Bootstrap Findings

**Date:** 2026-12-11  
**Inputs:** `bm25_per_query_results.csv` (`124` rows), `neural_per_query_results.csv` (`372` rows), `stage4-v3.1-20261211` manifest (`31` `base_id` clusters)  
**Settings:** `5,000` paired cluster bootstrap replicates, `seed=42`, 95% percentile CIs (`neural - bm25`)  
**Disclaimer:** This benchmark is for research evaluation only and is **not** clinically validated.

---

## 1. Overall Comparisons Against BM25 (`31` Clusters, `124` Queries)

| Model | R@5 (95% CI) | R@10 (95% CI) | MRR (95% CI) | nDCG@10 (95% CI) |
| :--- | :---: | :---: | :---: | :---: |
| `bm25` | `0.7258` [`0.6129`, `0.8226`] | `0.7903` [`0.6935`, `0.8790`] | `0.5646` [`0.4686`, `0.6569`] | `0.5991` [`0.5088`, `0.6864`] |
| `BAAI/bge-m3` | **`0.8871`** [`0.7903`, `0.9677`] | **`0.9274`** [`0.8306`, `1.0000`] | **`0.7333`** [`0.6201`, `0.8376`] | **`0.7731`** [`0.6689`, `0.8665`] |
| `intfloat/multilingual-e5-base` | `0.5565` [`0.4274`, `0.6855`] | `0.6210` [`0.5000`, `0.7419`] | `0.4011` [`0.2906`, `0.5177`] | `0.4456` [`0.3363`, `0.5593`] |
| `paraphrase-multilingual-mpnet-base-v2` | `0.3468` [`0.2177`, `0.4919`] | `0.4435` [`0.2984`, `0.5887`] | `0.2411` [`0.1320`, `0.3587`] | `0.2746` [`0.1648`, `0.3950`] |

### Overall Paired Differences (`neural - bm25`, 95% Percentile CI)

| Model | Δ R@5 [95% CI] | Δ R@10 [95% CI] | Δ MRR [95% CI] | Δ nDCG@10 [95% CI] |
| :--- | :---: | :---: | :---: | :---: |
| **`BAAI/bge-m3`** | **`+0.1613`** [`+0.0645`, `+0.2581`] | **`+0.1371`** [`+0.0242`, `+0.2500`] | **`+0.1687`** [`+0.0539`, `+0.2833`] | **`+0.1740`** [`+0.0732`, `+0.2742`] |
| `intfloat/multilingual-e5-base` | `-0.1694` [`-0.2903`, `-0.0484`] | `-0.1694` [`-0.2661`, `-0.0645`] | `-0.1635` [`-0.2661`, `-0.0582`] | `-0.1536` [`-0.2515`, `-0.0507`] |
| `paraphrase-multilingual-mpnet-base-v2` | `-0.3790` [`-0.5403`, `-0.2097`] | `-0.3468` [`-0.5081`, `-0.1774`] | `-0.3235` [`-0.4708`, `-0.1707`] | `-0.3245` [`-0.4725`, `-0.1746`] |

- **`BAAI/bge-m3` vs. BM25 (Overall):** All four paired-difference 95% CIs lie **entirely above zero**, providing statistical evidence of overall improvement over BM25 (`+0.1371` R@10, `+0.1687` MRR, `+0.1740` nDCG@10).
- **`intfloat/multilingual-e5-base` & `paraphrase-multilingual-mpnet-base-v2` vs. BM25 (Overall):** All four paired-difference 95% CIs lie **entirely below zero**, indicating worse overall retrieval than BM25.

---

## 2. Exploratory Language-Specific Comparisons (`n = 31` Clusters per Language)

### `BAAI/bge-m3` − `bm25`

| Scope | Δ R@5 [95% CI] | Δ R@10 [95% CI] | Δ MRR [95% CI] | Δ nDCG@10 [95% CI] | Interpretation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `en` | `+0.0000` [`-0.0968`, `+0.0968`] | `-0.0323` [`-0.1298`, `+0.0645`] | `-0.0391` [`-0.1577`, `+0.0720`] | `-0.0122` [`-0.1196`, `+0.0850`] | Inconclusive (all CIs include `0`) |
| `hi` | **`+0.2903`** [`+0.0968`, `+0.4839`] | **`+0.2581`** [`+0.0968`, `+0.4516`] | **`+0.3000`** [`+0.1178`, `+0.4745`] | **`+0.3001`** [`+0.1359`, `+0.4571`] | **Improvement over BM25** |
| `te` | **`+0.4194`** [`+0.2581`, `+0.6129`] | **`+0.3871`** [`+0.2258`, `+0.5806`] | **`+0.3659`** [`+0.2005`, `+0.5358`] | **`+0.3825`** [`+0.2285`, `+0.5429`] | **Improvement over BM25** |
| `hinglish` | `-0.0645` [`-0.2258`, `+0.0968`] | `-0.0645` [`-0.1935`, `+0.0645`] | `+0.0481` [`-0.0911`, `+0.1858`] | `+0.0257` [`-0.0996`, `+0.1429`] | Inconclusive (all CIs include `0`) |

### `intfloat/multilingual-e5-base` − `bm25`

- **`en`:** R@5 (`-0.0645` [`-0.1935`, `+0.0645`]) and R@10 (`-0.0323` [`-0.0968`, `+0.0000`]) include zero (inconclusive); **MRR (`-0.1906` [`-0.3290`, `-0.0541`]) and nDCG@10 (`-0.1258` [`-0.2321`, `-0.0188`]) are entirely below zero** (worse than BM25).
- **`hi` & `te`:** All four metric CIs include zero (inconclusive; point estimates `-0.0292` to `-0.1290`).
- **`hinglish`:** All four CIs are **entirely below zero** (R@10 `-0.4516` [`-0.6129`, `-0.2581`], MRR `-0.3618` [`-0.5086`, `-0.2177`]).

### `paraphrase-multilingual-mpnet-base-v2` − `bm25`

- **`en` & `hinglish`:** All four CIs are **entirely below zero** (`en` R@10 `-0.3871` [`-0.5484`, `-0.2258`]; `hinglish` R@10 `-0.5161` [`-0.6774`, `-0.3226`]).
- **`te`:** R@10 (`-0.2581` [`-0.4839`, `-0.0323`]), MRR (`-0.1841` [`-0.3626`, `-0.0107`]), and nDCG@10 (`-0.1933` [`-0.3771`, `-0.0084`]) are **entirely below zero**; R@5 (`-0.2258` [`-0.4516`, `+0.0000`]) includes `0.0000` (inconclusive).
- **`hi`:** All four CIs include zero (inconclusive, though point estimates are negative: `-0.1336` to `-0.2258`).

---

## 3. Summary & Cautious Interpretation

- **Where BGE-M3 Gains Come From:** Overall gains over BM25 are driven by large, statistically supported improvements on **Hindi** (`+0.2581` R@10, `+0.3000` MRR, `+0.3001` nDCG@10) and **Telugu** (`+0.3871` R@10, `+0.3659` MRR, `+0.3825` nDCG@10), where native-script queries have zero lexical overlap with the English corpus.
- **English & Hinglish:** On Latin-script queries (`en` and `hinglish`), BM25 vs. BGE-M3 paired differences all contain zero (`inconclusive_contains_zero`), which **must not** be interpreted as proof of equivalence.
- **E5 and MPNet:** Both underperform BM25 overall, with especially large drops on `hinglish` (`-0.4516` and `-0.5161` R@10).
