"""Clean-room harness for blind declaration runs (blind declaration protocol v0.3).

Each run is a direct call to the model API. The run sees only the brief and the tools this package
defines: read one page of the paper's extracted text, and arithmetic with no file or network access.
No project notes, no memory, no files. Every request, response, tool call and tool result is logged,
and the audit, the scorer and the report read only those logs and the committed pre-registration.
"""
