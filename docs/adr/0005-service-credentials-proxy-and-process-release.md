# ADR-0005: Service credentials: injecting proxy and process-scoped release

Status: Proposed
Date: 2026-11-29

## Context

- Fill (ADR-0004) serves the owner's logins. Services need keys too: the Telegram bot token, model
  provider keys, connector API keys. Today they sit in encrypted config files on the host.
- A release rehearsal hit this: a bot needed its token, the broker only fills forms, so the bot
  was left as a stub.
- Two known patterns give a key to a machine without the model seeing it
  ([landscape](../research/landscape.md), section 1): an injecting HTTP proxy (Fly.io
  tokenizer, Infisical Agent Vault) and release to one named process (systemd `LoadCredential=`,
  Hermes secret sources at process start).
- Keeping keys that can be re-issued automatically adds risk without value; what cannot be
  re-issued (a recovery code, a key the provider shows once) is what must be kept.

## Decision

1. Two release paths for service credentials, besides fill:
   - **Injecting proxy.** The agent or connector sends an HTTP request with a placeholder or a
     sealed token (tokenizer style: the secret encrypted to the proxy's key, plus the allowed
     host). The proxy checks the destination host against the grant, swaps in the real value,
     forwards. Requests to other hosts or without a valid placeholder are refused.
   - **Process-scoped release.** The value goes to one named consumer process: systemd
     `LoadCredential=`/`SetCredential=` via a credential file the broker writes into the unit's
     credential directory, or a file descriptor passed at start. Never an environment variable
     the agent's shell inherits, never a world-readable file.
2. Each grant is bound to one consumer (proxy: destination host and client identity; process:
   unit name) and one handle. A connector sees only its own key.
3. Grants are created by the owner (Mini App) or by an install step the owner approved; the agent
   cannot widen a grant.
4. Every release is journaled (ADR-0007).
5. Store only what cannot be re-issued automatically. A key that a service can mint again from a
   stored root credential is derived on demand, not stored.

## Options considered

- Keep service keys in encrypted config files: works, but no per-consumer grant and no journal.
  Kept as the fallback until migration (ADR-0010).
- Environment variables at start: inherited by every child, visible to the agent's tools. Not
  taken.
- Connection broker for DBs and SSH (Secretless): no current need. Later, if connectors need it.

## Consequences

- A grant marked per-use gets its value only after the owner's phone unwraps the item key for
  that release (ADR-0003, ADR-0012); the host keeps no key for it between uses.
- A credential that a running service holds all the time (the bot token, provider keys) cannot
  wait for a tap. Root on the host can read the released file or the proxy's memory and key, so
  for these grants the paths stop accidents and injected tool use, not the agent (ADR-0003,
  consequences). An optional `separated` install moves the proxy off the agent's host.
- Every service that consumes a key needs a unit or client change; the bot is the first.

## Questions for the owner

1. Move service keys (bot, providers) into Stash, or keep them in the current encrypted
   config files for now?
2. Proxy, process release, or both in v1?
