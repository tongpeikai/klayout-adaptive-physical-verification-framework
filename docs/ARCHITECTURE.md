# Architecture

The release implementation is maintained in `adaptive_pv/`. Recursive KLayout shape iteration preserves hierarchy and instance transforms. Partitioning adds rule-distance halo; native `Region` checks run on full or local regions. A bounded LRU cache, scheduler, incremental updater, deduplicator, and metrics reporter form the remaining execution stages. Missing dependency evidence causes a full-check fallback.
