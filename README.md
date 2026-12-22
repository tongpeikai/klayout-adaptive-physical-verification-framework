# KLayout Adaptive Physical Verification Framework

## Abstract

Version 1.1.0 provides bounded, measurable adaptive physical verification around the official KLayout `klayout.db` geometry engine. It is designed for reproducible experiments on hierarchical layouts and does not claim wafer-fab sign-off capability.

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

The implementation uses real KLayout `Layout`, `Cell`, recursive shape iterators, `Shapes`, and `Region` APIs. The source code is in [`adaptive_pv/`](adaptive_pv/), with architecture details in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

`VerificationEngine` is the single execution path for full, partitioned, cached, and incremental modes. It builds hierarchy dependencies, invalidates cache generations after edits, and falls back to native full verification when differential equality cannot be proven.

## Experimental Evaluation

The current v1.1.0 scale experiment uses deterministic synthetic layouts, five post-warm-up samples, and identical rule/result semantics. The release test suite passes 69/69 tests, and the largest measured checked-region reduction is 48.5% (10,000 objects).

| Objects | Full P50/P95 | Incremental P50/P95 | Incremental RSS | Checked-region fraction |
|---|---:|---:|---:|---:|
| 100 | 17.39/18.42 ms | 29.42/30.75 ms | 63,184 KB | 0.658 |
| 1,000 | 211.12/224.55 ms | 350.74/361.49 ms | 78,500 KB | 0.549 |
| 10,000 | 2.284/2.398 s | 3.685/3.771 s | 217,080 KB | 0.515 |

All result sets were equal (100% complete result-set equality). Incremental timing includes a separately recorded independent full-result correctness check (100: 17.22 ms median; 1,000: 213.14 ms; 10,000: 2.32 s) and safe-fallback timing. The reduced checked region did not produce an end-to-end performance gain; this negative result is retained in `adaptive_pv/v11-final-scale-results.json`. Hot-cache lookup is not a claim of native DRC geometry acceleration.

## Reproducibility

```text
python -m pip install -e adaptive_pv
python -m pytest -q adaptive_pv/tests
adaptive-pv adaptive_pv/testdata.gds --layer 0 --spacing 30 --report report.json
python adaptive_pv/benchmark.py --layout adaptive_pv/testdata.gds --layer 0 --spacing 30 --repeats 5 --output results.json
python adaptive_pv/experiments.py --objects 100,1000,10000 --repeats 5 --output scale-results.json
```

The GitHub Actions workflow runs the same installation, test, CLI, and benchmark smoke checks. GDSII and OASIS input are delegated to KLayout readers.

The current v1.1.0 scale experiment uses deterministic 100, 1,000, and 10,000-object layouts with five post-warm-up samples; raw output is retained in `adaptive_pv/v11-final-scale-results.json`. The older 50,000-object result is historical v1.0/v1.1-development data and is not a current-version claim. Incremental execution and its independent full-result correctness check are reported separately in JSON.

## Repository Structure

`src/`, `scripts/`, `samples/`, `testdata/`, `etc/`, and the root build files are the unmodified upstream KLayout source and build tree. `adaptive_pv/` contains the independent Python extension, its tests, reports, and CLI. `docs/` contains project documentation and `.github/workflows/adaptive-pv.yml` contains the extension CI path.

## Upstream Attribution

KLayout is developed and maintained by Matthias Koefferlein and contributors. This repository retains the upstream KLayout source, license, copyright, version metadata, and build configuration. The seven contributions described above are original extension code under `adaptive_pv/`; unchanged upstream C++ code is not claimed as original work.

## Limitations

Supported rules are minimum spacing, minimum width, and polygon overlap localization. Missing hierarchy dependency metadata causes a safe full-check fallback. This is not a commercial physical verification product or wafer-fab sign-off tool.

## Upstream and Licensing

KLayout is the upstream project; its license, copyright, and attribution are retained in [`LICENSE`](LICENSE) and [`COPYRIGHT`](COPYRIGHT). This framework is an independent extension and does not replace or modify upstream KLayout sources.
