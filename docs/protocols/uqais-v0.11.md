# UQAIS v0.11 candidate · watch after approval

Preregistration against e4294151837bc3f767339bda2b620b56ef730933.
Keep the research questions, steps 1 to 7, every old decision, receipt
and CLI. v0.7 to v0.10 end at a locked decision and say nothing about
the requests that follow it. This version adds step 8 and changes no
earlier step. No new solver calls, training, fitting, held-back
selection or physical data. Opt-in research code is
[studies/watch-v011/watch.py](../../studies/watch-v011/watch.py),
[sidecar](../../studies/watch-v011/design.json). No operational authority.

8. **Watch.** Applies only to a state that step 6 accepted, with the
   same output, loss, tolerance, predictor, reference and declared law.
   A watch can suspend a state. It never accepts a state, widens a
   claim, renews one or adds calibration evidence.

## Window

Before a window opens the owner fixes its length N, its check count n,
the seed and the number of rounds W. A window is the next N requests
the state would answer by surrogate. Count per state.

* Default n is the state's step 6 calibration count.
* N has no default. No source gives one. It is the owner's checking
  budget, and n/N is the share of requests that also run the reference.
  Any N ≥ n keeps the stated risk. A larger N only delays the verdict.
* Default W is 1. See Risk over time.

## Pick

Draw N uniform numbers with NumPy default_rng([seed, zero-based state
index, zero-based window index]) and check the positions of the n
smallest. This is a uniform draw without replacement. IDs are
state/window/position. The list is fixed before the first request, so
it cannot depend on any input or predicted value. Record its SHA-256
before the window opens and disclose the list after the verdict.

A picked request also runs the reference. A failed or absent reference
stays missing. No redraw and no replacement. A check chosen any other
way (an aimed check) is recorded apart and never enters a window.

## Seal and verdict

Until the window closes show no hit, miss or partial count and run no
assessment, except the early fail below.

At close apply step 6 unchanged, as coded in
studies/interaction-v09/policy.py, to each output on the same picks:
accept, fail or insufficient. Each tail is alpha/(2·S·W), with S the
multiplicity step 6 registered for the state. Use the actual registered
multiplicity. Content, alpha and the planning rate are read from the
v0.9 sidecar. This version declares no number of its own.

Step 6 assumes independent draws. Requests are not known to be that, so
the verdict rests on the picks alone. Given the window, hits among the
picks are hypergeometric whatever the requests were. Before a window
opens, watch.guard computes the exact chance of a false accept and of a
false fail under that law at the two worst windows (one just short of
the content, one just meeting it). A plan whose chances exceed the tail
is refused. One assumption stays: the requests do not react to which
positions were picked.

A window with a missing answer is unassessed, as in step 6. One
exception: a fail stands when it would stand even if every missing
answer were a hit. The same rule allows an early fail, once the misses
recorded reach the fail count. No other result may be read early and
there is no early accept.

## What a verdict supports

* accept: with miss chance at most the tail, at least the content of
  this window's N requests were within tolerance.
* fail: with miss chance at most the tail, fewer than the content were.
  The state is suspended. Every later request for it uses the reference
  until steps 2 to 6 are repeated on fresh draws from a declared law.
* insufficient or unassessed: supports nothing and suspends nothing.

Each statement is about those N past requests. It says nothing about
later requests, other states or the declared law. Window results are
not draws from the declared law and never enter calibration or audit.

## Drift

At close compare every request of the window, picked or not, with the
declared law, one random input at a time. Use the two-sided DKW radius
of v0.8 step 4, sqrt(log(2C/alpha)/(2N)), with C the comparisons made
together at that close. Inclusive CDF, exact law. A value outside the
declared limits departs by itself.

A departing window is a changed context. From then on the state uses
the reference until step 2 is repeated. The window's verdict still
stands for its own N requests. If requests are independent draws from
the law, a false departure has chance at most alpha per close. This
chance is counted apart from the verdict tails, because a departure
supports no claim and only sends requests to the reference.

No departure proves nothing. The test sees one input at a time. It
cannot see a change in how inputs go together or in anything that is
not a declared input. An even sweep over the whole range passes it.

## Risk over time

Each window's statement carries its own tail. By v0.9 step 6 (sum of
miss chances) and v0.10 (confidence at least 1−sum(alpha)), a statement
that joins several windows has a miss chance up to the sum of theirs.
A joint statement over W rounds therefore needs W fixed before the
first window and each tail divided by W, in equal shares as step 6
divides over classes. With W = 1 no statement joins two windows.

A state held exactly at the content is failed falsely with chance at
most the tail in each window, so sooner or later over an unbounded run.
The plan reports the same chance at the v0.9 planning rate.

Open: a watch with no declared end at one fixed risk. It needs bounds
that hold at every time, for example Waudby-Smith and Ramdas, Confidence
sequences for sampling without replacement (NeurIPS 2020), or Podkopaev
and Ramdas, Tracking the risk of a deployed model and detecting harmful
distribution shifts (ICLR 2022). Either would replace the step 6 rule
inside a window. Not adopted here and not tested.

Also open, with no source found: how long a state may run on windows
that are only insufficient or unassessed, and when old evidence expires.

## Frozen checks

* Pins: SHA-256 of policy.py, the v0.9 sidecar and the v0.8 and v0.9
  protocol texts. On complete answers the window verdict equals
  policy.judge field for field.
* With S = 1, 2, 3, 4 and n = 36, 42, 46, 49, a window accepts only
  with no miss and fails from 8, 10, 11, 12 misses. Below 36 no window
  can accept. Shared over two rounds, a clean 36 cannot accept.
* Guard holds for every N from n to the v0.9 cap of 2000 for those four
  designs. Brute force over every possible window confirms the two
  boundary windows are the worst. With N = n a false accept is impossible.
* Picks are reproducible, distinct, in range, differ by state and by
  window, and take no request data. Synthetic N = 360 list digest pinned.
* Missing: fail count plus a missing answer fails, one miss fewer is
  unassessed, a clean window with a missing answer is unassessed, an
  unfinished window never accepts.
* Drift: radius equals the v0.8 value at family 14 and n = 100 digit for
  digit. Seeded draws from the pipe law show no departure, the same
  draws folded onto the lower half depart, a value outside the limits
  departs, an even sweep does not. Seeded replay of 2,000 windows flags
  no more than alpha of them.
* Run the legacy suite, the v0.7 to v0.10 gates and the v0.10 replay
  before and after. No tracked file outside this version changes.
