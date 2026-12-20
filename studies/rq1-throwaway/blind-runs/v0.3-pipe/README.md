**Superseded, never run.** These files moved to protocol v0.4: see [../v0.4-rounds.md](../v0.4-rounds.md).

# Pipe round 1 under protocol v0.3: draft, not pre-registered

**Not ready to run.** This round waits on the review of the [airfoil round](../v0.3-airfoil/README.md). The owner chose to run the two one at a time so the airfoil result can change the protocol first, as the sphere's first attempt did. This round may move to a newer protocol version before it is locked.

`prereg.json` has no file hashes and there is no `brief.md` yet. To lock it after the airfoil review: apply any protocol changes, then

```
uqais-blind prepare studies/rq1-throwaway/blind-runs/v0.3-pipe
git add studies/rq1-throwaway/blind-runs/v0.3-pipe
git commit -m "Pre-register pipe round 1"
uqais-blind round studies/rq1-throwaway/blind-runs/v0.3-pipe \
  --paper ~/path/to/Roy-Oberkampf-2011-VVUQ-framework.pdf --dry-run
```

A held-condition variant, [v0.3-pipe-held](../v0.3-pipe-held/README.md), waits beside it.

## The owner fields

Drafted from the build record ([../../heat/note.md](../../heat/note.md)). The decision line is a labeled default guess, the owner's to change.

## Left out of the brief on purpose

- **Held conditions is blank.** Training used uniform wall heat flux, fully developed flow, a smooth tube and constant properties. Each of those names a scoring item (1 to 3, 5) or points at one. The sphere brief did give its held condition (air); this round is the harder test. Adding "Uniform wall heat flux" here would match the sphere's choice.
- **The correlations' names** (a laminar constant and Gnielinski 2013 with its transition blend). They point at items 5 and 7. Gnielinski's paper is never given to runs.
- "Fully developed" and "smooth", for the same reason.

## Files

Same layout as the airfoil round. Round id `PH1`. The key has eight items, self-written, the same limit as the sphere key.

## If the protocol changes after the airfoil round

The owner's call (Dec 20, 2026): if the airfoil round changes the protocol, the final version must run on all three examples before DrivAerML. So the sphere and the airfoil each get a rerun round under the final version, in new round folders with a fresh pre-registration, earlier rounds kept as they are, ready to run after this pipe round. If the protocol does not change, no reruns are needed.
