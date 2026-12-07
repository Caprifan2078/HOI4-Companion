# Planner 0.21 / integrator 0.9

Baseline PR25 25025ccb0dbb9d10ec8a208070b91e14bff1bcee: push and PR checks passed. This branch carries seven tested, byte-matched source and test files for cancellable campaign and map jobs, preflight diagnostics, bitmap transfer/hydration, and automatic discovery of core tests. Full UI, integrator and browser tests remain in the downloadable source kit; repository CI checks core only. No main modifications.

- HOI4_Companion_Kit_0.21.zip SHA256 90eb0470a40cbd741c2250917344d30e14bdf3531fc82b1d23d656f6b8bb2c84
- HOI4_Frontage_Planner_0.21.zip SHA256 8424d128193dad6748a1454f06e3ab2ffc277ae2ccc8327fd6fba5edc0d1b062
- HOI4_Integration_Tool_0.9.zip SHA256 93a68c7c5319b69b92ed331445e0c9e4eeedfe0ce655144163cc6fa56ad8acf8
- Planner HTML SHA256 591358224c38d52fbd97963af7a25c2d7bdec9eb6eb9a99127c66ccb2f9926cb
- Integrator HTML SHA256 0d5db432e3bd6fd6259ee312d2dd66cf4276280f0585a7b2bfc59999209ce095

Local QA: 154 Node + 28 Python planner checks, 49 final Chromium runs; integrator 23 custom suites (22 portable + conditional recovered UI270), 28 Node checks, 6 Chromium runs including seven prior insertions. Synthetic 200k JSON rows and 12M BMP pixels, three runs per version: median maximum animation-frame gap JSON 200.0 -> 16.7 ms, BMP 416.7 -> 16.8 ms. BMP elapsed 502.4 -> 547.1 ms, JSON 289.6 -> 283.3 ms. No claim about physical device FPS. Known limitations: actual current encyclopedia bytes unavailable; no real Steam files, binary saves, physical device, Windows/Android or APK/EXE tests. Browser set_content only; file/HTTP navigation blocked in environment. Full UI source bridge blocked by Library quota; no user files removed. Full archive and repository overlay pack retain the source.
