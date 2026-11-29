# paseka-stash

[![CI](https://github.com/pasekahq/paseka-stash/actions/workflows/ci.yml/badge.svg)](https://github.com/pasekahq/paseka-stash/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/pasekahq/paseka-stash/badge)](https://scorecard.dev/viewer/?uri=github.com/pasekahq/paseka-stash)
[![License: AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

Status: **design only.** The ADRs are Proposed, there is no product code, nothing is installable.
The Cargo workspace holds one empty placeholder crate (`crates/paseka-stash`) so CI runs fmt,
clippy, test and cargo-deny; product code starts only after the relevant ADRs are Accepted.

Stash (Russian «секретница», the secret keeper) keeps the owner's secrets for an AI
assistant that uses them without ever seeing their values. The assistant works with handles
("the bank login", "the bot token"); a broker outside the model fills the value into a form,
injects it into a request or hands it to one named process, and answers ok or error. The owner
sees values only on the phone, in a Telegram Mini App that holds the key: the host keeps only
ciphertext, and each use of a value needs the owner's tap on the phone.

It is a module of [Paseka](https://github.com/pasekahq), not a new password store: values stay in an
existing Bitwarden-compatible server (Vaultwarden). See [ADR-0002](docs/adr/0002-front-and-broker-over-vaultwarden.md).

## How it relates to the other Paseka parts

| Part | Role | Relation |
| --- | --- | --- |
| [paseka](https://github.com/pasekahq/paseka) | The assistant's engine | Installs Stash by default; its tools call the broker by handle. |
| [paseka-gate](https://github.com/pasekahq/paseka-gate) | Consent firewall: nothing leaves without the owner's yes | Carries the owner's approvals for outward actions; treats vault values as a `VaultSecret` source, Never toward peers. |
| Stash (this repo) | Front and broker over Vaultwarden | Can also plug into other agents (for example as a Hermes secret source). |

Be honest about the limit. Stash treats the assistant itself as the adversary: it may have root
on its host and hold its bot's token. No second server is required. The keys that open values
live only on the owner's phone, so the assistant cannot read or dump the vault and never sees
owner-only items; it gets a value only for a use the owner approves on the phone, item by item.
The ceiling: an assistant that is malicious at the moment of a use can read the value of that
use, because the value is used on its host. See
[ADR-0003](docs/adr/0003-threat-model-and-trust-boundary.md). Under a weaker model, where the
assistant is clean when the owner approves and turned later, it finds no trace of past uses and
cannot repeat them, but a planted broker can catch later approvals. See
[ADR-0013](docs/adr/0013-one-server-clean-at-approval.md), which compares both in one table.

## Documents

- [ADR index](docs/adr/README.md): the decisions and how they move from Proposed to Accepted.
- [Landscape](docs/research/landscape.md): what others do for "the agent uses a secret but never
  sees it", and what we take.
- [Telegram approval](docs/research/telegram-approval.md): live tests of what Telegram gives
  against the assistant itself, and where the phone key can live.
- [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [AGENTS.md](AGENTS.md).

## Licence

[AGPL-3.0-only](LICENSE). No CLA, no sign-off (DCO) required.
