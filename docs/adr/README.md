# Architecture decision records

One file per decision: `NNNN-kebab-title.md`, numbered from 0001 without gaps, never renumbered.
Copy [0000-template.md](0000-template.md). `ci/adr_lint.py` checks the format, this index and
relative links on every pull request.

## Lifecycle

- **Proposed**: written by anyone (people or agents). Not permission to build.
- **Accepted**: only the owner accepts. Acceptance is a pull request, opened or approved by the
  owner, that changes the ADR's `Status:` line to `Accepted` (and the `Date:` line to the day of
  acceptance) and the Status column below. When it merges, work on what the ADR decides may start
  (ADR-0001). The owner may edit the decision in the same PR; the answers to "Questions for the
  owner" go into the Decision section.
- **Rejected**: the owner said no. The file stays, so the reasoning is not lost.
- **Superseded by ADR-NNNN**: an Accepted ADR is never rewritten; a new ADR replaces it and the
  old one's status points to it.

## Index

| ADR | Title | Status |
| --- | --- | --- |
| [0001](0001-record-decisions-as-adrs.md) | Record decisions as ADRs; nothing is built before its ADR is Accepted | Proposed |
| [0002](0002-front-and-broker-over-vaultwarden.md) | Stash is a front and broker over Vaultwarden, a separate module | Proposed |
| [0003](0003-threat-model-and-trust-boundary.md) | Threat model: the agent is the adversary; the owner's phone holds the keys | Proposed |
| [0004](0004-use-without-reveal.md) | Use without reveal: the model sees handles, never values | Proposed |
| [0005](0005-service-credentials-proxy-and-process-release.md) | Service credentials: injecting proxy and process-scoped release | Proposed |
| [0006](0006-owner-access-telegram-mini-app.md) | Owner access and approvals: a confirmer Mini App with a key on the phone | Proposed |
| [0007](0007-release-journal.md) | Release journal: every use recorded, never the value | Proposed |
| [0008](0008-boundary-with-the-garden.md) | Boundary with the memory (garden): pointers only | Proposed |
| [0009](0009-owner-approvals-for-secrets.md) | What needs the owner's approval | Proposed |
| [0010](0010-store-client-and-migration.md) | Store client and migration from the current broker | Proposed |
| [0011](0011-stack-and-licence.md) | Stack and licence: Rust, one static binary, AGPL-3.0-only | Proposed |
| [0012](0012-storage-and-encryption.md) | Storage and encryption: Bitwarden protocol over Vaultwarden, Argon2id, nothing plaintext at rest | Proposed |
| [0013](0013-one-server-clean-at-approval.md) | One-server variant: the agent is clean when the owner approves | Proposed |
