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
- Since ADR-0003 and ADR-0012 the item keys are wrapped to a key on the owner's phone. An
  approval is no longer a flag the broker checks (root on the host could skip it): it is the
  phone unwrapping one item key for one request (ADR-0006). Anything that needs a value's
  plaintext needs the phone; anything that does not, does not.
- On the phone an approval is the owner unlocking the phone key and a tap. The default unlock is
  a local PIN; biometrics are optional and turned on by the owner (ADR-0006, decision 3).

## Decision

Proposal, per operation:

| Operation | Approval |
| --- | --- |
| `list`, metadata (names, origins, kinds) | none (journal) |
| `put` of a value the agent already has, `generate` of a new one | none: the broker encrypts to a fresh item key and wraps it to the phone's and the recovery key's public keys, which needs no secret |
| `fill` of an owner login into its bound origin, as part of a task | phone: one tap per use, the phone shows the item's name |
| `fill` into an origin not bound to the item | refused; the owner can bind the origin in the Mini App |
| Service credential release under an existing grant (ADR-0005) | phone per use for grants marked per-use; grants for always-running services are accident protection only (ADR-0003, consequences) |
| Use of a secret inside an outward action (message people, pay, publish, delete something outside) | the phone for the value, plus paseka-gate's one-time code for the action, as for any such action |
| `rotate` of an owner login | phone (the old value must be unwrapped to log in and change it) |
| Reveal a value to the owner | phone; decrypted on the phone only |
| Create or widen a grant, bind a new origin | phone |
| `delete` an item | phone; root can still delete ciphertext, so backups cover it (ADR-0012) |
| A new phone key, recovery | the owner's recovery ceremony with the offline key (ADR-0012) |

Optional, per item class and chosen by the owner in the Mini App: a time window (for example 15
minutes) during which the broker keeps an unwrapped item key in locked memory and uses it without
another tap. Off by default.

## Options considered

- Approve every use (1Password's default). This is now the default for values, because the
  phone holds the keys; the owner can open a window per class.
- No approvals for routine fill (the earlier version of this table). It needs the key on the
  host, which ADR-0003 forbids. Not taken; the time window is the replacement.
- Approval as a signed yes that the broker checks. The check runs on the agent's host. Not
  taken.

## Consequences

- Routine logins need a tap each, or a window the owner opens; the journal shows both.
- An injection can make the agent ask; it cannot make the phone unwrap without the owner's tap,
  and the phone shows which item is asked for. It cannot show where the value goes: that is the
  agent's word (ADR-0003, decision 7).
- A time window keeps item keys in memory on the host; a malicious root reads them for that
  class during the window.

## Questions for the owner

1. Confirm the table, or name the rows to change.
2. Allow time windows at all? If yes, for which classes and how long?
