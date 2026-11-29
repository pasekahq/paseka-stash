# ADR-0003: Threat model and trust boundary: co-located and separated profiles

Status: Proposed
Date: 2026-11-29

## Context

- Paseka's engine runs without a sandbox by default and may use root through `sudo`
  ([pasekahq/paseka ADR-0117](https://github.com/pasekahq/paseka/blob/main/docs/architecture/adr/0117-engine-sandbox-optional.md)).
  The owner accepted that a prompt injection can then reach root.
- On such a host, anything on it is readable by the agent: the Vaultwarden database, the
  broker's unlocked session, its keys, process memory, environment of other services.
- A secret keeper that claims to protect against the agent on that host would be lying. What it
  can still do there has real value: keep values out of the model's context, chats, logs, traces
  and memory, and refuse releases asked through the normal tool interface.

## Decision

1. Two deployment profiles, named in config, in the Mini App and in every status output:
   - `co-located` (default): store, broker and agent on one host; the agent may be root. Stated
     in the UI as "protects against accidents and injected tool use; does not protect against the
     assistant itself".
   - `separated`: store and broker run where the agent is not root (another host, a VM whose host
     the agent cannot reach as root, or the owner's device). The agent reaches them only through
     the release API over the network.
2. Assets: secret values; the store's master key and unlocked session; release grants; the
   journal; the owner's second factor (PIN hash, device token).
3. Actors: the owner; the agent (the model plus its tools); injected content (web pages, mail,
   documents, peer messages the agent reads); peer agents (other people's agents via paseka-gate);
   host root (including the agent when it has root); Telegram (delivers the Mini App and
   `initData`, renders the revealed value).
4. Attacks and which profile stops them:

   | # | Attack | co-located | separated |
   | --- | --- | --- | --- |
   | A1 | Value lands in model context, chat, logs, traces or memory by accident | stops | stops |
   | A2 | Injected text makes the agent call a tool to read a value | stops (no such tool, ADR-0004) | stops |
   | A3 | Injected text makes the agent fill a login into an attacker's site | limits (fill checks the origin bound to the item) | limits |
   | A4 | Injected text makes the agent send a value to a peer or outward | limits (paseka-gate `VaultSecret` detector, ADR-0008) | limits |
   | A5 | Agent with root reads the DB, session or keys on the host | does not stop | stops |
   | A6 | Agent with root abuses a service credential released to a process on its host | does not stop | limits (only that consumer's key, journaled) |
   | A7 | Forged Mini App request | stops (`initData` check, ADR-0006) | stops |
   | A8 | Stolen unlocked phone opens the Mini App | limits (PIN, attempt limit) | limits |
   | A9 | Telegram or its client reads a revealed value on screen | does not stop | does not stop |
   | A10 | Release without a journal entry | stops for the broker's paths; root can bypass | stops |

5. Out of scope in both profiles: a compromised Vaultwarden server, a compromised owner's
   phone, Telegram itself.

## Options considered

- Only `separated`: honest and strong, but needs a second machine or device from day one.
  Too high a bar for the default install.
- Only `co-located` with a sandboxed broker: Paseka's default root makes the sandbox decorative.
  Not taken.
- Hide the distinction: rejected; the owner must know what a profile does not cover.

## Consequences

- The same binary and API serve both profiles; only where it runs and how the agent reaches it
  differ. The release API is network-capable from the start.
- In `co-located`, "everything human goes into sekretnitsa and the assistant gets full rights"
  holds only against accidents and injection, not against a misbehaving assistant.
- Service credentials (ADR-0005) need `separated` to be more than accident protection.

## Questions for the owner

1. Which profile for the reference installation: `co-located` now, or `separated` (which host,
   VM or device)?
2. If `separated` later: is the owner's phone acceptable as the store side, or only a server/VM?
