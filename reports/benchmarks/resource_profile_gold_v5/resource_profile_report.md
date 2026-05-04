# Resource Profile Report

- Experiment: `resource_profile_gold_v5`
- Generated: `2026-04-01 03:23:32 UTC`

## Research context

This report measures resource consumption (RAM, CPU, training time, model size, inference latency) across model tiers to support the research question: _What is the minimum hardware profile needed to run a functional MLOps workflow for Vietnamese text classification?_

## Training resource consumption

| Model | Tier | Train Time (s) | Peak RAM (MB) | Avg CPU (%) |
|---|---|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 11.841 | 240.4 | 617.8 |
| `TF-IDF + LinearSVM` | Classical ML | 2.803 | 237.2 | 139.6 |
| `TF-IDF + MLP` | Shallow Neural | FAILED | - | - |

## Task: `sentiment` — accuracy + model size

| Model | Tier | Accuracy | Macro-F1 | Model Size (KB) |
|---|---|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 0.8119 | 0.6518 | 306.9 |
| `TF-IDF + LinearSVM` | Classical ML | 0.8374 | 0.6317 | 306.8 |
| `TF-IDF + MLP` | Shallow Neural | - | - | 0.0 |

## Task: `user_need` — accuracy + model size

| Model | Tier | Accuracy | Macro-F1 | Model Size (KB) |
|---|---|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 0.8374 | 0.7780 | 385.2 |
| `TF-IDF + LinearSVM` | Classical ML | 0.8688 | 0.8229 | 385.1 |
| `TF-IDF + MLP` | Shallow Neural | - | - | 0.0 |

## Task: `sentiment` — inference latency

| Model | Tier | Mean (ms) | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---:|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 0.371 | 0.357 | 0.462 | 0.721 |
| `TF-IDF + LinearSVM` | Classical ML | 0.348 | 0.334 | 0.441 | 0.528 |
| `TF-IDF + MLP` | Shallow Neural | - | - | - | - |

## Task: `user_need` — inference latency

| Model | Tier | Mean (ms) | P50 (ms) | P95 (ms) | P99 (ms) |
|---|---|---:|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 0.367 | 0.36 | 0.441 | 0.532 |
| `TF-IDF + LinearSVM` | Classical ML | 0.347 | 0.337 | 0.445 | 0.666 |
| `TF-IDF + MLP` | Shallow Neural | - | - | - | - |

## Resource efficiency analysis

Resource Efficiency Ratio = Macro-F1 / Peak RAM (MB). Higher ratio = better accuracy per unit of memory.

### Task: `sentiment`

| Model | Tier | Macro-F1 | Peak RAM (MB) | Efficiency Ratio |
|---|---|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 0.6518 | 240.4 | 0.002711 |
| `TF-IDF + LinearSVM` | Classical ML | 0.6317 | 237.2 | 0.002663 |
| `TF-IDF + MLP` | Shallow Neural | - | - | - |

### Task: `user_need`

| Model | Tier | Macro-F1 | Peak RAM (MB) | Efficiency Ratio |
|---|---|---:|---:|---:|
| `TF-IDF + Logistic Regression` | Classical ML | 0.7780 | 240.4 | 0.003236 |
| `TF-IDF + LinearSVM` | Classical ML | 0.8229 | 237.2 | 0.003469 |
| `TF-IDF + MLP` | Shallow Neural | - | - | - |

## Raw profiles

- `TF-IDF + Logistic Regression`: see `resource_profiles.json`
- `TF-IDF + LinearSVM`: see `resource_profiles.json`
- `TF-IDF + MLP`: see `resource_profiles.json`
