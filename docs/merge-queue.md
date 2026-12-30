# Merge queue

Hold queue requests until the configuration is on `main` and the queue
conditions have been verified in Mergify. At activation, provision the
`mergify-ready` label and verify that GitHub branch protections route updates
to `main` through the queue. Change GitHub settings only with separate owner
authorization. Keep Test Engine collection-only with automatic retries and
quarantine disabled.

1. Record the pull request head and current `main` SHAs. Bring the branch up
   to date and wait for stack predecessors or other declared dependencies to
   land.
2. Verify the required checks in [the queue configuration](../.mergify.yml)
   on that head. The Qodana workflow job and its analysis report are separate.
   Review the report and record how blocking findings were resolved, including
   when the report is neutral. Verify that the `qlty check` result links to
   Qlty’s report for this pull request. A quota warning from `qlty usage` is
   allowed when the substantive `qlty check` is successful.
3. Verify exact-head completion and resolution of blocking findings for
   CodeRabbit, cubic, Vortex, Amazon Q, Codex security review, and other
   required reviewers that lack a reliable success check. Record the review
   and resolution links, including findings reported outside review threads.
   Pending, missing, skipped, or quota-blocked required reviews hold the
   queue. Record any documented optional skip. Verify there are no
   outstanding review requests, changes requested, or unresolved threads.
4. As `rmems`, post a `dataset-refinery/reviewed-head` success status on the
   reviewed commit and link it to the evidence. Verify the status author and
   both SHAs, then apply `mergify-ready` and comment `@mergifyio queue`.
   Mergify matches the status by context and separately restricts who can
   request queueing.

A push, base change, reopened finding, or required review rerun invalidates
qualification. Before a same-commit rerun, or as soon as an external change is
known, set `dataset-refinery/reviewed-head` to pending on the previously
qualified SHA, dequeue the pull request, and remove `mergify-ready`. Restore
qualification after collecting fresh evidence. Hold the queue if a required
review can change during queueing without a reliable signal or prior
maintainer invalidation.

The policy is configured to check the pull request head in place. Hold the
queue and investigate if Mergify creates a temporary batch commit.

## CodeFactor

Verify dashboard analysis for `main` and pull requests before activation.
Keep security, complexity, and duplication analysis enabled. This change
adds no suppressions or exclusions. Use CodeFactor’s
[documented file settings](https://docs.codefactor.io/common-tasks/ignoring-files/)
if generated, vendor, or build paths require an exclusion.
