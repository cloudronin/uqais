# Transfer registration · v0.7 candidate

Freeze uqais.interval and the pipe plan at 9284a7c. Require passing fixtures,
exact legacy comparisons and no unsupported pipe acceptance before execution.
This follow-on design uses only declarations, existing generator support and
known historical receipts. No new transfer outcomes read. No refit after audit.

## Fresh conditional experiments

Per example separately, one continuous request and one exhaustive two-state
request with the same endpoints. Fixed route per finite state. Keep the original
draw.py GPs and reference functions. One-entry comparator uses both states
and therefore the same worst limit by construction. Within each example,
90% content, family confidence 95%, .05/4 per state and candidate, conditional
iid draws with separate calibration and audit. No joint claim across studies.
Use seeds [70801 or 70802, example index, state index], log-uniform nuisance
draws per condition. 60 calibration attempts per endpoint, 30 audit attempts
per endpoint and midpoint. No replacement. Record nonconvergence, require
all calibration attempts successful for finite acceptance, otherwise defer.
No assumption about unseen nonconvergence, scope only successful reference
evaluations. Audit reports observed tolerance hits, coverage where bounded,
successful denominator, failures and cost. Compare same reference on both
states (two per deferred finite request). No estimate for a continuous solve.
Abstain on every continuous request. Zero unsupported acceptances is required.
A finite limit permits a probability of individual errors over tolerance.

* Sphere (0). Cd relative error <= .10, Morrison only. Fix diameter .02 m.
  U log-uniform 1–5 m/s within both legacy branches. The hidden viscosity
  alternatives are the water and air constants in build.py (m²/s). Their
  hull is a designed stress interval, with no assertion of real fluid support
  between them. Re lies between 1319 and 99602 by monotonicity of UD/nu.
  The held-air guard can change, so continuous routing defers. Finite states
  explicitly identify guard conditions. No roughness or turbulence claim.
* Airfoil (1). Absolute Cl error <= .10, XFOIL 6.99 NACA 2412 at Mach 0,
  free transition Ncrit 9. Alpha [7,9] degrees straddles the declared 8°
  cut, a designed uncertainty scenario within training. Re log-uniform
  600000–2800000 rounded to 0.1 as passed to XFOIL. No forced-transition
  or real NACA measurement claim. Use draw.py sweep and timeout unchanged.
  Record failures as missing. No interpolation of missing reference answers.

## Industrial screening

One hypothetical request per dataset for an unresolved material input.
DrivAerML absolute Cd .010, CFD, fixed 145-car split. Ground/wheel treatment
discrepancy has no observed column or supported range. DrivAerNet++ absolute
Cd .020 on selected fixed-area scale, registered 880-case design. Wheel is
observed, ask what happens if it cannot be supplied. No paired wheel variants
at a certified common design are declared for this request. No evidence
establishes an interval, sampling law or exhaustive geometry list for either.
Use only reference REMIT metadata. Test missing-feature abstention, never
access new labels. No manufactured geometry, model runs or solver calls.
Existing recorded results are historical regression only. The denominator
is one feasibility screen each, never a population fallback estimate.
