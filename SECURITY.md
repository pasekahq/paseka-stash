# Security policy

Stash exists so that an AI assistant can use the owner's secrets without seeing them.
Please report anything that breaks that privately.

## Reporting a vulnerability

**Do not report vulnerabilities in public issues, discussions or pull requests.**

Use GitHub private vulnerability reporting:
[Report a vulnerability](https://github.com/pasekahq/paseka-stash/security/advisories/new)
(Security tab → Report a vulnerability). Include the affected commit or document, impact,
reproduction steps or a proof of concept, and any suggested fix.

Response times, disclosure window and credit follow the
[pasekahq security policy](https://github.com/pasekahq/.github/blob/main/SECURITY.md):
acknowledgement within 3 business days, up to 90 days before public disclosure.

## Supported versions

Design phase, no code and no releases. Flaws in the proposed design (the ADRs) are welcome as
reports too; only `main` is maintained.

## Especially interesting

- Any path by which a secret value reaches the model, a chat, a log, a trace or the memory.
- A release (fill, inject, process release, reveal) without the approval the ADRs require, or
  to a consumer other than the one the grant names.
- A release without the owner's phone unwrapping the item key, or a way to get a key that
  opens values onto the host (ADR-0006, ADR-0012).
- Gaps between what [ADR-0003](docs/adr/0003-threat-model-and-trust-boundary.md) claims for an
  attack and what it really stops.

Out of scope: third-party services (Vaultwarden, Telegram), root reading a value during a use
the owner approved (the ceiling stated in ADR-0003, decision 7), social engineering, volume DoS.
