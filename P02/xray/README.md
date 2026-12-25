# P02 · Route X-ray training logs

The agent routes one log to a split audit, GPU memory check, label audit or manual review. It cannot run jobs. [12 demonstrations](evaluate.py) cover English and Vietnamese, abbreviated GPU messages, different descriptions of leakage and routine events. Three examples per route. The XML prompt changes only the examples array.

## Paired experiment

[16 synthetic messages frozen in Git](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/e60fc3a34ad9e502b5920625c270f81cf770626c), four per route. The evaluator checks the content hash and rejects exact token-set overlap with demonstrations. Gold labels are only used for scoring. From repo root run:

```bash
python P02/xray/evaluate.py
```

**Lexical baseline only** (cosine on binary word vectors, first maximum wins, REVIEW for no match). Accuracy rose from 11/16 (68.75%) to 16/16 (100%), +31.25 percentage points. Columns are ID, expected, definitions only, definitions plus examples.

```text
backend lexical
01 SPLIT 'SPLIT' 'SPLIT'
02 MEMORY 'MEMORY' 'MEMORY'
03 LABEL 'REVIEW' 'LABEL'
04 REVIEW 'REVIEW' 'REVIEW'
05 MEMORY 'REVIEW' 'MEMORY'
06 REVIEW 'REVIEW' 'REVIEW'
07 SPLIT 'REVIEW' 'SPLIT'
08 LABEL 'LABEL' 'LABEL'
09 REVIEW 'REVIEW' 'REVIEW'
10 SPLIT 'REVIEW' 'SPLIT'
11 LABEL 'REVIEW' 'LABEL'
12 MEMORY 'MEMORY' 'MEMORY'
13 LABEL 'LABEL' 'LABEL'
14 SPLIT 'SPLIT' 'SPLIT'
15 REVIEW 'REVIEW' 'REVIEW'
16 MEMORY 'MEMORY' 'MEMORY'
correct 11 16 of 16
delta_pp 31.25
```

The first exploratory run defaulted to SPLIT on zero matches (9/16 vs 15/16). We changed both arms to REVIEW to match the prompt's fallback. The holdout was visible during example design, and phrases overlap. This is a development check, not independent validation or medical accuracy.

## LLM evidence pending

With a local Ollama server and gemma3:1b available:

```bash
python P02/xray/evaluate.py gemma3:1b
```

Each call is stateless, temperature 0, seed 42. Unexpected outputs count as incorrect. Record the actual model version and paired output. Only claim LLM improvement if the second accuracy exceeds the first. Do not tune on these rows.
