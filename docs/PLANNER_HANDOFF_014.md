# Planner integration handoff — 0.14

Full local source artifact: HOI4_Frontage_Planner_0.14.zip
ZIP SHA-256: 6cb3904e07f3b10132d346065f201499849a97fb88ddd32931820134a8eb6de2
Standalone HTML SHA-256: c25a76e2507821ca1429e53b4ed481944b99f37160fca7f5bf7173a6b5fc5907

This branch contains the hour-aware comparison core and tests from 0.13–0.14, not the complete UI. The source archive includes build.py, modules, navigation assets, fixtures, tests and HANDOFF.md. Obtain that artifact from the development conversation. Do not treat this branch as a full application release.

Integration boundary: keep map/logistics/save analysis isolated from the encyclopedia and designers. Preserve the latest encyclopedia source and hash before integrating; use a separate local screen or isolated document rather than concatenating global scripts. Agree on division width, consumption units, game version and mod identity before transferring values. Do not claim exact game mechanics or authenticate saves via declared metadata. No real game data redistributed. No main modifications.

Local QA: 138 automatic tests; 19 previous browser runs after grouping plus 3 navigation runs, repeated after final contrast fix. Final standalone HTML rebuilt with identical SHA-256. Chromium uses set_content and synthetic data; real saves, binary files and physical devices not tested.
