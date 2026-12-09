<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- SPDX-FileCopyrightText: 2026 Vishnu Vettrivel -->
# The body layer: the top of the body's lift (work package H)

Vishnu, 2026-12-07, after revision D: whole-car revisions are open again, one experimental change
per whole-car run; low-risk fixes already logged may ride along. Priority: the top of the body,
−1209 N in revision D, the largest loss on the car. Method as for the floor and the wheel:
breakdown, literature, isolate, then shape changes one per run.

"Top of body" means every part that is not a wing, the floor, its tunnels or a tyre: survival
cell and nose, sidepods, airbox and engine cover, mirrors, helmet, halo, brake drums, the
suspension members and the cut surfaces of the cockpit and airbox inlet (as in the gate report's
step 3). Full car, newtons, downforce positive, so a negative number is lift. All values are
**measured** by this CFD (revision D, h05d, fields averaged over the last 1000 of 2500
iterations, the whole-car default D-45) unless marked. Not a claim about any real car.

## 1. Breakdown (measured, 2026-12-07)

Code: [`cfd/body_breakdown.py`](cfd/body_breakdown.py) (parts labelled as in
`cfd/parts_breakdown.py`; X bins; plan tiles; the picture).

### By part

| Part | Revision C (last iteration) | Revision D (averaged) | Up-facing | Down-facing | Side | Drag |
|---|---|---|---|---|---|---|
| Sidepods | −612 | **−623** | −455 | −98 | −70 | 97 |
| Nose and survival cell | −389 | **−382** | −138 | −181 | −62 | 34 |
| Airbox and engine cover | −114 | −113 | −104 | 0 | −9 | −6 |
| Rear suspension (6 members) | −94 | −115 | −366 | +253 | −1 | 14 |
| Front suspension (6 members) | −187 | −9 | −355 | +347 | −1 | 43 |
| Mirrors | −18 | −13 | −69 | +56 | −1 | 30 |
| Helmet | −27 | −29 | −10 | −18 | −1 | −15 |
| Brake drums | −18 | −8 | −67 | +59 | 0 | 74 |
| Halo | +24 | +26 | −37 | +63 | 0 | 17 |
| Cockpit opening (cut) | +55 | +57 | +58 | 0 | −1 | 50 |
| Airbox inlet (cut) | 0 | 0 | +18 | −18 | 0 | 17 |
| **Top of body** | **−1378** | **−1207** | **−1524** | **+463** | **−146** | **353** |

(Revision C is re-labelled here with the same code; it differs from the step-3 table by 5 N.)

### Along the car (net, newtons per 0.5 m of X; front axle at X = 0, rear axle at 3.6)

| Part | −1.5 to −1.0 | −1.0 to −0.5 | −0.5 to 0 | 0 to 0.5 | 0.5 to 1.0 | 1.0 to 1.5 | 1.5 to 2.0 | 2.0 to 2.5 | 2.5 to 3.0 | 3.0 to 3.5 | 3.5 to 4.0 | Sum |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sidepods | | | | | | **−259** | **−219** | −103 | −21 | −18 | | −622 |
| Nose and survival cell | +33 | +68 | −11 | −62 | −30 | −68 | **−140** | −81 | −48 | −14 | −25 | −382 |
| Airbox and engine cover | | | | | | | −53 | −53 | −9 | | | −113 |
| Front suspension | | | +12 | −21 | | | | | | | | −9 |
| Rear suspension | | | | | | | | | | −12 | **−102** | −114 |
| Mirrors, helmet, halo, drums, cuts | | | −11 | | | +9 | +28 | | | | | +33 |
| **Top of body, revision D** | +33 | +68 | −10 | −80 | −26 | **−318** | **−384** | **−237** | −78 | −44 | −129 | **−1207** |
| Top of body, revision C | +33 | +65 | −160 | −136 | −10 | −286 | −354 | −258 | −81 | −112 | −83 | −1378 |

### Seen from above

![Revision D: Cp from above, and the top of the body's downforce per m² of plan, faces looking up and faces looking down](figures/body/h05d_body_top.png)

Top: Cp on everything not facing down. Middle: the top-of-body faces that look up, as
downforce per square metre of plan (red is lift). Bottom: the top-of-body faces that look down,
drawn as from above.

### Where the suction sits

1. **The front of the sidepods, X = 1.0 to 2.25 m: −581 N.** Most of it is on their top
   (−455 N up-facing for the whole sidepod). It is strongest across the crown and along the outer
   shoulder just behind the faired nose (the tile X 1.0–1.25, Y 0.4–0.5 averages Cp −0.46). The
   sidepod top is a 1.55 m² plate (full car) at a mean Cp of −0.18. From X 2.5 rearward, where
   the sidepod falls into the coke, it carries almost nothing (−39 N).
2. **The groove between the survival cell and the sidepod, Y = 0.2 to 0.3 m, X = 1.25 to
   2.25 m.** This holds the five worst tiles of the car (−49 to −76 N each per 0.25 m × 0.1 m).
   At X = 1.3 the sidepod's inner wall stands 20 mm off the cell's side, making a slot about
   450 mm deep that is open at the top. Further back, the two meet at Z ≈ 0.54 and leave a closed
   triangular channel just above the floor (sections: `figures/body/h05d_sections.png`). The
   up-facing faces at the slot's mouth see Cp −0.4 to −0.6.
3. **The underside strips are not a real loss.** The channel and the crevices where the cell
   and sidepod bottoms meet the floor are fed from the front and sit at Cp ≈ +0.55. Their
   down-facing walls push the body up by 275 N (X 1.0–3.4, Z < 0.35). The same pressure pushes
   down on the floor's top beneath them. Inboard of Y = 0.35, the floor's top gains +363 N against
   −260 N on the body walls above it, so the crevices net about +100 N of downforce. In the part
   table they appear as body lift and floor downforce. Most of the cell's −181 N "down-facing"
   lift is this.
4. **The survival cell and cockpit surround, X = 1.25 to 2.0 m** (the cell's top and sides at
   the cockpit rim, and the airbox shoulders): −138 N up-facing on the cell, −104 N on the
   airbox and engine cover. The engine cover is only a small term.
5. **The rear suspension, X = 3.5 to 3.75 m: −102 N** (arms re-aligned below, section 6).
6. **The suspension members carry the largest single suctions** (−355 and −366 N on their
   upper faces), but their lower faces cancel most of it. Front: −9 N net. The front of the
   car, X −0.5 to 0.5, went from −296 N in revision C to −90 N in D. That is D-81's front arms.

**Up-facing surfaces carry the loss (−1524 N); the down-facing ones (+463 N) and the crevices
partly offset it.** 78 % of the net lift (−939 N) is between X = 1.0 and 2.5 m.

## 2. Literature (2026-12-07): **no known-answer case exists; the layer is "not assessed against experiment"**

Sources L-B1 to L-B5 in `sources.md`. Ideas are taken from them; no numbers, because no case
matches our body.

- **Is there a measured test case for a body like ours? No.** The nearest is Newbon's Durham
  thesis (L-B1): a 25 % generic car with sidepods and an engine cover, a rolling road, a balance
  and 119 pressure taps. But it is built to 2006–08 rules (a stepped flat floor, no tunnels), it
  has only five taps on the sidepod top, and its split of forces between body and floor comes
  from CFD, not measurement. It can at most check the trend of Cp along the sidepod top, and its
  geometry is not published as data. The others (L-B4, L-B5, a Formula Student model) give
  whole-car forces only. **So the top-of-body forces stay "measured by our CFD, not assessed
  against experiment".**
- **Is body lift of this kind reported? Yes, as a computed or inferred result.** L-B1's CFD finds
  that the upper body makes lift, much of it from suction at the sidepod's leading edge, and that
  the floor alone gives about the whole car's downforce. L-B3's RANS of a different car gives
  lift on the sidepods and the upper body, "because they deflect the flow downwards".
- **Is our size in line? Ours is about twice as large (plausibility only, claimed vs measured).**
  L-B3's table sums to about 0.44 m² of lift area on the sidepods, upper body, cockpit and driver,
  less 0.10 m² of downforce on the front bodywork. Ours is 0.80 m² for the top of the body
  (1207 N / 1500 Pa), 0.42 m² of it on the sidepods against their 0.20. Their car is a 2017 car
  and a computation, so this says only that ours is on the high side, not what it should be.
- **Lift on the body is not always a loss (claimed, L-B2).** Honda describes making lift on parts
  high above the ground on purpose: it turns the front wing's upwash into downwash, which feeds
  the floor and rear wing. L-B1 adds that this helps only if the downwash lands where it is
  used. **Consequence for us:** every body change is judged on the whole car (total downforce, the
  floor and the rear wing), not on the body's own number. The keep rule in §4 says so.
- **Half-model caution (claimed, L-B1):** its CFD with a symmetry plane gave 16 % less downforce
  than the full model (CL −0.79 against −0.94; measured −1.10). Ours is a half model too. A full
  model of revision D would need about 4.3 M cells and about 7 GB, too close to the mini's 8 GB.
  The effect on our car is **not assessed**.
- **Shaping ideas taken (claimed by their sources):**
  1. A sharp sidepod leading edge separates, and its suction makes much of the sidepod's lift.
     Round it, or turn the flow with vanes (L-B1).
  2. A sidepod undercut whose downwash seals the floor's side (L-B2, +1.5 % in their tunnel).
  3. Too much front-wing load makes upwash that stalls the parts behind it. The front arms can
     turn that upwash down (L-B2; our D-81 front arms are now neutral).
  4. An open engine-cover exit (chimney) added downforce and drag in L-B2. We model no
     cooling flow (D-12), so this does not apply until cooling is modelled.
  5. 2022-era "downwash" sidepods: a gully on top and a ramp down toward the floor's rear.
     This comes from journalism (not measured), so it is an idea only.

**Added the same evening: five papers Vishnu supplied (L-B6 to L-B10, in refs/ outside the
repository).** Two of them matter here.

- **Toet 2013 (L-B6) gives a team's split of a whole car's forces.** Its Fig. 7 splits an early
  2009 car's downforce and drag into six groups. Our revision D, split the same way:

| Group | Toet 2009 car: % of total downforce (read by us from the chart) | Revision D (N) | Revision D ÷ its floor | Toet ÷ its floor | Drag, Toet % | Drag, revision D % |
|---|---|---|---|---|---|---|
| Front wing assembly | +29 | +880 | +0.72 | +0.55 | 20 | 5 |
| Front wheel, suspension, drum | −0.5 | −322 | −0.26 | −0.01 | 9.5 | 29 |
| **Chassis, bodywork etc.** | **−8** | **−1076** | **−0.88** | **−0.15** | 9.5 | 13 |
| Floor and diffuser | +53 | +1226 | 1 | 1 | 13.5 | 7 |
| Rear wheel, suspension, drum | +2 | −515 | −0.42 | +0.04 | 18 | 35 |
| Rear wing assembly (with the beam wing) | +25 | +749 | +0.61 | +0.47 | 29.5 | 11 |

  Per cent of the total is misleading for us, because our total is small (943 N). So the
  comparison is against each car's own floor. Toet does not say whether his split was
  measured or computed, so it is **claimed**, not a known answer for our shape. Read that way:
  - **Our wings are close to his** (0.72 and 0.61 of the floor, against 0.55 and 0.47).
  - **Our bodywork lifts about six times as much** (0.88 of the floor, against 0.15).
  - **Our wheel groups lift −837 N where his are about zero.** They also make 64 % of our drag,
    against his 27.5 %.
  - Inference, not a target: with his body and wheel ratios on our floor, revision D would make
    about 2700 N, a CLA of about 1.8 m², inside the band. That is the size of the two gaps, the
    body and the wheels, together.
  - The same section says "parts are very interactive". Making the front suspension neutral on
    their car lowered its total downforce. That supports judging every body change on the whole
    car (§4).
- **Katz 2006 (L-B7) explains why our body lifts.** A body with a flat bottom and a curved top
  near the ground lifts, and the lift grows as the gap falls (potential flow over a hemisphere
  gives CL = 11/8 from its top alone). Our sidepods and cell are exactly that: closed, curved
  tops sitting on the floor. The remedies he names act on the underside (streamline or seal it),
  which our floor already does. On the top, the lever is the shape of the curvature: B1 and B2 in
  §4.
- Zhang, Toet and Zerihan (L-B8) note that the sidepods, the undertray and the rear wing all
  work in the front wing's wake and vortices, which is the question §3 measures. Soso and Wilson
  (L-B9) and Fanger-Vexler et al. (L-B10) are about a following car and a road saloon; they are
  not used.
- **The verdict stands: there is no known-answer case for our body.** L-B6's bar chart is the
  only number for a whole open-wheel car's bodywork, and it is a different car, so it can only
  serve as a plausibility check.

**Still not reached:** Katz (1985), SAE 850283, and Katz and Garcia (2002), SAE 2002-01-3311
(paywalled at SAE; measured open-wheel bodies, old). Neither is needed to go on.

## 3. Isolate: the body with and without the front wing ahead of it. Written before the run (2026-12-07)

**The question:** how much of the −1207 N is the body's own, and how much is caused by the
front wing's wash (the upwash behind a downforce-making wing and the vortices off its flap ends)?

**The cheapest set that answers it: one new run.** Revision D with the front wing left out and
everything else unchanged: same body, floor, tyres, arms, mesh settings, solver and averaging.
`run_case h05d_nofw --revision D --omit front_wing --avg 1000` (D-91). Compared with h05d, which
we already have, the change in each top-of-body part, by X bin, is the lift that the wing's wash
causes there. Whatever remains is the body's own lift, in the presence of the tyres and the floor.

- **Why not a body-alone pair (no wheels, no wings, with and without the wing):** that is two
  runs, not one. It would also remove the tyre, and in step 2 the tyre and the wing interact
  strongly at the floor (an interaction of −728 N, gate report). The wing's wash reaches the
  body through the tyre's wake as well as directly. A pair without tyres would measure a wash
  the car does not have. That pair is only worth running if the one run leaves the answer
  unclear (decision rule below).
- **Cost:** about 2.1 M cells (h05d had 2.17 M; the wing's refinement boxes stay, so the mesh
  ahead of the car is unchanged), mesh about 5 min, solve about 2 h, about 3.5 GB. Spend $0.
- **What it changes besides the body:** the floor loses the wing's effect on the tunnel inlet,
  and the front tyre's wake moves. Those are reported, not graded.

**Expectation (inference, low confidence):**

| Quantity | h05d (with wing) | h05d_nofw expect | Why |
|---|---|---|---|
| Top of body, net | −1207 N | **−850 to −1150 N**: the wing's wash causes 5–30 % of the body's lift | a downforce-making wing turns the air up behind it, and the cell and the sidepod noses then meet it at a nose-up angle. The air at the front arms climbs at 8–14° (D-81), part of that from the tyre |
| Nose and cell, X −0.5 to 1.0 | −116 N | −20 to −100 N | closest to the wing |
| Sidepods, X 1.0 to 2.5 | −581 N | −450 to −600 N | 2.5 m behind the wing; most of their lift is their own (shape) |
| Front arms | −9 N | −80 to +60 N | set to the flow angle measured with the wing (D-81); without it the angle changes and so does their lift |
| Rear of the car, X ≥ 2.5 | −251 N | within ±60 N | far from the wing |
| Floor + tunnels | +1226 N | +1300 to +1700 N | the wing alone cost the floor 876 N in step 2 (fa_d01_wing); in the car the tyre already takes much of that (interaction) |
| Whole-car downforce | +943 N | +300 to +900 N | the wing's own +880 N is gone; the floor and the body recover part of it |

**Decision rule, written before the run:**

- If the top of the body changes by less than **150 N** (about 3 SE of the whole-car downforce,
  taken as 2 × 16 N on each run, plus a margin of 100 N for the different tyre wake), the lift
  is the body's own. Shape changes to the body (section 4) come first; the wing is not touched.
- If it rises by **150 N or more**, the wing's wash is a cause, in proportion to the change. The
  ranking in section 4 is then redone with the wing's inboard loading as a candidate. Any change
  to a nominal wing angle is put to Vishnu first, with its effect on the planned ranges.
- If the sign is mixed (some parts better, some worse, with a net change under 150 N but part
  changes over 100 N), the body-alone pair is proposed to separate the two routes.

**Queue:** fa_w01 (solving, ends about 19:05) → wh_w2a (wheel, minutes) → **h05d_nofw** → fa_w02
and the next wheel run, each written before it runs.

### Result: run h05d_nofw, revision D without the front wing (measured, 2026-12-08). **The top of the body changes by +150.6 N: rule 2 by 0.6 N, and all of it is the front arms**

| Quantity (mean fields, last 1000 of 2500 iterations, by part) | h05d | h05d_nofw | Change | Expected | Result |
|---|---|---|---|---|---|
| **Top of body, net** | −1207 N | **−1057 N** | **+151 N** | −850 to −1150 N | as expected |
| Nose tip, X −1.5 to −0.5 | +102 N | +16 N | **−85 N** | not predicted | the wing *helps* the nose tip |
| X −0.5 to 1.0 (nose, cell, front arms) | −116 N | +84 N | +200 N | −20 to −100 N | **not as expected** (the arms) |
| of which front arms | −9 N | **+148 N** | **+157 N** | −80 to +60 N | **not as expected** |
| of which nose, cell and the rest | −108 N | −64 N | +43 N | | |
| Sidepods, X 1.0 to 2.5 | −581 N | −561 N | +20 N | −450 to −600 N | as expected |
| Rear of the car, X ≥ 2.5 | −254 N | −238 N | +16 N | within ±60 N | as expected |
| Floor + tunnels | +1226 N | +1185 N | **−41 N** | +1300 to +1700 N | **not as expected** |
| Rear wing, endplates, pylon | +689 N | +779 N | +90 N | not predicted | |
| Tyres | −705 N | −714 N | −9 N | | |
| **Whole car** | +943 N (SE 16) | **+246 N** (SE 32) | −697 N | +300 to +900 N | **below** |
| CDA | 1.15 m² | 1.125 m² | | | |
| Cells / mesh / solve / memory | 2.17 M | 2.01 M / 5.3 / 114.8 min / 3.3 GB | | about 2.1 M / 5 / 120 min / 3.5 GB | as expected |

The whole car's four batch means are 168, 219, 302 and 293 N: still rising over the averaging
window, so this run is less settled than h05d, and its SE (32 N) is twice what the rule assumed.

**Grading by the decision rule written before the run.** The top of the body rose by 150.6 N:
150 N or more, so **rule 2 applies, by 0.6 N.** Rule 3 (mixed signs) needs a net change under
150 N, so it does not apply, also by 0.6 N. A margin of 0.6 N against an SE of 32 N means the run
sits on the line. Rule 2 is applied as written: the ranking in §4 is redone with the wing's
inboard loading as a candidate. What the run shows decides where it ranks:

- **The whole +151 N is the front arms (+157 N).** The arms were turned to the flow measured
  *with* the wing (D-81), so with the wing they are near zero (−9 N). Without it, the flow they
  meet changes, and at their old angles they make downforce. That is an alignment effect, not
  lift the wing causes on the body. Any change to the wing's loading would be followed by
  re-aligning the arms, as D-81 did.
- **The rest of the body changes by −7 N, in both directions.** Without the wing the nose tip
  loses 85 N, so the wing pushes it down. The nose and cell behind it gain 43 N, the sidepods
  20 N and the rear 16 N.
- **The sidepod suction is the body's own:** −561 N without the wing against −581 N with it.
- **Re-ranked §4:** B5 (front-wing inboard loading) **stays last**. Unloading the wing inboard
  would give up wing downforce for at most what re-aligning the arms already recovers. B1 stays
  first. **No nominal wing angle is proposed for change.**
- **Not expected, reported:** the front wing *helps* the floor in the whole car (floor and
  tunnels −41 N without it). In step 2, with no body and no rear of the car, the wing alone cost
  the floor 876 N (fa_d01_wing). Inference: with the tyre, body and rear wing present, the wing's
  effect on the floor is small. The rear wing gains 90 N without the front wing ahead. The air
  reaching it was not probed in this run.

## 4. Shape changes: proposals, one per whole-car run, ranked by expected gain (2026-12-07)

Not built yet. The first is built once the isolation run (§3) has been graded, because its
decision rule can reorder this list. Each run is one change on the last kept revision, with
the same mesh, solver and averaging. **Corrected 2026-12-07 on Vishnu's instruction:** the rear
arms (D-92) no longer ride along with B1. They are revision E, run alone first (h05e, §6). B1 is
revision F, built on E if E is kept and on D if not. Expected gains are **inference, low confidence**. No other party's CAD
or picture is used: every shape below is a change to our own stations, within the volume the
regulation text defines.

**Keep rule for every body change (written before any runs):** keep it if the **whole car's
downforce** rises by more than max(100 N, 2√(se_b² + se_r²)), **and** the underfloor (floor
and tunnels, by part) does not fall by more than that same threshold, **and** CDA stays in
band and the car stays legal. The body's own number is reported, not graded: lift on the body
can feed downwash to the floor and rear wing (L-B2), so only the whole car decides.

| Rank | Change | What it targets | Rule it stays inside | Expected change (body / whole car) |
|---|---|---|---|---|
| **1** | **B1: a longer, lower sidepod nose.** The sidepod top rises steadily from Z 300 at XF 1100 to its full height at XF 2000, instead of reaching 560–580 by XF 1250–1450. Widths are unchanged. Today the section grows from 100 × 140 mm to 445 × 550 mm within 350 mm, a blunt front edge. | the −581 N on the sidepods' front, X 1.0–2.25: suction at the sidepod's leading edge (our §1; claimed by L-B1 for its car). A forward-facing ramp should see pressure, not suction | Art. 3.7.1 (inside RV-RBW-SPOD, App. 1 §12, which sets only a ceiling; the curves stay convex and open); D-12 and D-64 heights are our own choice | body +100 to +300 N; whole car +50 to +250 N; drag ±20 N |
| 2 | **B2: a lower sidepod top.** Tops at XF 1450, 1700 and 2400 come down from 580, 565 and 500 mm to 450, 450 and 430 mm. Plan unchanged | the same crown suction, by making the body thinner | Art. 3.7.1, App. 1 §12 (ceiling only) | body +80 to +200 N; whole car +30 to +180 N |
| 3 | **B3: close the slot between cell and sidepod.** From XF 1250 to 1750 the sidepod's inner wall moves onto the survival cell's side, trimmed to it with a 50 mm fillet. That removes the 20 mm, 450 mm-deep slot and the crevice it feeds | the five worst tiles (Y 0.2–0.3, X 1.25–2.25), with Cp −0.4 to −0.6 at the slot's mouth | Art. 3.7.1 (RV-RBW-SPOD reaches Y = 0), Art. 3.11.1 (fillet ≤ 50 mm between front and rear bodywork) | body +50 to +200 N; whole car −50 to +150 N. The crevice now nets about +100 N on the floor, and it goes away with the slot |
| 4 | **B4: rounder sidepod shoulders.** Superellipse exponent 3.5 → 2.6, the cell's own value (D-11) | the outer-shoulder suction (tile X 1.0–1.25, Y 0.4–0.5, Cp −0.46) | Art. 3.7.1 b (convex curves only) | sign uncertain: body −100 to +150 N |
| 5 | **B5: front-wing inboard loading.** §3 (h05d_nofw) triggered rule 2 by 0.6 N, but the whole change was the front arms' alignment; the wing's wash on the rest of the body nets −7 N. Ranked last. A nominal wing angle would change, so it goes to Vishnu first, with its effect on the planned ranges | the wash on the nose and cell | Art. 3.9 / RV-FW | from §3 |
| — | **Engine cover: no candidate.** It carries −113 N, and the principal structure fixes its top at Z ≥ 968 (Art. 12.4.1; RS-RBW-EC must also stay hidden from the side, Art. 3.7.3 b), so there is little room | | | |
| — | **Sidepod undercut** (claimed by L-B2: downwash seals the floor's side) | targets the floor, not the body; our superellipse loft cannot make an undercut without new code | Art. 3.7.1 | later, after B1–B3 |

**Order:** h05e (the arms alone, §6) → B1 → B2 or B3, whichever is not made pointless by B1's result. One whole-car run each,
about 2 h, spend $0. Wheel runs and the front-wing runs go in between, each written up before
it runs.

## 5. The wings: loading on their own area, and the air reaching the rear wing (no runs; measured on h05d)

Each wing's downforce over its own planform: the plan area of its upward-looking faces, full
car. Endplates and the pylon are vertical, so they add force but no area. q = 1500 Pa.

| Wing | Downforce | Drag | Planform | **CL** | CD | L/D |
|---|---|---|---|---|---|---|
| Front wing (main 4°, flap 22°, outboard of Y 0.4 flap 14°) | 880 N | 84 N | 0.740 m² | **0.79** | 0.076 | 10.5 |
| Rear wing with endplates and pylon (main 6°, flap 35°) | 689 N | 166 N | 0.396 m² | **1.16** | 0.280 | 4.1 |
| Beam wing (one element, 10°) | 60 N | 18 N | 0.168 m² | **0.24** | 0.072 | 3.3 |

Spanwise, as CL on each 0.1 m strip's own planform (full car):

| Y (m) | 0–0.1 | 0.1–0.2 | 0.2–0.3 | 0.3–0.4 | 0.4–0.5 | 0.5–0.6 | 0.6–0.7 | 0.7–0.8 | 0.8–0.9 |
|---|---|---|---|---|---|---|---|---|---|
| Front wing | (nose) | 0.87 | 0.86 | 0.81 | 0.75 | 0.72 | 0.74 | 0.77 | 0.65 |
| Rear wing | **0.86** | 1.11 | 1.36 | 1.39 | 1.08 | | | | |
| Beam wing | 0.14 | 0.19 | 0.29 | 0.31 | 0.18 | | | | |

**The air reaching the rear wing (measured, `cfd/flow_probe.py`):** total pressure on the plane
50 mm ahead of the main plane's leading edge (x = 3.689 m), over the wing's frontal window (Y 0 to
0.48 m, Z 0.757 to 0.942 m in the ground frame). Total pressure is not changed by the wing's own
upstream influence, so Cp0 is the measure; Ux is shown for reference only.

| Y (m) | 0–0.1 | 0.1–0.2 | 0.2–0.3 | 0.3–0.4 | 0.4–0.48 | Window |
|---|---|---|---|---|---|---|
| Cp0 (1 = clean air) | **0.32** | **0.39** | 0.76 | 0.76 | 0.66 | **0.57**; 94 % of the window below 0.9 |
| Ux/U∞ | 0.44 | 0.49 | 0.79 | 0.79 | 0.71 | |
| Rear-wing strip CL (above) | 0.86 | 1.11 | 1.36 | 1.39 | 1.08 | 1.16 |

![Revision D: total pressure 50 mm ahead of the rear wing](figures/body/h05d_rear_wing_inflow.png)

- **The rear wing is in dirty air across its whole span, and badly so over its inboard
  0.2 m.** The weak centre of its loading (CL 0.86 against 1.39 at Y 0.3–0.4) sits where the
  inflow's Cp0 is 0.3–0.4.
- **Where the dirty air comes from (measured on the centre plane, `planes.npz`):** air with Cp0
  below 0.5 first appears above the airbox and roll structure at X = 2.0 m (Z 1.04–1.12, minimum
  Cp0 −0.62). From there it thickens down the engine cover: Z 0.85–1.08 at X 2.8 m, 0.59–1.12 at
  X 3.6 m. Two low lobes at Y ±0.1–0.15 m, Z 0.8–1.05 m reach the wing. **Inference, not
  checked:** this is the wake of the airbox and roll structure, which our model leaves closed
  (no engine intake flow, D-53 with the inlet as a cut, D-12). The helmet adds to it.
  Outboard, at Y 0.45–0.55 m, the rear tyre's top wake lowers the edge of the window.
- **Is either wing under-loaded?**
  - **Front wing: not in dirty air.** Nothing is ahead of it. Its loading is even across the
    span (0.65–0.87). Against the floor it carries 0.72 of the floor's downforce, against 0.55
    in L-B6, so it is not light for this car. Whether CL 0.79 is low for this section and
    setting in clean air is **not assessed**: we have no isolated-wing run.
  - **Rear wing: in dirty air,** as above. Its CL of 1.16 is an average over a centre at 0.86
    and an outer half at 1.36–1.39. On this inflow, the inboard 40 % of its span is under-loaded
    for the reason of the air it gets, not its setting. A higher flap angle would not fix it.
    The candidate is the wake ahead of it: the airbox and engine-cover region (later, after the
    sidepod work in §4).
  - **Beam wing: lightly loaded (CL 0.24, one element at 10°).** It sits under the engine cover's
    wake and above the diffuser exit. Not assessed further.
- **No nominal wing angle is moved.**

## 6. The rear suspension, re-measured and re-aligned (D-92, for the next whole-car run)

Flow angle at each member, measured on revision D's averaged solution (lines 30 mm ahead of the
leading edge and behind the trailing edge, along each member's own chord; the mean of the two,
`cfd/flow_probe.py`). Incidence is degrees nose down against the car's Z=0 plane, Art. 3.14.1 h.

| Member | Revision D setting (D-81) | Flow, measured in h05d | **Revision E (D-92)** | Held at the limit? |
|---|---|---|---|---|
| Rear upper, front leg | 3.6 | 1.97 | **2.0** | no |
| Rear upper, rear leg | −3.2 | 0.69 | **0.7** | no |
| Rear lower, front leg | 9.9 | 9.71 | **9.7** | no |
| Rear lower rear leg + driveshaft | 9.9 | 10.70 | 9.9 | yes (±10°) |
| Rear toe link | −2.0 | 2.73 | **2.7** | no |
| Rear pull rod | 9.9 | 13.18 | 9.9 | yes, 3.3° short |
| Front members (6), for comparison | 7.7–9.9 | 7.2–10.5 | unchanged | front upper front leg and lower rear leg want 10.2 and 10.5 |

- **The two members that moved most, the upper rear leg (+3.9°) and the toe link (+4.7°),** were
  set from revision C's flow, which the donor floor has changed. The pull rod still wants 13°,
  so it keeps some lift.
- **The front axle is left alone.** Every front member is within 2.2° of its setting, and the
  six sum to −9 N.
- **Expected in the next whole-car run (inference):** rear suspension from −115 N to −60 to
  +10 N. **Not bundled with B1** (Vishnu, 2026-12-07: one change per run): it runs alone as revision E,
  below.
- **Built and tested:** `dims.susp_incidence_e`, used from revision E; the Art. 3.14.1 h test
  covers both tables at all nine ride-height corners. Revision E builds (1.051443 m³ half body,
  against 1.051442 for D). No run uses it yet.

### Run h05e: revision E, the rear arms re-aligned and nothing else. Written before the run (2026-12-07)

- **The change (one):** D-92 alone. The six rear fairings turn about their load lines to the
  angles in the table above. Floor, body, wings, tyres, mesh settings, solver and averaging are
  revision D's (h05d): 2500 iterations, fields and forces averaged over the last 1000, SE from 4
  batch means. `run_case h05e --revision E --avg 1000 --keep-scratch`, kept so that the arms'
  flow angle can be measured again with `cfd/flow_probe.py`.
- **Expectation (inference, from the measured flow angles; low to medium confidence):**

| Quantity | h05d | Expect | Confidence |
|---|---|---|---|
| Rear suspension (6 members) | −115 N | **−60 to +10 N** (+55 to +125 N) | medium |
| Front suspension | −9 N | −35 to +15 N (unchanged) | medium |
| Floor + tunnels | +1226 N | +1170 to +1290 N; the arms sit over the diffuser, so their wake may move it either way | low |
| Rear wing / beam wing | +689 / +60 N | ±30 / ±20 N | medium |
| Every other part | | within ±25 N of h05d | medium |
| **Whole car** | **+943 N** (SE 16) | **+960 to +1100 N** | low |
| CDA | 1.15 m² | 1.13–1.17 m² (the rear arms make 14 N of drag) | medium |
| CLA | 0.63 m² | 0.64–0.73 m²: **still fails the band** | medium |
| Rear arms' flow angle, re-measured | | within ±1.5° of the new settings, except the pull rod and lower rear leg, still held at 9.9° | low |
| Cells / mesh / solve / memory | 2.17 M / 5.2 / 120.5 min / 3.5 GB | the same within 1 % / 5–6 / 115–130 min / under 4 GB | high |

- **Keep rule (written before the run).** This is not the body-change rule of §4, and the reason
  is stated here so it can be checked:
  - The expected whole-car gain (+55 to +125 N) straddles the 100 N floor of the body rule. So
    that rule would most likely drop a fix that works, or keep it only by chance. The change is
    local, so it is graded where it acts: on the rear suspension, by part. Run-to-run scatter of
    a part that did not change is measured: from revision C to D the sidepods moved 12 N, the
    survival cell 9 N and the airbox 1 N, although the floor under them was replaced.
  - **Keep revision E if all of these hold:**
    1. the rear suspension's downforce rises by **at least 40 N** (about three times that
       scatter);
    2. the whole car's downforce does not fall by more than its own noise:
       **Δ ≥ −2√(se_D² + se_E²)**, about −45 N with SE 16 N;
    3. the underfloor (floor and tunnels, by part) does not fall by more than 100 N;
    4. CDA stays in band, and the car stays legal (Art. 3.14.1 h, tested).
  - The whole car's change is also reported against the body rule (more than 100 N), for
    comparison only.
  - **Approved by Vishnu before the run (2026-12-07):** "Use the part-level keep rule for h05e
    as written in body-layer.md §6. Report the whole-car change against the 100 N rule for
    comparison only."
  - **If E is not kept,** B1 is built on revision D, and the arms go back on the list with what
    this run shows.
- **Then B1, as revision F on top of the kept revision, its own run,** with its expectation and
  keep rule (§4) written before it.
- **Queue:** after h05d_nofw (running, finishes about 21:20) and the wheel run wh_w2b (about
  6 min). So h05e starts about 21:30 and takes about 2 h.

### Result: run h05e, revision E, the rear arms re-aligned and nothing else (measured, 2026-12-08). **Not kept: the rear suspension gains 24 N, the rule needs 40 N**

| Quantity (mean fields, last 1000 of 2500 iterations) | h05d | h05e | Change | Expected | Result |
|---|---|---|---|---|---|
| **Rear suspension (6 members)** | −115 N | **−90 N** | **+24 N** | −60 to +10 N | **below** |
| of which up-facing / down-facing | −366 / +253 N | −367 / +276 N | −1 / +23 N | | |
| Front suspension | −9 N | −10 N | −1 N | −35 to +15 N | as expected |
| Floor + tunnels | +1226 N | +1268 N | +42 N | +1170 to +1290 N | as expected |
| Rear wing / beam wing | +689 / +60 N | +688 / +52 N | −1 / −8 N | ±30 / ±20 N | as expected |
| Every other part | | | within 8 N | within ±25 N | as expected |
| **Whole car** | +943 N (SE 16) | **+986 N** (SE 25; batch means 1032, 1015, 919, 976) | **+43 N** | +960 to +1100 N | as expected |
| CDA / CLA | 1.15 / 0.63 m² | 1.145 / 0.657 m² | | 1.13–1.17 / 0.64–0.73 | as expected; CLA still fails the band |
| Cells / mesh / solve / memory | 2.17 M / 5.2 / 120.5 min / 3.5 GB | 2.17 M / 5.0 / 116.1 min / 3.6 GB | | the same / 5–6 / 115–130 min / under 4 GB | as expected |

Rear-arm flow angle, measured again in h05e (`cfd/flow_probe.py`, incidence in degrees nose down):

| Member | Set (E) | Flow in h05d | Flow in h05e |
|---|---|---|---|
| Upper, front leg | 2.0 | 1.97 | 1.42 |
| Upper, rear leg | 0.7 | 0.69 | −0.53 |
| Lower, front leg | 9.7 | 9.71 | 9.50 |
| Lower rear leg and driveshaft | 9.9 (limit) | 10.70 | 11.11 |
| Toe link | 2.7 | 2.73 | 2.06 |
| Pull rod | 9.9 (limit) | 13.18 | 12.73 |

**Keep rule (written before the run, approved by Vishnu):**
1. Rear suspension up by at least 40 N: **+24 N, fails.**
2. Whole car not down by more than 2√(16² + 25²) = 59 N: +43 N, holds.
3. Underfloor not down by more than 100 N: +42 N, holds.
4. CDA in band and legal: holds.

**Revision E is not kept.** For comparison only, against the 100 N whole-car rule: +43 N, also
under.

- **The alignment did what it was meant to; the gain is smaller than I expected.** The four
  free members now sit within 1.2° of the flow, as expected. The 24 N came from the lower faces
  (+23 N). The suction on the upper faces (−367 N) did not move. So the remaining −90 N is not an
  angle error. Inference, not checked: it is the members' thickness in the air the diffuser draws
  upward, plus the two members held at the 10° limit (the pull rod wants 12.7°, the driveshaft
  leg 11.1°). My expectation assumed the lift scaled with the angle error, and it did not.
- **The whole car gained 43 N, mostly on the floor (+29 N) and tunnels (+13 N).** That is within
  the whole car's noise (59 N), so it is not evidence either way.
- **What follows:** B1 is revision F, built on revision D (the arms stay at D-81). The arms go
  back on the list: a thinner section, inside the rules D-60 cites (Art. 3.14.1, 3.14.3), is the candidate the
  measurement points to, not the angle. Not proposed yet.

## 7. B1: a longer, lower sidepod nose (revision F = D + B1, D-94)

![B1 against revision D: sidepod top and bottom (side), and widths (plan)](figures/body/revF_b1_sidepod.png)

**Built (2026-12-08).** Only the sidepods' top and bottom ahead of XF 2000 change. The top now
rises in a straight line, about 15°, from Z 300 at XF 1100 to revision D's own height at XF 2000
(540.6 mm). It passes 340, 394 and 461 mm at XF 1250, 1450 and 1700, where revision D has 560,
580 and 565. The nose section at XF 1100 is 100 mm wide and 80 mm tall, Z 220–300 (D: 100 × 140,
Z 300–440). Widths everywhere, and the whole loft from XF 2000 back, are revision D's. The
sidepods lose 11 % of their volume (0.722 to 0.640 m³ for the pair, as the loft is built; half
body 1.0514 to 1.0104 m³).

- **Built on revision D**, not E (E was not kept). The rear arms stay at D-81.
  `dims.DROPPED` records E, and `dims.has()` keeps a dropped revision's changes out of later
  revisions. Revision F builds with D's arms: tested.
- **Legal:** the car passes the regulation checks (`check_one`) at the nominal ride heights and
  at the two extreme corners. It sits inside RV-BODY-REAR (A1-12, a ceiling only): lower than
  D-64 and no wider, tested every 20 mm along the loft. The sections are convex superellipses
  (Art. 3.7.1). The top's crest at XF 2000 is convex. Test:
  `test_revision_f_is_b1_on_d_and_legal`.
- **No other party's CAD or picture is used.** The shape is our own stations, changed as §4
  described.

### Run h05f: revision F. Written before the run (2026-12-08)

- **The change (one):** B1 (D-94), against revision D (h05d). Mesh settings, solver and
  averaging are revision D's: 2500 iterations, forces and fields averaged over the last 1000,
  SE from 4 batch means. `run_case h05f --revision F --avg 1000 --keep-scratch`.
- **Expectation (inference, low confidence):**

| Quantity (mean fields, by part) | h05d | Expect | Why |
|---|---|---|---|
| Sidepods | −623 N | **−300 to −530 N** (+90 to +320 N) | the blunt front's suction (−581 N at X 1.0–2.25) is what B1 targets; a 15° ramp should see less suction, but its top still curves over at XF 2000 |
| Nose and survival cell | −382 N | −450 to −330 N | the cell's sides are now open above the sidepod from XF 1100 to 2000; that could go either way |
| **Top of body, net** | −1207 N | **−1100 to −850 N** (+100 to +350 N) | §4: +100 to +300 N |
| Floor + tunnels | +1226 N | +1120 to +1330 N | the sidepods sit on the floor's edge; less blockage may change the air reaching the floor's side either way |
| Rear wing / beam wing | +689 / +60 N | ±50 / ±20 N | the air reaching the rear wing comes mostly from the airbox and roll-structure wake (§5), not the sidepods |
| Tyres | −705 N | ±40 N | |
| **Whole car** | **+943 N** (SE 16) | **+990 to +1190 N** (+50 to +250 N) | §4 |
| CDA | 1.15 m² | 1.10–1.17 m² | a smaller frontal area of the sidepods; §4 said drag ±20 N, which was too narrow |
| CLA | 0.63 m² | 0.66–0.80 m²: **still fails the band** (1.0) | |
| Cells / mesh / solve / memory | 2.17 M / 5.2 / 120.5 min / 3.5 GB | 2.1–2.2 M / 5–6 / 115–130 min / under 4 GB | the same mesh settings, a slightly smaller body |

- **Keep rule (§4, written before any body run):** keep revision F if the **whole car's
  downforce** rises by more than max(100 N, 2√(se_D² + se_F²)), **and** the underfloor (floor
  and tunnels, by part) does not fall by more than that threshold, **and** CDA stays in band,
  **and** the car stays legal (tested). The body's own number is reported, not graded.
- **Note on the rule:** the expected whole-car gain (+50 to +250 N) straddles the 100 N floor,
  like h05e's did. Unlike the arms, a body change acts on the whole car through the air it sends
  to the floor and rear wing (L-B2), so §4's rule stays as written: the whole car decides.
- **Measured after the run, not graded:** the top of body by part and X bin (`body_breakdown`),
  the surface pressure from above against h05d, and the air reaching the rear wing
  (`flow_probe`).
- **Queue:** after the wheel run wh_w2c (below, about 30 min). Starts about when that finishes,
  about 2 h.

### Result: run h05f, revision F, B1 alone (measured, 2026-12-08). **Not kept: the whole car gains 52 N, the rule needs 100 N**

| Quantity (mean fields, last 1000 of 2500 iterations, by part) | h05d | h05f | Change | Expected | Result |
|---|---|---|---|---|---|
| **Sidepods** | −623 N | **−558 N** | **+65 N** | −300 to −530 N | **below** |
| of which X 1.0–1.5 / 1.5–2.0 / 2.0–2.5 / ≥ 2.5 | −259 / −219 / −103 / −42 N | −105 / −207 / −181 / −63 N | **+154** / +12 / **−78** / −22 N | | |
| Nose and survival cell | −382 N | −314 N | +68 N | −450 to −330 N | **above** (+64 N of it at X 1.0–2.0, beside the new nose) |
| **Top of body, net** | −1207 N | **−1069 N** | **+138 N** | −1100 to −850 N | as expected |
| Floor + tunnels | +1226 N | +1164 N | **−62 N** | +1120 to +1330 N | as expected; all of it on the floor's up-facing faces (402 → 341 N) |
| Rear wing / beam wing | +689 / +60 N | +668 / +61 N | −21 / +1 N | ±50 / ±20 N | as expected |
| Tyres | −705 N | −713 N | −8 N | ±40 N | as expected |
| Cockpit opening / engine cover / rear suspension | +57 / −113 / −115 N | +84 / −125 / −123 N | +27 / −12 / −8 N | not predicted | |
| **Whole car** | **+943 N** (SE 16) | **+995 N** (SE 22; batch means 934, 1020, 1032, 994) | **+52 N** | +990 to +1190 N | as expected, at the bottom |
| CDA / CLA | 1.15 / 0.63 m² | 1.142 / 0.663 m² | drag −13 N | 1.10–1.17 / 0.66–0.80 | as expected; CLA still fails the band |
| Cells / mesh / solve / memory | 2.17 M / 5.2 / 120.5 min / 3.5 GB | 2.16 M / 5.1 / 134.3 min / 3.45 GB | | 2.1–2.2 M / 5–6 / 115–130 min / under 4 GB | solve **above**: the wheel mesh-only trials ran alongside (3.22 s per iteration, against 2.89 for h05d) |

Air reaching the rear wing (`cfd/flow_probe.py`, plane 50 mm ahead of the main plane): Cp0 over
the wing's frontal window 0.573 → 0.561. Inboard (Y 0–0.3 m) it falls (0.32, 0.39, 0.76 → 0.29,
0.34, 0.67); outboard (Y 0.3–0.48 m) it rises (0.76, 0.66 → 0.78, 0.76). The share of the window
below Cp0 0.9 is 0.935 → 0.991.

**Keep rule (§4, written before the run):**
1. Whole car up by more than max(100 N, 2√(16² + 22²) = 54 N) = 100 N: **+52 N, fails.**
2. Floor and tunnels not down by more than 100 N: −62 N, holds.
3. CDA in band and car legal: holds.

**Revision F is not kept.** The next body run builds on revision D again.

- **B1 did what it targeted, and the suction moved back.** The sidepods' front (X 1.0–1.5) lost
  154 N of suction, about what §4 expected. But the top's crest at XF 2000 now carries the
  curvature the blunt nose had, and X 2.0–2.5 gained 78 N of suction. My expectation counted the
  first and not the second.
- **The floor lost 62 N, all on its upper faces.** Inference, not checked: revision D's blunt
  sidepod front stagnated the air on the floor's top ahead of it, which pushed the floor down;
  B1's ramp lets that air rise instead. The floor's lower faces did not move (−4 N).
- **The whole car's +52 N is the sum of +138 N on the body and −86 N elsewhere** (floor −62,
  rear wing −21). That is about the same as the noise threshold (54 N), so it is not evidence of
  a gain either way.
- **What follows:** B2 (a lower top, §4 rank 2) acts on the same crest suction that moved here,
  so B1's result says B2 will likely trade the same way. B3 (closing the slot between cell and
  sidepod, rank 3) is the next candidate that targets something B1 did not touch. Not built yet.
