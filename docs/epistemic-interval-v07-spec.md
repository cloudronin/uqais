# Fixed unknowns in routing · v0.7 design

[Protocol](protocols/uqais-v0.7.md) · [frozen experiment](../studies/interval-v07/plan.md)

Roy & Oberkampf (2011), [§§4.2 and 4.4](https://doi.org/10.1016/j.cma.2011.03.016)
motivate separating epistemic limits from aleatory variation. A mixture can hide
failure on a low-weight fixed condition. A favorable cell average cannot cure this.
The proposal's PhysMAP x/D 10 and 25 illustration remains untested here.
No novelty is claimed for bounds, interval methods or fallback.

The new uqais.interval sidecar leaves UoFA 0.22.0 resolution intact. Native schema
integration is deferred. Declare every material coordinate. Axis order fixes cell IDs.
For numeric closed boxes bisect_right gives both extreme indices, hence all
intermediate indices by monotonicity. Take their Cartesian product, conservatively
ignoring dependence. For points use point_cell with the legacy scalar callback
after domain checks. A routing result alone never authorizes use. For unresolved
guards, uncertain cuts, mixed sources or derived groups pass unsupported names
to route. This implementation defers all such nonpoint cases, including U D / nu
when nu spans zero. Only precomputed certified enclosures could replace them.
No continuous proof evaluator or arbitrary tree traversal is implemented.

For an exhaustive finite declaration call finite with independent draws within
each state, one fixed route per state. Include every candidate and state in the
Bonferroni family. Wilks order statistics require iid errors from the declared
conditional population. Shared draws across candidates need no independence
for the union bound. A nonempty reason means defer. Finite support must be
attested by the caller, never inferred from samples. Continuous boxes always
defer even with favorable grid checks. Future extensions would need an extremum
argument or certified envelope, including model and reference over the full box.
Regression gates require exact point replay and no false robust fixture acceptance.
