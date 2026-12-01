# PersonaScript AI — Ablation Benchmark Results

Evaluated across **5 creator topics** (target avg sentence length: **14.4 words**).

| Configuration | Avg Ref Similarity (%) | Avg Style Match (%) | Sentence Length MAE (words) | Avg Latency (ms) |
|---|---:|---:|---:|---:|
| Baseline (No Memory) | 9.6 | 52.0 | 3.02 | 0.02 |
| Knowledge-Only (RAG) | 85.4 | 79.0 | 2.08 | 0.03 |
| Style-Only | 12.1 | 54.3 | 3.14 | 0.03 |
| PersonaScript AI (Full) | 84.8 | 78.2 | 2.26 | 0.04 |
