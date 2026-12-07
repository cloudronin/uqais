<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The wheel layer: a known-answer isolated wheel (steps W0–W3)

Vishnu's task of 2026-12-07. The question: our tyre reads Cp 1.02 at the pressure peak ahead
of the contact line (fa_d01_tyre, gate report T1). Is our tyre building the wrong wake, and is
that wake what fills the tunnel mouth?

The benchmark wheel is a test piece, copied from a published shape on purpose. The car's tyre
still comes from the rulebook's dimensions (D-03..D-06). Only the contact-patch method carries
over. Every result is labelled **measured** (our runs), **claimed** (a source says so) or **not
assessed**. No paper PDFs are kept in the repository.

## W0, part 1: sources (2026-12-07)

### Correction to the record

- The 1.62, 1.73 and 1.74 that the gate report gives for the pressure peak (T1, from L-02) are
  **computed** values (Dassanayake et al.'s unsteady RANS, DES and LES), not measurements. The
  gate report's wording "the papers give 1.62–1.74" did not say so. The measured peak on
  Fackrell and Harvey's wheel has not yet been read from a primary source (below).

### What the sources reachable so far give

| Item | Value | Source | Label |
|---|---|---|---|
| Benchmark wheel | Fackrell and Harvey's "A2" | L-02 ("Wheel geometry") | claimed |
| Diameter | d = 415.9 mm | L-02 | claimed |
| Width at the shoulder | b = 185.4 mm | L-02 | claimed |
| Shoulder / sidewall profile radii, hub | not given ("the edge was simplified" for the hub) | L-02 | missing |
| Reynolds number on the diameter | 5.3 × 10⁵ | L-01 (sets its inlet speed "to match the reference Reynolds number") | claimed, second-hand |
| Test speed | not given; Re 5.3 × 10⁵ on 415.9 mm implies about 19 m/s at ν = 1.5 × 10⁻⁵ m²/s. L-02 ran its CFD at 18.6 m/s | L-01, L-02 | inference |
| Rotating-wheel CL, CD (experiment) | Axon's computed 0.476 and 0.602 are "within 8.2 % and 3.8 %" of the experiment, which implies about 0.44 and 0.58 if Axon is high in both. The reference area is not stated | L-01 | claimed, second-hand, derived |
| Peak Cp ahead of the contact line (experiment) | "can exceed one" (L-W1, summarising Fackrell and Harvey). A web search summary of L-W2 (not read) gives "greater than 2" for the rotating case | L-W1; L-W2 (not read) | claimed, second-hand |
| Separation on top (experiment) | about 280° in L-02's angle convention, which L-02's unsteady RANS and DES match | L-02 | claimed |
| Negative peak just behind the contact line | not observed in the experiment; L-02's CFD gives Cp −0.45 / −0.44; McManus and Zhang's is "at a much higher magnitude" | L-02 | claimed |
| The jetting | the boundary layers on the wheel and the moving ground are squeezed toward the contact line and leave as jets at the wheel's edges; this is the pressure peak's cause | L-02, L-W1 | claimed |
| Wake at 2.5 D behind (experiment, Bearman et al. 1988) | one pair of counter-rotating streamwise vortices, 0.25 D above the ground | L-03 (citing Bearman et al.) | claimed, second-hand |
| L-02's mesh (unsteady RANS, Fluent, k-ω SST) | trimmed cells with prism layers, 3.48 M cells (GCI 1.7 % lift, 2.7 % drag against 6.97 M), y+ < 1 on the wheel, 2.7 at the contact patch | L-02 | claimed |

### What is still missing, and why

| Source | Wanted for | Status |
|---|---|---|
| Fackrell, J.E. and Harvey, J.K. (1973), "The flowfield and pressure distribution of an isolated road wheel", *Advances in Road Vehicle Aerodynamics*, BHRA, pp. 155–165; and (1975), "The aerodynamics of an isolated road wheel", Proc. 2nd AIAA Symp. on Aerodynamics of Sports and Competition Automobiles, pp. 119–125; Fackrell's 1974 PhD thesis (University of London) | the measured Cp around the centreline, CL, CD, reference area, test speed, the A2 profile radii | no online copy found |
| McManus, J. and Zhang, X. (2006), *J. Fluids Eng.* 128, 520–530, doi:10.1115/1.2175158 | contact-patch treatment, mesh, CL/CD/Cp against the experiment, the A2 dimensions as they used them | eprints.soton.ac.uk/42972 and the CORE copy refuse automated readers (HTTP 403) |
| Alsudani, A. (2024), "Reynolds-Averaged Navier–Stokes Simulations of Unyawed and Yawed Rotating Wheels", MSc thesis, TU Delft (OpenFOAM, cfMesh, Fackrell A2, a contact-patch step with a step-size study) | the step's height and width, the mesh it needed, the OpenFOAM settings | the PDF is 59 MB, over the reader's 10 MB limit; only the abstract was read |
| L-W2: "The effects of simplifications on isolated wheel aerodynamics" (2015), *J. Wind Eng. Ind. Aerodyn.* (ScienceDirect S0167610515001968; authors and volume not confirmed) | measured and computed Cp peaks, the effect of the contact treatment | paywalled |
| Mears, A.P. (2004), PhD thesis, Durham University (etheses.durham.ac.uk/3124) | measured centreline pressures on a rotating wheel, including behind the contact | over 10 MB |

The pass band is not written yet. It needs the measured values above. Part 2 of W0 (the pass
band and the wheel script) follows once the primary values are read.

### The car's current tyre treatment (what W1 must copy)

Read from `cfd/case.py` and `cfd/floor_alone.py` (measured, from the code):

| Item | Car today |
|---|---|
| Contact patch | the tyre is sunk 8 mm into the ground (D-06), 1.1 % of its 720 mm diameter; no step, no plinth |
| Wheel motion | `rotatingWallVelocity`, ω = U∞ / (r − squash), so the contact speed equals the ground speed |
| Ground | moving wall at U∞, no prism layers (D-44) |
| Wall treatment | wall functions (`nutkWallFunction`, `kqRWallFunction`, `omegaWallFunction`); no prism layers on the tyre |
| Surface cells on the tyre | snappyHexMesh level (4, 5): 20 mm and 10 mm at h0 = 0.32 m |
| Cells around the contact patch | box `contactF5` at level 5 (10 mm), up to z = 0.08 m |
| Solver | simpleFoam, k-ω SST, steady, 3000 iterations, fields averaged over the last 1000 |
