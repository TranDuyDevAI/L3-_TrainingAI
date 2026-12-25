# P02 · Training log triage

[Prompt generator and runner](evaluate.py) · [Fixed holdout](holdout.csv) · [Frozen revision](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/e60fc3a34ad9e502b5920625c270f81cf770626c)

Route a single synthetic training event to one check. The agent has no training permissions. V0 uses an empty examples element. V1 inserts these four examples in the same XML prompt. Each output is exactly one label.

| Input | Output |
|---|---|
| trùng mã bệnh nhân | SPLIT |
| VRAM exhausted on device 0 | MEMORY |
| unknown finding code | LABEL |
| checkpoint saved successfully | REVIEW |

## Evidence

Same 16 rows, four per route. The script checks a fixed SHA-256, rejects token-set duplicates between examples and evaluation, and uses gold labels only for scoring.

| Version | Examples | Valid labels | Correct | Accuracy |
|---|---:|---:|---:|---:|
| Lexical V0 | 0 | 16/16 | 11/16 | 68.75% |
| Lexical V1 | 4 | 16/16 | 14/16 | 87.50% |
| LLM V0 | 0 | pending | pending | pending |
| LLM V1 | 4 | pending | pending | pending |

The lexical comparison uses binary word cosine similarity with REVIEW for zero overlap. It gained 18.75 percentage points. Rows 03, 05 and 10 improved. Rows 07 and 11 still lack matching terms. The author saw the synthetic set and earlier exploratory results before selecting the four examples. This is a development check only. The lexical scorer always emits an allowed label and cannot prove LLM prompt quality or medical performance.

From the repository root run `python P02/xray/evaluate.py` for the recorded lexical check. For actual prompt evaluation with local Ollama and the named model available, run `python P02/xray/evaluate.py gemma3:1b`. Each request is stateless with temperature 0 and seed 42. Record the model version, per-row answers, schema rate and accuracy. Do not alter the holdout. A positive LLM gain remains unverified.

```text
backend lexical
01 SPLIT 'SPLIT' 'SPLIT'
02 MEMORY 'MEMORY' 'MEMORY'
03 LABEL 'REVIEW' 'LABEL'
04 REVIEW 'REVIEW' 'REVIEW'
05 MEMORY 'REVIEW' 'MEMORY'
06 REVIEW 'REVIEW' 'REVIEW'
07 SPLIT 'REVIEW' 'REVIEW'
08 LABEL 'LABEL' 'LABEL'
09 REVIEW 'REVIEW' 'REVIEW'
10 SPLIT 'REVIEW' 'SPLIT'
11 LABEL 'REVIEW' 'REVIEW'
12 MEMORY 'MEMORY' 'MEMORY'
13 LABEL 'LABEL' 'LABEL'
14 SPLIT 'SPLIT' 'SPLIT'
15 REVIEW 'REVIEW' 'REVIEW'
16 MEMORY 'MEMORY' 'MEMORY'
schema_valid 16 16 of 16
correct 11 14 of 16
delta_pp 18.75
```
