# Claim impact and proposed edits

The historical results stay in place. See [machine comparison](regression.json)
and the replay matrix in README. These are previously seen receipts. No fresh
confirmation of the original performance claims follows from replay.

| Study and evidence | Interpretation and change needed |
|---|---|
| Sphere, Morrison analytical drag | draw.py samples air in-box and wider air or water outside the use stratum. The known-fluid reading guards viscosity and permits derived Re. The hidden reading cannot. Neither establishes performance for every fixed viscosity. |
| Airfoil, XFOIL | Free transition in-box, wider alpha or tripped outside, conditional on convergence. Unknown transition and missing roughness do not have certified ranges. Restrict to the sampled mix, separate from PhysMAP measurements. |
| Pipe, analytical Nu | Training fixes heat flux. Historical out-of-range draws choose wide heat flux or in-box wall temperature with equal branch probability. A visible wall supports a guard, a hidden wall only a population reading. No arbitrary wall or entry-length guarantee. Changing the declared edge tests configuration sensitivity. |
| DrivAerML, CFD | Reference REMIT records known design settings, unknown ground/wheel treatment discrepancy and CFD-to-road gap with no columns. Re-cuts reuse 145 cars. No inference to arbitrary road conditions. |
| DrivAerNet++, CFD | Reference REMIT makes dimensions, body, underbody and wheel observable. Their differences are observed design variation. The selected fixed-area convention and unknown CFD discrepancy remain separate. Offline aggregate verification only. |

The stratum proportions and out-of-range mixtures are design choices in
[draw.py](../rq1-throwaway/steps4to7/draw.py), not measured deployment rates.
Under fixed stratum counts, iid within a pooled route needs justification.
Use empirical descriptions wherever that assumption is unsupported.

## Proposed replacement language by section

These are drafting suggestions based on the supplied section descriptions.
No manuscript or Google document was changed.

* §2, after the description of unknown-at-use inputs, add “Observability and
  variability are separate. A hidden value can vary across exchangeable cases
  or remain fixed at an unknown condition. A range alone specifies no law.”
* §3, replace any unconditional absorption claim with “The tolerance limit
  includes the sampled variation in hidden inputs under the stated use
  population. It need not hold conditional on each hidden value.”
* §3a, append “In the experimental interval extension we enumerate feasible
  cells. For exhaustive finite alternatives we require simultaneous conditional
  limits and use their maximum. We abstain on continuous intervals lacking a
  uniform argument, even if the sampled endpoints pass.”
* Limitations, add “Bounding prediction discrepancy against an analytical or
  CFD reference does not bound the physical response. Resolving an uncertain
  input may require observations or many reference evaluations. Counts of
  deferred queries alone cannot measure that workload.”

Use the study table with separate continuous and finite columns. Retain
the existing figure as an edge-sensitivity illustration only. The earlier
PhysMAP endpoint proposal cannot establish interior extrema.

## Candidate evidence to add

In the analytical pipe stress test, both endpoints met the empirical target
on all seven requests. Two requests had an interior failure, including
11/200 within tolerance at Re 2300. The continuous rule deferred all seven.
The finite rule tied the one-entry comparator. In transfer, water exceeded
the sphere tolerance and missing XFOIL calibration blocked the airfoil
decision. Neither industrial dataset supplied the conditional evidence
for the proposed unknown-input request. See the [five-case matrix](README.md).
