# ADR-0007: Release journal: every use recorded, never the value

Status: Proposed
Date: 2026-11-29

## Context

- With several release paths (fill, proxy injection, process release, owner reveal) the owner
  needs one place that answers "what used my bank login this week, and why".
- No surveyed product keeps one journal across all of them
  ([landscape](../research/landscape.md), section 4).

## Decision

1. Every operation is appended to a journal: `list`, `fill`, `inject`, `release`, `reveal`, `put`,
   `generate`, `rotate`, `delete`, grant created or revoked, phone requests refused or left
   unanswered.
2. An entry holds: time; actor (agent session, consumer unit or proxy client, the owner); handle;
   operation; destination (origin, app package, host, unit); the approval that allowed it (none,
   phone request id, paseka-gate approval id); result (ok or error code).
3. An entry never holds the value or anything derived from it (no hash, length or prefix).
4. Append-only: entries are never edited; each entry carries the hash of the previous one, so a
   gap or edit is visible. Retention is a setting; pruning drops whole old segments and records
   that it did.
5. The owner reads it in the Mini App, filtered by handle, actor or operation. The agent can read
   its own entries' ids and times to explain what it did; the bodies need the phone.

## Options considered

- Rely on Vaultwarden's event log: it sees only store access, not fill targets, proxy hosts or
  grants. Not enough.
- Logs in journald: easy, but mixed with other output and too easy to leak values into. Not taken.

## Consequences

- Entry bodies are encrypted to the phone key; the host keeps the hash chain (ADR-0012,
  decision 9). The owner reads the journal in the Mini App, and the phone keeps its own record
  of every request it answered (ADR-0013, decision 7).
- Root on the host can delete or rewrite the journal; the hash chain and the phone's record show
  that it happened but cannot prevent it.
- The journal is itself sensitive (it shows which accounts exist and when they are used); it is
  stored with the same care as the broker's state.

## Questions for the owner

1. How long to keep entries (for example 1 year)?
2. Should some events (reveal, delete, a refused phone request) also notify you in chat, without
   the value?
