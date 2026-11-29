# ADR-0010: Store client and migration from the current broker

Status: Proposed
Date: 2026-11-29

## Context

- The reference installation runs Vaultwarden with a working collection, and a broker made of
  shell scripts and the Node `bw` CLI. Agents call it by command names such as `secret-fill`.
- Stash needs a client for the Bitwarden protocol: sync, decrypt, write items.
- Candidates ([landscape](../research/landscape.md), section 2): an `rbw`-style own client (rbw is
  MIT, Rust, works with Vaultwarden); Bitwarden `sdk-internal` (Rust, usable under GPL-3.0, heavy);
  Bitwarden Agent Access (Apache-2.0, Rust, a Noise tunnel between agent and credential provider,
  early alpha). Bitwarden `sdk-sm` is under the Bitwarden SDK License only and is not usable.
- How values are encrypted and kept at rest: [ADR-0012](0012-storage-and-encryption.md).

## Decision

1. Keep the running Vaultwarden and its collection. No data migration to another store.
2. Replace the current broker step by step with the Rust broker. Existing commands keep their
   names and arguments, so agents and skills do not change; they become thin wrappers over the
   broker's API.
3. Client: start with an `rbw`-style own client (minimal: login, sync, decrypt, write), with
   `sdk-internal` under GPL-3.0 as the fallback if crypto or protocol coverage gets too costly.
4. Evaluate Bitwarden Agent Access as the agent↔broker wire for the optional `separated`
   install, where the broker runs off the agent's host (ADR-0003, decision 8): if it works against Vaultwarden and is stable enough, use it instead of an own
   protocol.
5. Cut-over per command: run the new broker as a canary behind one command, compare results with
   the old one for a period, switch, keep the old path for rollback until the owner removes it.
   The old broker's unlocked session is retired when the last command has moved.

## Options considered

- Keep `bw` (Node) behind a Rust front: fastest, but keeps a Node runtime and its dependency tree
  on the release path. Short-term only, during the cut-over.
- `sdk-internal` first: official crypto, but a large dependency and licence care (GPL-3.0 branch
  only). Fallback.
- Own protocol for the optional `separated` install: full control, more crypto to get right. Only if Agent Access does
  not fit.

## Consequences

- An own client must follow Bitwarden's protocol and KDF changes; tests run against a Vaultwarden
  container in CI.
- Agents see no break during migration.

## Questions for the owner

1. Agree to the `rbw`-style client first, `sdk-internal` as fallback?
2. How long should the old broker stay as rollback after cut-over (for example 2 weeks)?
