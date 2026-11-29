# ADR-0004: Use without reveal: the model sees handles, never values

Status: Proposed
Date: 2026-11-29

## Context

- A value that enters the model's context can end up in a reply, a log, a trace, the memory or a
  provider's storage, and injected text can ask for it.
- Hermes' browser vault states the rule plainly: "never expose a model-facing tool that returns a
  password". 1Password's agent autofill does the same: metadata and success or failure only
  ([landscape](../research/landscape.md), sections 1 and 2).
- The reference installation's current broker already fills logins by name and returns ok or
  error.

## Decision

1. The model sees handles and metadata only: item id, name, kind (login, card, note, API key),
   bound origins or apps, username (unless the item marks it secret), last use, last rotation.
2. Model-facing operations, all returning ok or a typed error, never a value:
   - `list [filter]`: handles and metadata.
   - `fill <handle> <target>`: write the value into a field. Targets: a browser tab over CDP
     (origin checked against the item's bound origins), an Android app over ADB (package checked).
   - `put <handle>`: create or update an item; the value comes on stdin from a process or from the
     owner in the Mini App, never as a model-written argument that is echoed back.
   - `generate <handle> [policy]`: create a random value in the store; nothing is returned.
   - `rotate <handle>`: generate a new value, fill it into the site's change form, save it.
3. There is no operation, flag, debug mode or API endpoint that returns a value to the model or
   to the agent's tool output. Not even one that "always refuses".
4. Errors never contain the value or any part of it (no prefixes, lengths or hashes).
5. Values reach people only through the owner's reveal in the Mini App (ADR-0006), and machines
   only through the release paths of ADR-0005.

## Options considered

- Return values with redaction in logs: the value still crosses the model. Not taken.
- Masked partial values ("ends with 42"): leaks entropy and invites prompting. Not taken.
- Reveal to the model with owner approval: one approval and the value lives in context and
  traces forever. Not taken.

## Consequences

- Some tasks need a different path: reading a 2FA recovery code aloud to the owner goes through
  the Mini App; a service token goes through ADR-0005.
- `put` from the model only fits values the model generated in a tool process (stdin). A value the
  owner types goes through the Mini App.
- Fill quality (forms, multi-step logins) becomes the broker's job, with tests per target.

## Questions for the owner

1. Are usernames metadata the model may see by default, or secret unless marked public?
2. Is `rotate` wanted in v1, or only `fill`, `list`, `put` and `generate`?
