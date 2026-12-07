# Planner 0.20 / integrator 0.8
PR24 push and PR checks passed. This branch versions the tested HOI4txt parser, ordinary single-file ZIP reader, preflight/normalization, worker adapter, and three test files (all seven Git blob hashes match the local source). UI/build/integrator remain in local source kit, not this PR.
- HOI4_Companion_Kit_0.20.zip SHA256 1944ca8a2275eb157352ac8fe5aadb6c2ffc1e6f6d5478b41934960d2fa55495
- HOI4_Frontage_Planner_0.20.zip SHA256 7c7ab9df3fb5f1d3566a947992b481e4051ab9e32e74f4fb514aa2108f6eba17
- HOI4_Integration_Tool_0.8.zip SHA256 504990bf246ed2d3d402ce9fd91e7749a789baf5c17fb41c2756d8e367f1e12f
- Planner HTML SHA256 5f30f7d335ffccb571980bf6db0a7221661e82d8eede158a49b1d6f6fedf3a07
- Integrator HTML SHA256 fc329252e6d51aba9aaff5fb837e8190e5eabc4d04cf2360aa9259abb2b60f39

Local QA: 142 Node + 28 Python planner; 43 Chromium planner runs including touch. Integrator 23 custom suites (22 portable + conditional recovered UI270), 25 Node tests including seven CLI, 6 Chromium runs with six legacy suffixes and sandboxed worker. Clean extraction verified 164 manifest entries, automated tests repeated, identical HTML and ZIP rebuilds. Eight new tests: four failed on 0.19, two more before second fix, all pass now. Synthetic benchmark 3 runs/version, second save 2 million scalar assignments: median maximum animation-frame gap 583.3 to 16.8 ms, median elapsed 606.9 to 570.3 ms. No claim about game FPS or physical hardware. 
Current actual encyclopedia UI238 candidate state found, bytes not accessible; synthetic UI238 only. No hard-coded UI300 recency assumption. Real file and loopback HTTP navigation blocked by administrator; browser tests use set_content. Real game files, binary saves, physical devices, Windows/Android packaging unverified. Worker required for text/ZIP comparison, no synchronous fallback if blocked. Full comparison aggregation still on main thread. Main unchanged.
