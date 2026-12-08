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
**measured** by this CFD (revision D, h05d, fields averaged over the last 1000 of 3000
iterations) unless marked. Not a claim about any real car.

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

## 2. Literature

Pending: a search is running (written up here when it returns). Ideas will be taken from it, not
numbers, unless a test case matches our body.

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
