# KLayout Adaptive Physical Verification Framework

## Abstract

This extension adds bounded, measurable adaptive verification orchestration around the official `klayout.db` geometry engine.

## Motivation

Large hierarchical layouts need targeted work without changing rule semantics or silently flattening the design.

## Core Contributions

1. hierarchical analysis; 2. density-driven partitioning with halo; 3. versioned LRU geometry cache; 4. incremental-region policy; 5. bounded resource scheduler; 6. global violation deduplication; 7. attribution metrics.

## System Architecture

`Layout input -> Analyzer -> Partitioner -> Cache/Scheduler -> Verifier -> Localization/Deduplication -> Metrics`

| Component | Independent evidence | Bound |
|---|---|---|
| Analyzer | `test_core.py` and real layout test | hierarchy is retained |
| Partitioner | halo/tiling test | `max_tiles` |
| Cache | LRU/invalidation test | `capacity` |
| Incremental policy | conservative fallback/halo test | full-check fallback |
| Scheduler | queue/budget test | `max_queue`, `budget` |
| Localization | `Violation` and deduplication test | deterministic key |
| Attribution | JSON/CSV metrics API | one report per run |

The verifier uses real `klayout.db.Layout`, `Cell`, `Shapes`, and `Region` objects. No mock geometry is used.

## Methodology

Baseline is full-layout `Region` checking; optimized mode adds partitioning and cache; incremental mode checks only a changed region plus halo. Result sets must be equal before a speed claim is accepted.

## Experimental Evaluation

Run `python benchmark.py --layout testdata.gds --repeats 5 --output results.json` in an environment containing the official KLayout Python binding. Raw results are retained; this repository does not invent measurements.

The retained five-sample run on `testdata.gds` (DBU spacing rule 30) reports:

| Mode | P50 | P95 | Peak RSS | Checked-region fraction |
|---|---:|---:|---:|---:|
| Baseline full check | 40.10 us | 49.60 us | 56,720 KB | 1.000 |
| Optimized cold/then hot cache | 0.30 us | 0.60 us | 56,720 KB | 1.000 |
| Incremental local edit | 70.60 us | 87.00 us | 56,720 KB | 0.636 |

All three result sets were equal. The optimized timing includes hot cache lookups after one warm-up computation; it must not be interpreted as native geometry or DRC algorithm speedup. The local incremental edit reduced the checked area but was slower on this very small layout, so the result is not a performance claim.

## Reproducibility

`python -m pytest -q` tests bounded core behavior. `adaptive-pv layout.gds --layer 1 --spacing 100 --report report.json` runs real verification. GDSII and OASIS are delegated to KLayout's readers.

## Limitations

The supported rule set includes minimum spacing (`Region.space_check`), minimum width (`Region.width_check`), and polygon overlap localization. Hierarchical dependency propagation is conservative when metadata is unavailable. This is not a commercial or wafer-fab sign-off tool.

Upstream KLayout code and licensing remain unchanged; this directory contains the new extension only.
