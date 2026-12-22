# Architecture

The release implementation is maintained in `adaptive_pv/`. Recursive KLayout shape iteration preserves hierarchy and instance transforms. `HierarchyDependencies` records parent/child instance bounds and propagates affected regions. `VerificationEngine` unifies native full checks, deterministic partition ownership, bounded geometry caching, and incremental edits. Differential comparison against a native full result causes a safe full-check fallback.
