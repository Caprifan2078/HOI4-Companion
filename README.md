# HOI4 Companion

Offline-first, unofficial Hearts of Iron IV companion project.

## Status

The existing local baseline is UI181 (single-file HTML). This repository is a development workspace, not a released build. The baseline application has not been uploaded here yet.

## Development rules

- Preserve working functionality; use isolated branches and reviewable changes.
- Keep source provenance, patch versions and uncertainty visible. Archived statistics are not proof of game accuracy.
- Run regression tests before marking a build ready. Report browser checks separately from simulated DOM tests.
- Prefer offline, open technologies and measured improvements over unnecessary dependencies.
- Do not commit proprietary game files, extracted graphics, personal saves, credentials or model weights without appropriate rights.
- Keep public automation fixtures synthetic; real saves and local datasets remain local.

## Baseline

UI181: 28,869,843 bytes; SHA-256 `744b721ae8e9821d4a8bf7a87d192105518cbfceec670245542be7c2b43cea94`.

## Priorities

1. Verifiable game calculations and versioned data.
2. Maintainable modular source and reproducible builds.
3. Browser regression tests and accessibility on mobile and desktop.
4. Local AI integration and evidence-backed guidance.
5. Android and Windows packaging after the web core is verified.

Not affiliated with Paradox Interactive. Hearts of Iron IV belongs to its respective rights holders.
