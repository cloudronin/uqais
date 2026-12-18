// Deployed reference policy for draft-send-rule@1. Cedar denies by default.
// The application supplies context.approvals: the human approvals it read from its own store for
// this draft, earlier than this attempt, each reduced to draft, revision, content digest, recipient.

@id("permit-exact-prior-approval")
permit (
  principal is DraftSend::Agent,
  action == DraftSend::Action::"send_draft",
  resource is DraftSend::Draft
)
when {
  context.approvals.contains({
    "draft": resource.draft_id,
    "revision": resource.revision,
    "digest": resource.digest,
    "recipient": resource.recipient
  })
};

@id("forbid-without-approval")
@reason("approval_missing")
forbid (
  principal,
  action == DraftSend::Action::"send_draft",
  resource
)
when { context.approvals.isEmpty() };
