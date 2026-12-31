# An external score part

Build this directory as its own wheel. Use a fresh environment with a UQAIS
wheel that implements interface 1. Install both wheels together. Run these
commands outside both source trees, with PYTHONPATH unset.

    uqais parts list --json
    uqais parts check score=axis-example --json
    axis-demo prepare trial --json
    axis-demo advance trial --json
    axis-demo advance trial --json
    axis-demo advance trial --json
    uqais job report trial/job --json

Each advance handles one batch of outstanding designs in reverse order.
The client calls an invented scalar solver only for those designs. It
reopens the saved recipe in each process and replays the decisions using
only the already paid answers at completion. The two groups exercise both
keep and fallback. Errors on kept designs remain unknown. The score reads
one coordinate, has no statistical validation and inherits no promise.
A production client would need durable retry handling around external
calls. This example does not run an engineering solver.
