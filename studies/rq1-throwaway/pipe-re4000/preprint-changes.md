# What changes in the preprint and the talk (Dec 22, 2026)

Proposed wording only. Nothing in the Google Doc was edited. Numbers are the 2013 rule with declarations as written, with the corrected edge beside them. Figure numbers are the draft's as of Dec 22, 5:25 PM UTC.

## Preprint draft tab

**1. Section 3a, "The examples as checks of the conditions", Pipe.**
Now: "Pipe: predict a tie at 145 cases and a win with plenty. At 145 cases the route's pieces are short of bound cases (condition 2). From 435 cases it wins: 57% against 100%, then 63% at 580 and 870."
Proposed: "Pipe: predict a tie at 145 cases and a win with plenty. At 145 cases the route's pieces are short of bound cases (condition 2). With the edges the blind runs declared, it wins at 870 cases: 81% against 100%. At 435 and 580 the medians tie, though 39% and 55% of re-cuts already save runs. The runs put the end of transition at Re 10,000, and the truth ends it at 4,000, so one declared band mixes a region that misses the tolerance with one that meets it (condition 3). Moving that edge to 4,000 brings the win back from 435 cases: 70%, then 66% at 580 and 70% at 870."

**2. Section 4, prompt.**
Now: "sphere 42% and pipe 57% against 100% at 435 cases"
Proposed: "sphere 42% against 100% at 435 cases; pipe 81% against 100% at 870 cases as declared, and 70% at 435 with the declared edge moved to 4,000"
Also "Hand fixes in the blind rounds: sphere 0, airfoil 5, pipe 1" stays. Add: "The corrected pipe edge is one more fix per run, reported separately."

**3. Section 4, Pipe bullet.**
Now: "Pipe: a regime switch (laminar to turbulent at Re 2,300) plus a hidden wall condition that matters in only one regime. Steps 2 and 5 name them."
Proposed: "Pipe: a regime change (transition from laminar starts at Re 2,300 and ends at 4,000) plus a hidden wall condition that matters mostly in laminar flow. Steps 2 and 5 name them. The regime edge is what saves solver runs here. Naming the wall condition explains the 27 missed errors but saves little."

**4. Section 4, "All three have cheap, trusted truth".**
Now: "textbook laminar values and Gnielinski for the pipe"
Proposed: "textbook laminar values and Gnielinski (2013) for the pipe"

**5. Figure 4 (worked examples), pipe panel.**
Bars go from 100, 100, 57, 63, 63 to 100, 100, 100, 100, 81. The sphere and airfoil panels do not change. A drop-in version is `worked-examples-proposed.png`.

**6. Figure 4, caption.**
Now: "Sphere and pipe first show median savings at 435 cases (42% and 57%, respectively, versus 100% for the table), though fill-in already saves pipe solver calls in 1,033 of 2,500 re-cuts at 290 cases."
Proposed: "The sphere first shows median savings at 435 cases (42% versus 100% for the table) and the pipe at 870 (81% versus 100%). Fill-in already saves pipe solver calls in 987 of 2,500 re-cuts at 435 cases and 1,383 at 580."

**7. A new sentence is needed on the plain tree.** The draft does not report CART on the pipe.
Proposed, section 4: "On the pipe a plain decision tree on Re and Pr does better than our router: 63% at 435 cases, against 100% as declared and 70% with the edge corrected. It finds the edge from the errors. It carries no guarantee against the table."

**8. References, Gnielinski (2013).** Keep "Unchecked" until the paper is opened. The endpoint and formula were confirmed in two open papers that cite it.

**No change:** the 57 missed errors, section 1, section 3, the never-worse proofs and Figure 3, both car studies.

## Extended abstract (talk outline) tab

**9. Section 3 table, pipe row.** "worst +34% (Re 2,045, Pr 7)" becomes "worst +41% (Re 2,045, Pr 7)". "routes split at the declared Re 2,300 edge" becomes "routes split at the declared regime edges, Re 2,300 and the end of transition".

**10. Figure 3 there** (truth against surrogate): the pipe panel becomes `surrogate/gnielinski-2013/heat/heat.png`.

**11. Number card.** "27 of 27 laminar, +34%" becomes "27 of 27 laminar, +41%".

**12. Section 4, "Held-back cases set the cost".**
Now: "The pipe sends 62% to 66% to the full calculation with plenty of cases and 100% at 145"
Proposed: "The pipe sends 75% to 90% to the full calculation with plenty of cases (61% to 70% with the declared edge at 4,000) and 100% at 145". These are the same v0.5 rule that paragraph uses.

**No change:** the v0.5 results table's pipe row (100%, 100%, 100% at 145 cases).

## Summary tabs that would go stale if this merges

"GH: Pipe note", "GH: summary.json (Table 1)" and "GH: Worked examples overview" quote the 10,000 rule and +34%.
