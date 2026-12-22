# Benchmark protocol

Run the commands in the root README with a fixed layout, rule configuration, and five post-warm-up samples. Baseline performs a full native check. Optimized measures partitioned geometry plus cache behavior; hot cache lookup is reported separately from geometry computation. Incremental checks the changed region plus halo and compares its result set with the full native result. Publish JSON and CSV raw data, P50/P95 wall time, peak RSS, cache hit rate, checked-region fraction, deduplication count, and result equality. Do not claim a speedup when result sets differ.
