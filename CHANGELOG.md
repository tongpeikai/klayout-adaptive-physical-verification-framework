# Changelog

## v1.1.0

- Unified full, partitioned, cached, and incremental execution through `VerificationEngine`.
- Added hierarchy dependency tracking, real box add/delete/move edits, byte-budget cache eviction, and differential correctness fallback.
- Added deterministic 100/1000/10000-object experiments and expanded correctness coverage.
- Added native spacing, width, overlap, and minimum-area rule configuration through the CLI.
- Added separate incremental, independent correctness-check, and fallback timing fields; marked the earlier 50,000-object experiment historical.

## v1.0.0

- Published the KLayout Adaptive Physical Verification Framework.
- Added seven independently testable contributions, real KLayout geometry integration, bounded resource controls, reproducible baseline/optimized/incremental experiments, and CI.
