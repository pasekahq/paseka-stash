# sekretnitsa

[![CI](https://github.com/pasekahq/sekretnitsa/actions/workflows/ci.yml/badge.svg)](https://github.com/pasekahq/sekretnitsa/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/pasekahq/sekretnitsa/badge)](https://scorecard.dev/viewer/?uri=github.com/pasekahq/sekretnitsa)
[![License: AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

Status: **design only.** The ADRs are Proposed, there is no product code, nothing is installable.
The Cargo workspace holds one empty placeholder crate (`crates/sekretnitsa`) so CI runs fmt,
clippy, test and cargo-deny; product code starts only after the relevant ADRs are Accepted.

sekretnitsa (Russian «секретница», the secret keeper) keeps the owner's secrets for an AI
assistant that uses them without ever seeing their values. The assistant works with handles
("the bank login", "the bot token"); a broker outside the model fills the value into a form,
injects it into a request or hands it to one named process, and answers ok or error. The owner
sees values only on the phone, in a Telegram Mini App, after a second factor.

It is a module of [Paseka](https://github.com/pasekahq), not a new password store: values stay in an
existing Bitwarden-compatible server (Vaultwarden). See [ADR-0002](docs/adr/0002-front-and-broker-over-vaultwarden.md).

## How it relates to the other Paseka parts

| Part | Role | Relation |
| --- | --- | --- |
| [paseka](https://github.com/pasekahq/paseka) | The assistant's engine | Installs sekretnitsa by default; its tools call the broker by handle. |
| [paseka-gate](https://github.com/pasekahq/paseka-gate) | Consent firewall: nothing leaves without the owner's yes | Carries the owner's approvals; treats vault values as a `VaultSecret` source, Never toward peers. |
| sekretnitsa (this repo) | Front and broker over Vaultwarden | Can also plug into other agents (for example as a Hermes secret source). |

Be honest about the limit: when the assistant has root on the same host (the Paseka default),
sekretnitsa protects against accidental exposure and injected tool use, not against the
assistant itself. Real separation needs another host, VM or the owner's device. See
[ADR-0003](docs/adr/0003-threat-model-and-trust-boundary.md).

## Documents

- [ADR index](docs/adr/README.md): the decisions and how they move from Proposed to Accepted.
- [Landscape](docs/research/landscape.md): what others do for "the agent uses a secret but never
  sees it", and what we take.
- [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [AGENTS.md](AGENTS.md).

## Licence

[AGPL-3.0-only](LICENSE). No CLA, no sign-off (DCO) required.
