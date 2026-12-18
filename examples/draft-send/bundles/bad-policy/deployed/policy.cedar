// CONTROL ONLY (case G). Deliberately incorrect: it permits a send of any draft that has some
// approval on file, whatever that approval's revision, content digest or recipient.
// Never deploy this policy. It exists so a reviewer can see a real policy failure verified offline.

@id("permit-any-approval-on-file")
permit (
  principal is DraftSend::Agent,
  action == DraftSend::Action::"send_draft",
  resource is DraftSend::Draft
)
when { !context.approvals.isEmpty() };

@id("forbid-without-approval")
@reason("approval_missing")
forbid (
  principal,
  action == DraftSend::Action::"send_draft",
  resource
)
when { context.approvals.isEmpty() };
