# ADR-0002: Stash is a front and broker over Vaultwarden, a separate module

Status: Proposed
Date: 2026-11-29

## Context

- The reference installation already runs Vaultwarden (a Bitwarden-compatible server) with a
  collection of the owner's logins, and a small broker (shell plus the Node `bw` CLI) that fills
  a login into a browser form by name. The agent never sees the value.
- Writing a new password store is a large, risky job; good open stores exist
  ([landscape](../research/landscape.md), section 2).
- What does not exist: a person's password manager whose front is a chat assistant plus a
  Telegram Mini App, with one release journal and a link to a consent firewall (landscape,
  section 4).
- The owner wants everything human (passwords, cards, documents, 2FA recovery codes) in one place
  the assistant can use but not read, and considers this part key for Paseka: probably mandatory
  inside Paseka, optional for external agents such as Hermes.
- An earlier layout put "secrets" inside paseka-gate, which is mandatory in Paseka for everything
  that needs the owner's yes. The owner later asked for a separate repository for Stash.

## Decision

1. Stash is not a store. Values stay in a Bitwarden-compatible server (Vaultwarden today).
   Stash is the front (Mini App, journal) and the broker (release paths) over it.
2. It is a separate repository and a separate binary, `paseka-stash` (name chosen by the owner on
   2026-11-29).
3. Paseka installs it by default and treats it as a core part: the onboarding has a step that
   sets it up. The Paseka engine reaches it only through its release API (ADR-0004, ADR-0005).
4. It is pluggable into other agents without Paseka: as a Hermes secret source and browser-vault
   plug-in, and through a plain local API any agent can call.
5. A value is released only when the owner's phone unwraps its item key in Stash's confirmer
   Mini App (ADR-0003, ADR-0006). That is a key operation, not a consent message, so it cannot
   be delegated to paseka-gate, which runs on the agent's host. paseka-gate keeps its one-time
   codes for outward actions (messages, money, publishing, deleting), including those that use a
   secret (ADR-0009).

## Options considered

- A new store (own encrypted DB): full control, but a new crypto surface and a migration away
  from a working Bitwarden setup and its clients. Not taken.
- Merge into paseka-gate: one binary, one consent path; but the gate's scope (a firewall between
  agents) grows a password manager, and agents that want only secrets (Hermes) would have to take
  the gate. Open, see question 1.
- Stay a set of scripts in the reference installation: works today for fill only; service keys
  and the Mini App do not fit. Not taken.

## Consequences

- Bitwarden clients (phone app, browser extension) keep working on the same data.
- Stash inherits Vaultwarden's security and availability; its client must speak the
  Bitwarden protocol (ADR-0010).
- Two binaries to install and update in Paseka (gate and Stash) unless question 1 merges
  them.
- How values are encrypted and kept at rest: [ADR-0012](0012-storage-and-encryption.md).

## Questions for the owner

1. Keep Stash separate from paseka-gate (this ADR), or merge it into the gate as the
   earlier layout proposed?
2. In Paseka: installed by default but removable, or mandatory?
3. Resolved on 2026-11-29: the owner chose the name `paseka-stash` (Stash); the repository and
   the crate carry it.
