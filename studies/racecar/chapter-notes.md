# Chapter notes: work package H, the scripted race car

Facts only, no chapter prose. Each result carries one label: **measured**, **claimed** or
**not assessed**. Counts fixed by the plan are marked **design**.

**Not a result about any real car.** The car is a script built to the public 2022 rulebook.
CFD against reality: **not assessed**.

## Where the numbers come from

- Gate answers and timings: [gate-report.md](gate-report.md)
- Every dimension and setting: [sources.md](sources.md)
- Plan and split: [design.csv](design.csv) (committed in `7891670`, before any case ran)

## Facts so far (2026-12-06)

| Fact | Value | Label |
|---|---|---|
| Machine | Mac mini, Apple M1, 8 cores (4 performance + 4 efficiency), 8 GB | measured |
| OpenFOAM | v2606, native Apple-silicon build, Homebrew cask, installed in 25 s | measured |
| Tutorial speed | motorBike, 353,525 cells: 296 s end to end; simpleFoam 1.14 s per iteration per million cells on 6 processes | measured |
| Regulation pinned | 2022 F1 Technical Regulations, Issue 13, 16 Aug 2022, SHA-256 `c75044b5…a596` | measured (hash) |
| Use of the regulation as a public basis | no term in the text restricts it; legal opinion | not assessed |
| Script starting point | our own; the candidate repository was not opened | design |
| Parameters | 5: front and rear ride height, front and rear flap angle, diffuser exit height | design |
| Watertight check | 313 of 313 cars pass (nominal, 32 corners, 280 planned cases), no hand repair | measured |
| Plan | 280 cases: 192 train, 48 in-range test, 40 out-of-range test (front ride height 15–25 mm, below every training case) | design |
| Surrogate training price | planning estimate only, taken from package E's spec (about $35 clean, $70 with a rerun, on rented H100s); H's dataset is smaller | claimed (estimate) |
