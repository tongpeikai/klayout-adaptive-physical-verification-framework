# Benchmark protocol

Use `python benchmark.py --layout testdata.gds --repeats 5 --output results.json` with one fixed layout and rule configuration. The harness performs a warm-up, measures baseline, partitioned/cached, and local incremental modes, and records P50/P95 wall time, peak RSS, cache hit rate, checked-region fraction, duplicate count, and exact violation-set equality. Optimized samples after warm-up are cache-hit timings and are not DRC geometry speed claims. Store JSON/CSV and the command line. Do not publish performance claims when equality is false.
