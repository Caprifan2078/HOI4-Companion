# Map gesture release QA — 2026-12-08

Base: 634dbb8, PR #39. Locally reproduced 3 failing tests on exact baseline blobs; 9/12 passed before, 12/12 after on Node 22.16.0. Sample the final pointerup coordinates without duplicate transforms; ignore cancel coordinates and preserve tap slop. No full map HTML or device verification. Main untouched. Next: integrate full Map Studio sources and run real pointer browser tests.
