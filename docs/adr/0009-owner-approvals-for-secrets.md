# ADR-0009: What needs the owner's approval

Status: Proposed
Date: 2026-11-29

## Context

- Asking for approval too often trains the owner to tap yes; too rarely lets an injection use a
  secret for harm.
- paseka-gate already requires a one-time code for outward actions: messaging people, money,
  publishing, deleting.
- On 2026-11-29 the owner rejected gating the agent's root (pasekahq/paseka ADR-0117). This ADR
  is about operations on secrets only; it does not reintroduce a gate on root.

## Decision

Proposal, per operation:

| Operation | Approval |
| --- | --- |
| `list`, metadata | none (journal) |
| `fill` of an owner login into its bound origin, as part of a task | none (journal) |
| Use of a secret inside an outward action (message people, pay, publish, delete something outside) | paseka-gate one-time code, as for any such action; the secret adds nothing extra |
| `put`, `generate`, `rotate` of the owner's logins | none (journal); the old value stays in the store's history |
| Service credential release under an existing grant (ADR-0005) | none (journal) |
| Create or widen a grant | the owner, in the Mini App with the factor |
| Reveal a value to the owner | the Mini App factor (ADR-0006) |
| `delete` an item | owner approval in the Mini App |
| `fill` into an origin not bound to the item | refused; the owner can bind the origin in the Mini App |

## Options considered

- Approve every use (1Password's default): safest, but constant prompts for routine logins.
  Not taken as default.
- No approvals at all: an injected "delete all items" or a new grant to an attacker's host would
  go through. Not taken.

## Consequences

- Routine work (logging into the owner's own sites) runs without prompts and is visible in the
  journal.
- The risky steps are the ones that move a secret to a new place (new grant, new origin) or
  destroy it.
- In `co-located`, a root agent can bypass any of this on the host (ADR-0003); approvals bind the
  broker's API, not the host.

## Questions for the owner

1. Confirm the table, or name the rows to change.
2. Should `rotate` of high-value items (bank, mail, the store itself) need approval?
