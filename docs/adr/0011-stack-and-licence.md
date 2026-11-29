# ADR-0011: Stack and licence: Rust, one static binary, AGPL-3.0-only

Status: Proposed
Date: 2026-11-29

## Context

- paseka-gate is Rust, one static binary, AGPL-3.0-only, CI on GitHub with pinned actions,
  cargo-deny and gitleaks. Vaultwarden is Rust and AGPL-3.0.
- The owner removed the DCO requirement from pasekahq repositories on 2026-11-29; the licence for
  them is AGPL-3.0-only.
- Some Bitwarden code is dual-licensed with a non-OSI Bitwarden SDK License; some stores (HashiCorp
  Vault) are BSL.

## Decision

1. Rust (edition 2024), one static binary `paseka-stash` (musl), no runtime besides it. The Mini
   App's static assets are embedded.
2. Licence AGPL-3.0-only. No CLA, no DCO, no sign-off check.
3. Dependency licences are enforced by `deny.toml` (cargo-deny): allowed Apache-2.0, MIT,
   BSD-2-Clause, BSD-3-Clause, ISC, Unicode-3.0, Zlib, MPL-2.0, GPL-3.0, AGPL-3.0; everything else
   is denied, including BSL and the Bitwarden SDK License. A dual-licensed crate is used under its
   allowed branch only.
4. CI runs on GitHub only; heavy builds never on the owner's hosts. Actions are pinned by full
   commit SHA; Dependabot updates them weekly.
5. Changing the allow list or adding a large dependency needs an ADR.

## Options considered

- Go (like tokenizer and Agent Vault): good for proxies, but splits the Paseka stack. Not taken.
- Apache-2.0 or MIT: easier reuse by others, but weaker copyleft than the rest of Paseka and
  Vaultwarden. Not taken.

## Consequences

- GPL-3.0 dependencies (for example `sdk-internal`) are compatible through AGPL-3.0 section 13.
- Contributors need no sign-off; the licence alone governs contributions.

## Questions for the owner

1. Async or synchronous stack? paseka-gate bans tokio; a proxy (ADR-0005) may be simpler with
   async I/O.
