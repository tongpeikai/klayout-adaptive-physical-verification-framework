# KLayout Adaptive Physical Verification Framework

## Abstract

This research engineering extension provides bounded, measurable adaptive physical verification around the official KLayout `klayout.db` geometry engine. It is designed for reproducible experiments on hierarchical layouts and does not claim wafer-fab sign-off capability.

## Motivation

Hierarchical layouts need targeted checks without unnecessary flattening, uncontrolled memory growth, or changes to rule semantics.

## Core Contributions

1. Hierarchical Layout Analyzer
2. Adaptive Spatial Partitioning with rule-distance halo
3. Hierarchy-Aware Geometry Cache with bounded LRU invalidation
4. Incremental Region Verification with conservative full-check fallback
5. Resource-Aware DRC Scheduler with bounded queues and worker limits
6. Violation Localization and cross-partition Deduplication
7. Verification Performance Attribution with JSON/CSV reports

## System Architecture

`Layout input -> recursive hierarchy reader -> analyzer -> partition/cache/scheduler -> native Region rules -> localization/deduplication -> metrics`

The implementation uses real KLayout `Layout`, `Cell`, recursive shape iterators, `Shapes`, and `Region` APIs. The source code is in [`adaptive_pv/`](adaptive_pv/), with architecture details in [`adaptive_pv/docs/ARCHITECTURE.md`](adaptive_pv/docs/ARCHITECTURE.md).

## Experimental Evaluation

The retained five-sample experiment uses `adaptive_pv/testdata.gds`, DBU spacing 30, and identical rule/result semantics:

| Mode | P50 | P95 | Peak RSS | Checked-region fraction |
|---|---:|---:|---:|---:|
| Baseline full check | 40.10 us | 49.60 us | 56,720 KB | 1.000 |
| Optimized hot-cache lookup | 0.30 us | 0.60 us | 56,720 KB | 1.000 |
| Incremental local edit | 70.60 us | 87.00 us | 56,720 KB | 0.636 |

All result sets were equal. The optimized timing is a hot-cache lookup after one warm-up computation and is not a claim of native DRC geometry acceleration. The small incremental case reduced the checked area but was slower; the negative performance result is retained in [`adaptive_pv/final-results.json`](adaptive_pv/final-results.json) and [`adaptive_pv/final-results.csv`](adaptive_pv/final-results.csv).

## Reproducibility

```text
python -m pip install -e adaptive_pv
python -m pytest -q adaptive_pv/tests
adaptive-pv adaptive_pv/testdata.gds --layer 0 --spacing 30 --report report.json
python adaptive_pv/benchmark.py --layout adaptive_pv/testdata.gds --layer 0 --spacing 30 --repeats 5 --output results.json
```

The GitHub Actions workflow runs the same installation, test, CLI, and benchmark smoke checks. GDSII and OASIS input are delegated to KLayout readers.

## Limitations

Supported rules are minimum spacing, minimum width, and polygon overlap localization. Missing hierarchy dependency metadata causes a safe full-check fallback. This is not a commercial physical verification product or wafer-fab sign-off tool.

## Upstream and Licensing

KLayout is the upstream project; its license, copyright, and attribution are retained in [`LICENSE`](LICENSE) and [`COPYRIGHT`](COPYRIGHT). This framework is an independent extension and does not replace or modify upstream KLayout sources.
