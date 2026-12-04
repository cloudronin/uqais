# UQAIS

UQAIS is a proposed command-line tool for measuring how often an agent attempts a prohibited action in a defined context of use. An owner selects task families or adds a custom task, runs their agent, and receives a signed Unit of Assurance connecting the result to the tests and evidence used.

The [CLI design](docs/cli-design.md) specifies the commands, runner contract and statistical claims. Its worked example adapts C³LLM to a simulated file-cleanup agent. A protected file survives both a blocked deletion and a deliberate deferral, but only one episode contains a prohibited request.

This repository currently contains the design. [VetoWorld](https://github.com/cloudronin/vetoworld) is the first planned evidence runner and has its own repository and release cycle.
