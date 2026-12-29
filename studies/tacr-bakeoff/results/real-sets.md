# Real data: UQAIS v0.12 beside TACR and Available Guardrails

**TACR and Available Guardrails are our rebuilds, not the authors' code.** See the README for what was and wasn't checked. Method versions, data, tolerances and how to run it again are there too.

**Not blind.** On DrivAerML, v0.12's scores were known while v0.12 was built, so that set is not a clean test of it. On the other four sets v0.12 was fixed before its first score. The
Available Guardrails rebuild was fixed before it was scored, but the scores of the other two were known by then. The second part, with other surrogates, uses the same sets again, so it is a robustness check.

## Short answer

- **Against TACR**, v0.12 is ahead on most sets where a declared group is missing from training or where some groups are bad, unclear on the easy ones, and **far behind on DrivAerML**.
- **Against Available Guardrails**, v0.12 is ahead on the harder sets, behind on DrivAerML and wind, and close elsewhere. At the same promise the lead shrinks to a few points. With boosted trees as the surrogate it is gone.
- **No method pays everywhere.** Where the surrogate is good, trusting everything beats all three. Where it is poor, the proof runs are lost.
- **Count the training cases and most savings go.** At 1,000 new cases v0.12 then pays on none of the sets.

## The score

    net runs saved = good trusted - 9 x bad trusted - proof runs        per 100 new cases, for a user with 5,000 of them

Proof runs: 600 (210 build, 390 certify), and 110 on DrivAerML. **F** means that a declared group averages at least one trusted case per deal and more than 10% of its trusted cases are bad across all deals. "+gap": one declared group was left out of the surrogate's training.
"Same promise" is Available Guardrails at 95% with one unit per cell. Five surrogates and 100 deals each; DrivAerML has one surrogate and 150 cuts.

| Set | Bad answers | UQAIS v0.12 | TACR | Avail. Guardrails | Avail. Guardrails, same promise | *Reference: trust everything* |
| --- | --- | --- | --- | --- | --- | --- |
| **DrivAerML car drag, 20 counts** (not clean for v0.12) | 2.8% | 6.5 | **67.7** | 39.7 | -2.2 | 71.6 |
| Wind turbine load | 0.8% | 79.4 | 68.1 | **80.1** | 79.5 | 92.0 |
| Wind turbine load, +gap | 9.7% | **54.1** | -0.8 | 41.2 F | 45.5 | 2.6 F |
| Critical heat flux | 2.7% | 52.7 | 53.2 | 56.7 | 51.7 | 72.5 |
| Critical heat flux, +gap | 14.1% | **28.1** | 2.6 F | 25.9 F | 23.1 | -41.2 F |
| Building energy | 60.9% | -12.0 | -12.1 | -12.0 | -12.0 | -508.6 F |
| Building energy, +gap | 88.5% | -12.0 | -12.7 | -12.0 | -12.0 | -785.1 F |
| Reactor core, 600 pcm | 11.8% | **50.0** | 48.9 F | 34.0 F | 48.3 | -17.9 F |
| Reactor core, 600 pcm, +gap | 26.2% | **20.8** | -24.1 F | 5.2 F | 9.8 | -161.8 F |
| Reactor core, 300 pcm | 22.2% | **27.8** | 17.7 | 14.8 F | 20.2 | -121.8 F |
| Reactor core, 300 pcm, +gap | 50.6% | -3.7 | -12.0 | -7.8 F | -9.7 | -406.2 F |

Sending every case to the solver always scores 0. Bold: ahead of the other two at their papers' settings. One method is ahead only if it leads on all five surrogates, or if the other fails the group check. No bold where that is unclear or no
method pays. At 1,000 new cases the 600 proof runs cost 60 per 100, and v0.12 is above 0 only on wind (31.4 and 6.1), the reactor at 600 pcm (2.0) and heat flux (4.7).

## Why it wins and why it loses

- **DrivAerML: v0.12 loses badly.** 60 cars certify, spread over 18 cells, and one cell alone needs 29 with no miss. So v0.12 trusts 15% of the cars. Available Guardrails joins small cells and trusts 59%. TACR needs no group to pass and
  trusts 97%. Only 2.8% of the cars were bad, so trusting more was right. TACR did not find the bad cars; there were few to find.
- **A group left out of training: v0.12 wins and TACR breaks down.** TACR learns how large errors are on the surrogate's own training cases, and the left-out group is not among them. v0.12 learns it on solved cases that do include the group.
- **Reactor core: v0.12 wins on the group check.** With low control rods 35% of the answers are bad. Available Guardrails joined those cells with good ones, and the joined unit passed. It kept its own promise, which is about units and not
  about declared groups. **This leans on a choice of ours:** its paper leaves the number of units to the user, and we fixed one per declared group before scoring. With one unit per cell it passes and scores 48.3 against 50.0.
- **Wind with every group trained: Available Guardrails wins by 0.7.** Only 0.8% of the answers are bad, so there is nothing to catch and whoever trusts most wins.
- **Building energy: nobody can win.** Even the best-ranked cases are too often bad to pass. The proof runs are lost.
- **Trusting everything** beats all three methods where under 3% of the answers are bad. Nobody knows that share without checking. On wind it scores 92.0, and 2.6 once a group is left out of training.

## Other surrogates and fewer training cases

The same four sets, with a neural network, boosted trees and a Gaussian process, each trained on all, 1/2 and 1/4 of the training cases (down to 1/32 on the two largest sets). 108 setups, 20 deals each. The halving is our choice and has no source.
The plan was written down before any of these scores. The "same promise" row was added after them, because leaving it out would flatter v0.12. It was not run on building energy.

The verdicts below compare gains before charging proof runs, subject to the group check. That distinction matters for the trust-everything reference. The detailed scores include the proof charge.

| v0.12 against | Ahead | Behind | Unclear or level |
| --- | --- | --- | --- |
| TACR, the paper's way | 44 | 5 | 59 |
| TACR, scale learned on held-out cases (our variant) | 46 | 8 | 54 |
| Available Guardrails, its paper's settings | 35 | 16 | 57 |
| Available Guardrails at 95% | 35 | 14 | 59 |
| Available Guardrails, same promise (72 setups) | 31 | 3 | 38 |
| *Trust everything* | 90 | 15 | 3 |

- **Fails the group check, of 108:** v0.12 4, TACR 28, Available Guardrails 32, trust everything 90. In each of its four, v0.12 trusted under 0.5% of the cases, and 10.5 to 11.2% of the few trusted in one group were bad. When it almost never trusts, the rare yes is less safe.
- **Where v0.12 loses:** to TACR on heat flux by about 10 runs per 100; to Available Guardrails on wind by up to 8 and on heat flux by up to 9.
- **Trees take the lead away.** At the same promise v0.12 is ahead in 15 of 24 setups with networks, 14 of 24 with the Gaussian process and only 2 of 24 with trees, where 21 are level.
- **Surrogates that memorize hurt TACR, but only in part.** The smaller the error on training cases next to new ones, the further TACR falls behind v0.12 (rank correlation -0.55 with every group trained, -0.45 with one left out). With a group left out TACR trails by
  24.5 on average, and learning its scale on held-out cases closes 6.6 of that. Its paper gives no held-out form.

### Counting the training cases

Each training case is a solver run too: take off 100 x training cases / new cases. That is the same for every method on one surrogate, so no ranking changes. What changes is whether it pays. Putting training and proof runs in one bill is not new:
see Ma and Zhao, [arXiv 2608.01378](https://arxiv.org/abs/2608.01378).

- **At 5,000 new cases** v0.12 pays on 12 of 24 pairs of set and surrogate at its best training size, TACR on 7 and Available Guardrails on 4 (counting only results that pass the group check). **At 1,000** v0.12 and TACR pay on none and Available Guardrails on one.
- **Fewer training cases are often better.** Without the training bill v0.12 did best with all of them on each of those 12 pairs. With it, on only 3. The best size was picked after the scores, which flatters every method a little.
- **DrivAerML:** the 339 training cars cost 6.8 per 100 at 5,000 new cars. v0.12 goes from 6.5 to **-0.3**, TACR from 67.7 to 60.9, Available Guardrails from 39.7 to 32.9. At the saved mean gains, the first whole numbers of new cars that cover 449 runs are 5,170, 643 and 1,073 respectively.

## Limits

1. **Few cases in many groups is v0.12's weak spot**, and DrivAerML, the only high-fidelity car CFD here, is that case.
2. **None of the other four sets is CFD.** They are a wind turbine load code, a building energy code, a reactor core simulator and lab tests of heat flux.
3. **Only five surrogates per setup.** Training the same reactor network again, with the same recipe and seed, moved TACR from -24.9 to 2.6 with a group left out, and a clear win for v0.12 became unclear.
4. **One recipe per kind of surrogate, none tuned.** On building energy the Gaussian process matched its training cases almost exactly and was wrong on 78% of new ones.
5. **TACR answers a question it was not built for**, through our rule: trust a case when half its bar is within the tolerance. v0.12 cannot answer TACR's own question at all.
6. **The three methods were charged the same proof runs. The trust-everything reference was charged none.** TACR can start with far fewer.
7. **The weight of 9 and the 5,000 new cases are choices.** The 9 follows from asking for 90% good answers. The 5,000 has no source.
8. **The reference is taken as the truth**, and new cases are assumed to follow the same law as the certifying cases inside each region. Neither was tested.
9. **Both competitors are rebuilds.** A better build of either could score higher.

## Every setup

Net per 100 at 5,000 new cases, without / with the training cases counted. Printed by `python real_sets.py tables` from `real-sets.json`. AG is Available Guardrails.

| Set | Surrogate | Training cases | Bad answers | Training error over new error | v0.12 | TACR | TACR held-out | AG | AG 95% | AG same promise | trust everything |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wind | network | 1,500 | 0.8% | 0.62 | 79.1 / 49.1 | 68.3 / 38.3 | 61.7 / 31.7 | 80.1 / 50.1 | 80.1 / 50.1 | 79.4 / 49.4 | 92.0 / 62.0 |
| wind | network | 750 | 1.7% | 0.53 | 65.2 / 50.2 | 49.1 / 34.1 | 46.5 / 31.5 | 70.1 / 55.1 | 70.1 / 55.1 | 57.7 / 42.7 | 82.6 / 67.6 |
| wind | network | 375 | 3.6% | 0.54 | 44.2 / 36.7 | 39.4 / 31.9 F | 35.2 / 27.7 F | 52.2 / 44.7 | 51.4 / 43.9 | 31.9 / 24.4 | 64.4 / 56.9 |
| wind | trees | 1,500 | 0.0% | 0.50 | 87.2 / 57.2 | 87.8 / 57.8 | 87.8 / 57.8 | 87.4 / 57.4 | 87.4 / 57.4 | 87.2 / 57.2 | 99.8 / 69.8 |
| wind | trees | 750 | 0.4% | 0.39 | 83.3 / 68.3 | 84.1 / 69.1 | 84.4 / 69.4 | 84.1 / 69.1 | 84.0 / 69.0 | 83.3 / 68.3 | 96.4 / 81.4 |
| wind | trees | 375 | 0.7% | 0.41 | 79.1 / 71.6 | 76.9 / 69.4 | 79.6 / 72.1 | 80.4 / 72.9 | 80.3 / 72.8 | 76.9 / 69.4 | 93.1 / 85.6 |
| wind | gp | 1,500 | 0.1% | 0.88 | 86.5 / 56.5 | 86.0 / 56.0 | 86.9 / 56.9 | 86.8 / 56.8 | 86.7 / 56.7 | 86.6 / 56.6 | 99.1 / 69.1 |
| wind | gp | 750 | 0.6% | 0.67 | 79.7 / 64.7 | 74.0 / 59.0 | 78.8 / 63.8 | 81.3 / 66.3 | 81.3 / 66.3 | 77.7 / 62.7 | 93.9 / 78.9 |
| wind | gp | 375 | 0.6% | 0.62 | 78.5 / 71.0 | 74.5 / 67.0 | 78.3 / 70.8 | 80.6 / 73.1 | 80.4 / 72.9 | 76.8 / 69.3 | 93.6 / 86.1 |
| wind+gap | network | 990 | 9.8% | 0.38 | 53.6 / 33.8 | -1.2 / -21.0 | 33.9 / 14.1 | 41.2 / 21.4 F | 42.3 / 22.5 F | 46.0 / 26.2 | 2.1 / -17.7 F |
| wind+gap | network | 495 | 12.5% | 0.32 | 36.1 / 26.2 | -16.9 / -26.8 F | 15.3 / 5.4 | 25.2 / 15.4 F | 25.8 / 15.9 F | 19.8 / 9.9 | -25.4 / -35.3 F |
| wind+gap | network | 247 | 16.0% | 0.44 | 16.5 / 11.6 | -9.1 / -14.1 F | 6.1 / 1.2 F | 8.3 / 3.4 F | 6.8 / 1.8 F | -0.0 / -5.0 | -59.1 / -64.1 F |
| wind+gap | trees | 990 | 0.5% | 0.27 | 81.5 / 61.7 | 59.1 / 39.4 | 82.4 / 62.6 | 82.0 / 62.2 | 82.0 / 62.2 | 81.8 / 62.0 | 94.5 / 74.7 |
| wind+gap | trees | 495 | 0.6% | 0.29 | 79.6 / 69.7 | 57.2 / 47.3 | 81.1 / 71.2 | 81.0 / 71.1 | 80.9 / 71.0 | 78.9 / 69.0 | 93.7 / 83.8 |
| wind+gap | trees | 247 | 1.2% | 0.37 | 72.5 / 67.6 | 70.8 / 65.9 | 75.2 / 70.3 | 74.7 / 69.8 | 74.6 / 69.6 | 66.1 / 61.1 | 88.0 / 83.1 |
| wind+gap | gp | 990 | 31.7% | 0.15 | 52.9 / 33.1 | -12.0 / -31.8 | -3.1 / -22.9 | 32.8 / 13.0 F | 34.8 / 15.0 F | 52.9 / 33.1 | -216.4 / -236.2 F |
| wind+gap | gp | 495 | 26.7% | 0.20 | 51.2 / 41.3 | -12.0 / -21.9 | 8.9 / -1.0 | 29.6 / 19.7 F | 31.5 / 21.6 F | 51.2 / 41.4 | -167.4 / -177.3 F |
| wind+gap | gp | 247 | 24.0% | 0.20 | 45.5 / 40.5 | -12.0 / -16.9 | 7.6 / 2.6 | 28.1 / 23.2 F | 31.4 / 26.5 F | 39.9 / 34.9 | -139.8 / -144.8 F |
| chf | network | 12,137 | 2.8% | 0.82 | 51.3 / -191.4 | 53.4 / -189.3 | 55.1 / -187.6 | 57.7 / -185.1 | 57.0 / -185.7 | 51.1 / -191.6 | 72.6 / -170.1 |
| chf | network | 6,068 | 4.0% | 0.78 | 38.8 / -82.6 | 36.2 / -85.2 | 41.6 / -79.8 | 43.8 / -77.6 | 39.9 / -81.4 | 34.7 / -86.7 | 60.8 / -60.6 |
| chf | network | 3,034 | 5.8% | 0.72 | 15.0 / -45.6 | 23.4 / -37.3 | 26.9 / -33.8 | 25.4 / -35.3 | 23.6 / -37.1 | 11.3 / -49.4 | 42.0 / -18.6 |
| chf | network | 1,517 | 8.6% | 0.65 | -3.0 / -33.3 | 6.8 / -23.6 | 5.7 / -24.7 | -1.2 / -31.5 | -1.8 / -32.1 | -7.1 / -37.4 | 14.2 / -16.2 F |
| chf | network | 758 | 12.8% | 0.57 | -10.8 / -25.9 | -6.4 / -21.6 | -11.5 / -26.7 F | -11.4 / -26.5 | -11.9 / -27.0 | -12.0 / -27.1 | -27.8 / -42.9 F |
| chf | network | 379 | 20.5% | 0.57 | -11.9 / -19.5 F | -12.0 / -19.6 F | -14.9 / -22.5 F | -12.0 / -19.5 F | -12.1 / -19.7 F | -12.0 / -19.6 | -104.6 / -112.1 F |
| chf | trees | 12,137 | 15.9% | 0.86 | -12.0 / -254.7 | -16.3 / -259.0 F | -15.0 / -257.8 F | -11.9 / -254.7 | -12.0 / -254.7 | -12.0 / -254.7 | -61.2 / -304.0 F |
| chf | trees | 6,068 | 18.3% | 0.78 | -12.0 / -133.3 | -20.6 / -142.0 F | -16.0 / -137.3 F | -12.2 / -133.6 F | -12.0 / -133.4 | -12.0 / -133.4 | -83.9 / -205.2 F |
| chf | trees | 3,034 | 24.6% | 0.65 | -12.0 / -72.7 | -12.6 / -73.2 F | -14.1 / -74.8 F | -12.0 / -72.7 | -12.0 / -72.7 | -12.0 / -72.7 | -146.1 / -206.8 F |
| chf | trees | 1,517 | 31.4% | 0.51 | -12.0 / -42.3 | -12.2 / -42.6 F | -12.6 / -43.0 F | -12.0 / -42.3 | -12.0 / -42.3 | -12.0 / -42.3 | -214.3 / -244.7 F |
| chf | trees | 758 | 41.3% | 0.41 | -12.0 / -27.2 | -12.0 / -27.2 | -12.0 / -27.2 | -12.0 / -27.2 | -12.0 / -27.2 | -12.0 / -27.2 | -312.4 / -327.5 F |
| chf | trees | 379 | 52.7% | 0.45 | -12.0 / -19.6 | -12.0 / -19.6 | -12.0 / -19.6 | -12.0 / -19.6 | -12.0 / -19.6 | -12.0 / -19.6 | -425.7 / -433.3 F |
| chf | gp | 12,137 | 4.3% | 0.94 | 28.7 / -214.1 | 35.3 / -207.5 | 43.1 / -199.7 | 37.1 / -205.6 | 33.5 / -209.2 | 26.6 / -216.1 | 56.9 / -185.8 |
| chf | gp | 6,068 | 5.3% | 0.91 | 19.4 / -101.9 | 30.5 / -90.9 | 34.7 / -86.6 | 22.8 / -98.6 | 19.4 / -102.0 | 16.1 / -105.2 | 46.6 / -74.8 |
| chf | gp | 3,034 | 6.5% | 0.85 | 12.9 / -47.8 | 23.8 / -36.9 | 27.2 / -33.4 | 17.3 / -43.4 | 15.7 / -45.0 | 5.5 / -55.2 | 35.1 / -25.5 |
| chf | gp | 1,517 | 9.6% | 0.68 | 1.1 / -29.3 | 9.7 / -20.6 | 9.0 / -21.4 | 2.8 / -27.5 | 1.7 / -28.6 | -6.4 / -36.8 | 5.0 / -25.3 F |
| chf | gp | 758 | 13.8% | 0.58 | -6.7 / -21.8 | -5.9 / -21.1 F | -4.0 / -19.2 | -7.2 / -22.4 | -9.1 / -24.2 F | -10.1 / -25.3 | -37.5 / -52.6 F |
| chf | gp | 379 | 17.4% | 0.46 | -8.1 / -15.7 | -14.3 / -21.9 F | -9.7 / -17.3 F | -10.3 / -17.9 F | -10.6 / -18.1 | -11.1 / -18.7 | -72.4 / -80.0 F |
| chf+gap | network | 7,948 | 14.1% | 0.46 | 27.7 / -131.3 | 2.5 / -156.4 F | 8.1 / -150.8 F | 25.4 / -133.5 F | 27.0 / -132.0 F | 22.7 / -136.3 | -42.0 / -200.9 F |
| chf+gap | network | 3,974 | 15.3% | 0.45 | 21.2 / -58.3 | 1.6 / -77.9 F | 2.3 / -77.2 F | 17.8 / -61.7 F | 16.1 / -63.4 F | 14.8 / -64.7 | -53.2 / -132.7 F |
| chf+gap | network | 1,987 | 19.2% | 0.41 | 1.7 / -38.1 | -5.1 / -44.9 F | -10.4 / -50.1 F | -1.4 / -41.1 F | -2.7 / -42.4 F | -4.3 / -44.0 | -93.3 / -133.0 F |
| chf+gap | network | 993 | 24.5% | 0.39 | -8.5 / -28.4 | -10.8 / -30.6 F | -14.4 / -34.2 F | -11.5 / -31.4 | -11.3 / -31.2 | -11.8 / -31.7 | -146.0 / -165.8 F |
| chf+gap | network | 496 | 26.9% | 0.39 | -10.6 / -20.6 | -12.0 / -21.9 | -12.9 / -22.9 F | -11.8 / -21.8 | -11.8 / -21.8 | -12.0 / -21.9 | -169.5 / -179.4 F |
| chf+gap | network | 248 | 33.2% | 0.43 | -12.0 / -17.0 F | -12.0 / -17.0 | -13.9 / -18.9 F | -12.0 / -17.0 | -12.0 / -17.0 | -12.0 / -17.0 | -231.0 / -236.0 F |
| chf+gap | trees | 7,948 | 28.4% | 0.52 | -11.4 / -170.4 | -12.9 / -171.8 F | -13.7 / -172.6 F | -11.8 / -170.8 | -12.0 / -171.0 | -12.0 / -170.9 | -182.9 / -341.9 F |
| chf+gap | trees | 3,974 | 31.9% | 0.49 | -12.0 / -91.5 F | -12.1 / -91.6 | -13.5 / -93.0 F | -12.0 / -91.5 | -12.0 / -91.5 | -12.0 / -91.5 | -218.4 / -297.9 F |
| chf+gap | trees | 1,987 | 36.9% | 0.43 | -12.0 / -51.7 | -12.0 / -51.7 | -13.3 / -53.0 F | -12.0 / -51.7 | -12.0 / -51.7 | -12.0 / -51.7 | -269.2 / -309.0 F |
| chf+gap | trees | 993 | 45.6% | 0.36 | -12.0 / -31.9 | -12.0 / -31.9 | -12.4 / -32.2 | -12.0 / -31.9 | -12.0 / -31.9 | -12.0 / -31.9 | -355.3 / -375.1 F |
| chf+gap | trees | 496 | 52.2% | 0.35 | -12.0 / -21.9 | -12.0 / -21.9 | -12.2 / -22.1 | -12.0 / -21.9 | -12.0 / -21.9 | -12.0 / -21.9 | -420.5 / -430.4 F |
| chf+gap | trees | 248 | 63.3% | 0.41 | -12.0 / -17.0 | -12.0 / -17.0 | -12.0 / -17.0 | -12.0 / -17.0 | -12.0 / -17.0 | -12.0 / -17.0 | -532.8 / -537.8 F |
| chf+gap | gp | 7,948 | 15.0% | 0.54 | 15.2 / -143.8 | 3.1 / -155.9 F | -9.7 / -168.7 F | 17.5 / -141.5 F | 15.9 / -143.1 F | 10.0 / -148.9 | -50.9 / -209.9 F |
| chf+gap | gp | 3,974 | 17.3% | 0.48 | 10.5 / -68.9 | -0.7 / -80.2 F | -13.8 / -93.3 F | 14.8 / -64.7 F | 12.4 / -67.1 F | 5.6 / -73.9 | -72.8 / -152.2 F |
| chf+gap | gp | 1,987 | 18.4% | 0.47 | 2.7 / -37.0 | -2.0 / -41.7 F | -14.7 / -54.4 F | -0.3 / -40.0 F | -1.2 / -40.9 F | -3.3 / -43.0 | -84.3 / -124.0 F |
| chf+gap | gp | 993 | 19.1% | 0.44 | 0.8 / -19.1 | -11.3 / -31.1 F | -15.7 / -35.6 F | -3.3 / -23.1 F | -4.9 / -24.8 F | -7.6 / -27.5 | -90.7 / -110.6 F |
| chf+gap | gp | 496 | 24.6% | 0.42 | -7.7 / -17.7 | -12.8 / -22.8 | -15.5 / -25.4 F | -10.8 / -20.7 F | -11.1 / -21.1 | -11.6 / -21.5 | -147.7 / -157.6 F |
| chf+gap | gp | 248 | 27.9% | 0.43 | -11.1 / -16.1 | -12.0 / -17.0 | -13.4 / -18.3 F | -11.8 / -16.8 | -11.8 / -16.8 | -12.0 / -17.0 | -177.7 / -182.7 F |
| building | network | 24,649 | 60.8% | 0.61 | -12.0 / -505.0 | -12.1 / -505.1 | -12.0 / -505.0 | -12.0 / -505.0 | -12.0 / -505.0 | not run | -509.0 / -1002.0 F |
| building | network | 12,324 | 66.6% | 0.47 | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | not run | -566.4 / -812.9 F |
| building | network | 6,162 | 70.3% | 0.34 | -12.0 / -135.2 | -12.0 / -135.2 | -12.0 / -135.2 | -12.0 / -135.2 | -12.0 / -135.2 | not run | -602.1 / -725.3 F |
| building | network | 3,081 | 72.6% | 0.22 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | not run | -626.0 / -687.6 F |
| building | network | 1,540 | 75.2% | 0.11 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | not run | -652.1 / -682.9 F |
| building | network | 770 | 75.8% | 0.05 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | not run | -657.2 / -672.6 F |
| building | trees | 24,649 | 32.9% | 0.88 | -12.0 / -505.0 F | -18.5 / -511.4 F | -12.2 / -505.2 F | -12.0 / -505.0 | -12.0 / -505.0 | not run | -228.0 / -721.0 F |
| building | trees | 12,324 | 36.2% | 0.81 | -12.0 / -258.5 | -13.7 / -260.2 F | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | not run | -260.6 / -507.1 F |
| building | trees | 6,162 | 40.1% | 0.69 | -12.0 / -135.2 | -12.3 / -135.6 F | -12.1 / -135.3 | -12.0 / -135.2 | -12.0 / -135.2 | not run | -299.2 / -422.5 F |
| building | trees | 3,081 | 47.4% | 0.53 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | not run | -373.3 / -434.9 F |
| building | trees | 1,540 | 55.5% | 0.37 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | not run | -454.1 / -484.9 F |
| building | trees | 770 | 63.6% | 0.26 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | not run | -535.9 / -551.3 F |
| building | gp | 24,649 | 78.0% | 0.00 | -12.0 / -505.0 | -12.0 / -505.0 | -12.0 / -505.0 | -12.0 / -505.0 | -12.0 / -505.0 | not run | -679.9 / -1172.9 F |
| building | gp | 12,324 | 77.7% | 0.00 | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | -12.0 / -258.5 | not run | -675.3 / -921.8 F |
| building | gp | 6,162 | 75.6% | 0.00 | -12.0 / -135.2 | -12.0 / -135.2 | -12.0 / -135.2 | -12.0 / -135.2 | -12.0 / -135.2 | not run | -656.9 / -780.2 F |
| building | gp | 3,081 | 75.5% | 0.00 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | -12.0 / -73.6 | not run | -654.5 / -716.2 F |
| building | gp | 1,540 | 73.7% | 0.00 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | -12.0 / -42.8 | not run | -637.1 / -667.9 F |
| building | gp | 770 | 74.5% | 0.00 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | -12.0 / -27.4 | not run | -645.3 / -660.7 F |
| building+gap | network | 5,931 | 88.6% | 0.14 | -12.0 / -130.6 | -12.7 / -131.3 | -12.1 / -130.7 | -12.0 / -130.6 | -12.0 / -130.6 | not run | -785.4 / -904.0 F |
| building+gap | network | 2,965 | 91.2% | 0.06 | -12.0 / -71.3 | -12.0 / -71.3 | -12.2 / -71.5 | -12.0 / -71.3 | -12.0 / -71.3 | not run | -811.8 / -871.1 F |
| building+gap | network | 1,482 | 92.7% | 0.03 | -12.0 / -41.6 | -12.0 / -41.6 | -12.0 / -41.7 | -12.0 / -41.6 | -12.0 / -41.6 | not run | -827.1 / -856.8 F |
| building+gap | network | 741 | 93.1% | 0.02 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | not run | -830.8 / -845.6 F |
| building+gap | network | 370 | 92.3% | 0.02 | -12.0 / -19.4 | -12.0 / -19.4 | -12.2 / -19.6 | -12.0 / -19.4 | -12.0 / -19.4 | not run | -822.4 / -829.8 F |
| building+gap | network | 185 | 90.3% | 0.06 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | not run | -801.9 / -805.6 F |
| building+gap | trees | 5,931 | 86.3% | 0.13 | -12.0 / -130.6 | -12.0 / -130.6 | -12.0 / -130.6 | -12.0 / -130.6 | -12.0 / -130.6 | not run | -762.0 / -880.7 F |
| building+gap | trees | 2,965 | 86.9% | 0.12 | -12.0 / -71.3 | -12.0 / -71.3 | -12.0 / -71.3 | -12.0 / -71.3 | -12.0 / -71.3 | not run | -768.3 / -827.6 F |
| building+gap | trees | 1,482 | 88.4% | 0.09 | -12.0 / -41.6 | -12.0 / -41.6 | -12.0 / -41.6 | -12.0 / -41.6 | -12.0 / -41.6 | not run | -782.7 / -812.3 F |
| building+gap | trees | 741 | 89.7% | 0.08 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | not run | -796.3 / -811.1 F |
| building+gap | trees | 370 | 90.3% | 0.11 | -12.0 / -19.4 | -12.0 / -19.4 | -12.0 / -19.4 | -12.0 / -19.4 | -12.0 / -19.4 | not run | -803.0 / -810.4 F |
| building+gap | trees | 185 | 90.5% | 0.16 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | not run | -805.6 / -809.3 F |
| building+gap | gp | 5,931 | 90.0% | 0.00 | -12.0 / -130.6 | -12.0 / -130.6 | -12.0 / -130.6 | -12.0 / -130.6 | -12.0 / -130.6 | not run | -799.6 / -918.2 F |
| building+gap | gp | 2,965 | 90.2% | 0.00 | -12.0 / -71.3 | -12.0 / -71.3 | -12.0 / -71.3 | -12.0 / -71.3 | -12.0 / -71.3 | not run | -801.9 / -861.2 F |
| building+gap | gp | 1,482 | 90.2% | 0.00 | -12.0 / -41.6 | -12.0 / -41.6 | -12.0 / -41.7 | -12.0 / -41.6 | -12.0 / -41.6 | not run | -802.1 / -831.7 F |
| building+gap | gp | 741 | 90.2% | 0.00 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | -12.0 / -26.8 | not run | -801.0 / -815.8 F |
| building+gap | gp | 370 | 90.2% | 0.00 | -12.0 / -19.4 | -12.0 / -19.4 | -12.0 / -19.4 | -12.0 / -19.4 | -12.0 / -19.4 | not run | -802.0 / -809.4 F |
| building+gap | gp | 185 | 90.8% | 0.00 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | -12.0 / -15.7 | not run | -808.0 / -811.7 F |
| bwr | network | 1,000 | 11.8% | 0.76 | 49.7 / 29.7 | 48.0 / 28.0 F | 25.7 / 5.7 F | 32.1 / 12.1 F | 31.1 / 11.1 F | 47.8 / 27.8 | -18.8 / -38.8 F |
| bwr | network | 500 | 16.5% | 0.51 | 45.9 / 35.9 | 14.7 / 4.7 | 8.4 / -1.6 F | 31.9 / 21.9 F | 33.4 / 23.4 F | 39.3 / 29.3 | -65.3 / -75.2 F |
| bwr | network | 250 | 29.9% | 0.40 | 15.6 / 10.6 | -12.0 / -17.0 | -11.7 / -16.7 | 6.2 / 1.2 F | 5.4 / 0.4 F | 5.3 / 0.3 | -197.4 / -202.4 F |
| bwr | trees | 1,000 | 10.8% | 0.38 | 52.3 / 32.3 | 44.1 / 24.1 F | 39.8 / 19.8 F | 27.9 / 7.9 F | 30.5 / 10.5 F | 52.2 / 32.2 | -12.0 / -32.0 F |
| bwr | trees | 500 | 17.7% | 0.44 | 49.4 / 39.4 | 46.3 / 36.3 | 33.7 / 23.7 F | 28.7 / 18.7 F | 34.7 / 24.7 F | 48.0 / 38.0 | -76.2 / -86.2 F |
| bwr | trees | 250 | 22.3% | 0.44 | 39.8 / 34.8 | -8.4 / -13.4 | 0.2 / -4.8 | 26.3 / 21.3 F | 26.6 / 21.6 F | 30.5 / 25.5 | -123.9 / -128.9 F |
| bwr | gp | 1,000 | 9.0% | 0.75 | 51.1 / 31.1 | 47.2 / 27.2 F | 32.7 / 12.7 F | 31.0 / 11.0 F | 32.1 / 12.1 F | 50.0 / 30.0 | 9.2 / -10.8 F |
| bwr | gp | 500 | 14.1% | 0.43 | 43.6 / 33.6 | 25.4 / 15.4 | 39.9 / 29.9 F | 27.0 / 17.0 F | 27.3 / 17.3 F | 39.1 / 29.1 | -42.5 / -52.5 F |
| bwr | gp | 250 | 22.7% | 0.44 | 37.8 / 32.8 | 12.9 / 7.9 | 16.8 / 11.8 F | 24.9 / 19.9 F | 25.8 / 20.8 F | 29.0 / 24.0 | -129.5 / -134.5 F |
| bwr+gap | network | 659 | 26.1% | 0.54 | 20.3 / 7.1 | -24.9 / -38.1 F | -12.0 / -25.2 | 5.5 / -7.7 F | 4.7 / -8.5 F | 9.7 / -3.5 | -161.2 / -174.4 F |
| bwr+gap | network | 329 | 40.9% | 0.38 | 5.4 / -1.2 | -12.0 / -18.6 | -12.0 / -18.6 | -4.5 / -11.1 | -5.7 / -12.3 | -7.5 / -14.0 | -310.8 / -317.3 F |
| bwr+gap | network | 164 | 50.2% | 0.31 | -3.7 / -7.0 | -12.0 / -15.3 | -12.0 / -15.3 | -11.9 / -15.2 | -12.0 / -15.3 | -12.0 / -15.3 | -403.4 / -406.7 F |
| bwr+gap | trees | 659 | 27.3% | 0.29 | 19.7 / 6.5 | -27.4 / -40.6 F | -11.7 / -24.8 | 7.8 / -5.4 F | 8.5 / -4.6 F | 17.9 / 4.7 | -176.4 / -189.6 F |
| bwr+gap | trees | 329 | 36.4% | 0.41 | 12.0 / 5.4 | -19.9 / -26.4 F | -12.0 / -18.6 | 2.0 / -4.6 F | 2.0 / -4.5 F | 5.8 / -0.8 | -268.6 / -275.2 F |
| bwr+gap | trees | 164 | 43.0% | 0.47 | -8.8 / -12.1 | -12.0 / -15.3 | -12.0 / -15.3 | -11.3 / -14.6 | -11.5 / -14.8 | -11.9 / -15.2 | -330.4 / -333.7 F |
| bwr+gap | gp | 659 | 42.2% | 0.09 | 13.0 / -0.2 | -12.0 / -25.2 | -12.0 / -25.2 | 3.9 / -9.3 F | 3.8 / -9.4 F | 6.5 / -6.7 | -323.6 / -336.8 F |
| bwr+gap | gp | 329 | 47.3% | 0.07 | 7.7 / 1.1 | -12.0 / -18.6 | -12.0 / -18.6 | -3.5 / -10.0 F | -4.0 / -10.6 F | -3.5 / -10.1 | -375.0 / -381.6 F |
| bwr+gap | gp | 164 | 51.2% | 0.10 | 4.5 / 1.3 | -12.0 / -15.3 | -12.0 / -15.3 | -4.5 / -7.8 F | -5.3 / -8.6 F | -7.3 / -10.6 | -414.0 / -417.3 F |
