# Architecture

The framework keeps hierarchy intact during analysis and uses KLayout's native database and region operations for geometry. The seven modules are independently testable: `analyzer`, `partition`, `cache`, `verify`, `scheduler`, `violations`, and `metrics`. A verifier may reject incremental execution when dependency information is unavailable and fall back to a full check. Queue length, worker count, cache capacity, and cost budget are explicit bounds.
