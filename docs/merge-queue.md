# Merge queue

## Activation hold

The queue requires both `base=main` and `base!=main`. This deliberately
holds queue entry, requeue, and merge until an owner-approved publisher can
attest to review evidence. Keep queue requests on hold while `main` still
uses the default queue, including for the configuration PR itself.

A bare commit-status context can be overwritten by anyone with status write
access. Before replacing the hold, verify an app-qualified check from a
trusted publisher that validates `rmems`'s approval of the exact PR head,
current base, and completed review evidence. Verify that an invalidated or
superseded approval holds the queue and that another publisher's same-name
success cannot qualify it. Require the check at queue entry and merge in the
same reviewed change. See [Mergify check matching](https://docs.mergify.com/configuration/conditions/checks/).

Activate only after verifying the revised policy on `main` and confirming
that GitHub branch protections route updates through the queue. Provision
`mergify-ready` at activation. Change GitHub settings only with separate
owner authorization. Keep Test Engine collection-only with automatic retries
and quarantine disabled.

## Qualification after activation

1. Record the pull request head and current `main` SHAs. Bring the branch up
   to date and wait for stack predecessors or other declared dependencies to
   land.
2. Verify the required checks in [the queue configuration](../.mergify.yml)
   on that head. Review the Qodana report and record how blocking findings
   were resolved, including when the report is neutral. Verify that
   `qlty check` links to Qlty's report for this pull request. A quota warning from
   `qlty usage` is allowed when the substantive `qlty check` succeeds.
3. Verify each required review completed on the exact head. CodeRabbit,
   cubic, Vortex, and Amazon Q require success from their named publishers.
   Pending, missing, skipped, neutral, or quota-blocked results hold these
   gates. Include Codex security review and any other review that lacks an
   authoritative check in the attestation evidence. Record review and
   resolution links, including findings reported outside review threads.
   Verify there are no outstanding review requests, changes requested, or
   unresolved threads.
4. As `rmems`, approve the evidence through the verified publisher. Confirm
   that its check links to the evidence and covers both current SHAs before
   applying `mergify-ready` and commenting `@mergifyio queue`.

A push, base change, reopened finding, or required review rerun invalidates
qualification. Before a same-commit rerun, or as soon as an external change
is known, invalidate the approval through its trusted publisher, dequeue the
PR, and remove `mergify-ready`. Requalify with fresh evidence. Hold if a
required review can change during queueing without reliable invalidation.

The policy is configured to check the pull request head in place. Hold the
queue and investigate if Mergify creates a temporary batch commit.

### Missing Qodana report

Both the `Qodana (python)` job and the publisher-qualified `Qodana for Python`
report are required. The pinned action uses the Checks API. If publishing
fails, it can fall back to limited job annotations while the job succeeds.
This can happen on fork PRs with read-only tokens. Dependabot runs also need
their effective permissions checked. [Refinery #44](https://github.com/rmems/dataset-refinery/pull/44/checks)
published the report from a same-repository Dependabot run with `checks: write`.
Hold each head without the report, including when job annotations are present.
Any alternative needs separate owner approval and full, trusted report
evidence on that head. [Pinned action](https://github.com/JetBrains/qodana-action/blob/190c8a80ad0bd07a33eab63aa7f0c2f36ce6c623/scan/src/annotations.ts) · [GitHub token permissions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions)

### Amazon Q retirement

AWS ends support for the GitHub App on January 30, 2027. Until the owner
approves and verifies a replacement, keep the Amazon Q gate and hold every
head that lacks its success. Before activating with a replacement, prove its
publisher, exact-head check, and review coverage, then update the queue
conditions and runbook together in a reviewed change. [AWS support notice](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/amazon-q-for-github.html)

## CodeFactor

Verify dashboard analysis for `main` and pull requests before activation.
Keep security, complexity, and duplication analysis enabled. This change
adds no suppressions or exclusions. Use CodeFactor’s
[documented file settings](https://docs.codefactor.io/common-tasks/ignoring-files/)
if generated, vendor, or build paths require an exclusion.
