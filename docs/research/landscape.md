# Landscape: how others keep secrets away from an AI agent

Date: 2026-11-29. Input for the ADRs in [docs/adr](../adr/README.md).

Scope: what already exists for "the agent uses a secret but never sees its value", the owner's access from a
phone, and stores we could sit on. Sources are project READMEs, docs and vendor posts; claims marked
*(vendor)* or *(README)* were not verified by reading code. An earlier survey (2026-11-20, Hermes and
open-source "what to take") is the starting point; this one adds what appeared since.

## 1. Patterns

| Pattern | How it works | Who does it | Fits us for |
| --- | --- | --- | --- |
| **Handle + fill** | The model sees an item's name/metadata; a trusted process writes the value into the form field (browser CDP, Android ADB) and returns ok/error | 1Password Secure Agentic Autofill, Hermes `browser_vault`, the reference installation's `secret-fill` | Owner's logins on websites and apps |
| **Credential-injecting HTTP proxy** | The agent sends a request with a placeholder or sealed token; a proxy outside the agent's reach swaps in the real credential | Fly.io `tokenizer`, Fly Sprites Connectors, Infisical Agent Vault, AgentSecrets, AgentCordon, Docker sandboxes | API keys of services and connectors |
| **Process-scoped release** | The value goes to one named consumer process (env/file/fd), never to the model; audit names the consumer | Hermes secret sources (at process start), keyward, NathanielInman/credential-broker, systemd `LoadCredential=` | Runtime tokens of our own services (bot token, provider keys) |
| **Connection broker** | A proxy opens the connection to a DB/SSH/HTTP service with the credential; the app gets a plain socket | CyberArk Secretless Broker | Later, if connectors need DBs |
| **Human approval per use** | Each credential request is approved by a person (desktop prompt, phone, YubiKey, Telegram) with TTL grants | 1Password (default on), ucanrun (Telegram), credential-broker (Android/Touch ID), Bitwarden Agent Access | Risky uses; owner's reveal |
| **Agent ↔ vault tunnel** | An E2E-encrypted channel (Noise) between the agent side and a credential provider, which releases only the requested items | Bitwarden Agent Access SDK, 1Password extension link | Separated deployment (vault on another host or the owner's device) |

## 2. Products and projects

| Name | What | Licence | Language | Notes for us |
| --- | --- | --- | --- | --- |
| **Vaultwarden** | Bitwarden-compatible server | AGPL-3.0 | Rust | The reference installation's store today. Keep as backend. |
| **Bitwarden Agent Access SDK** (`bitwarden/agent-access`, crates `ap-client`, `ap-cli`, `ap-noise`, `ap-proxy-*`) | Open protocol + CLI/SDK: an agent requests specific logins from a credential provider over a Noise tunnel, just-in-time, with human approval *(vendor)* | Apache-2.0 (crate metadata) | Rust (edition 2024, MSRV 1.85) | Closest to what we need and licence-compatible. Early alpha; evaluate as the agent↔store wire instead of our own. Check that it works against Vaultwarden. |
| **Bitwarden sdk-internal** | Bitwarden client core (crypto, vault sync) | GPL-3.0 *or* Bitwarden SDK License | Rust | Usable under GPL-3.0 (compatible with AGPL-3.0 via §13). Heavy; pin a version. |
| **Bitwarden sdk-sm** | Secrets Manager SDK | Bitwarden SDK License only | Rust | Not usable (non-OSI). |
| **Bitwarden MCP server** | MCP access to a vault | GPL-3.0 | TS | Exposes vault operations to the model; Bitwarden itself advises a local LLM. Do not use as is. |
| **`bw` CLI** | Official Bitwarden CLI, used by the current `secret-fill` broker | GPL-3.0 | TS/Node | Works with Vaultwarden; Node runtime on the host. |
| **rbw** | Unofficial Bitwarden CLI with an agent daemon | MIT | Rust | Lightweight Rust client for Vaultwarden; candidate replacement for `bw` in the broker. |
| **1Password** (Secure Agentic Autofill 10.2025; Unified Access 03.2026; "1Password for Claude" 07.2026) | Agent gets metadata and success/failure, values never; human approves each request by default; Noise-encrypted device↔extension link *(vendor)* | proprietary | — | Reference for UX and rules only. |
| **Infisical Agent Vault** | HTTP credential proxy + vault for agents (Claude Code, Hermes, OpenClaw…); meant to run on a separate machine from the agents *(README)* | MIT | Go | Reference for the proxy pattern; Infisical server itself is MIT except `ee/`. |
| **Fly.io tokenizer** | Stateless proxy: sealed (encrypted) secret in a header is decrypted and injected; requests without a sealed secret blocked | Apache-2.0 | Go | Cleanest proxy design: no DB, the proxy holds only a private key. Good model for service keys. |
| **OpenBao** | Open fork of HashiCorp Vault | MPL-2.0 | Go | A server store; too heavy for one owner. |
| **HashiCorp Vault** | Server store | BSL | Go | Not usable (licence). |
| **CyberArk Secretless Broker** | Connection broker | Apache-2.0 | Go | Slow project; idea only. |
| **keyward**, **agent-secret-broker**, **credential-broker**, **ucanrun**, **AgentCordon**, **AgentSecrets** | Small 2026 brokers for coding agents: name/handle requests, per-use approval (OS prompt, phone, Telegram), injection, redaction | mostly MIT | various | Confirm the pattern is converging; none is a password manager for a person, none covers a Telegram Mini App with a store behind it. |
| **Hermes secret sources / browser_vault** | Keys from Bitwarden SM, 1Password, any CLI at process start; browser logins by handle, "never expose a model-facing tool that returns a password" | MIT | Python | The rule we adopt verbatim; a Hermes plug-in is our route to "optional for external agents". |

## 3. Owner access from a phone (Telegram Mini App)

- `initData` must be validated on the server (HMAC with the bot token, or the Ed25519 third-party signature);
  paseka-gate already plans this (paseka-gate ADR 0004, 0022).
- BiometricManager (Bot API 7.8+) gives a biometric check and a token kept in the device's secure storage;
  SecureStorage/DeviceStorage (Bot API 9.0) give device-side storage. Biometrics proves "the phone's owner
  touched the sensor", not "this is the owner": it unlocks a device-held secret, so it is a second factor
  only together with a server-side check.
- paseka-gate MVP uses Mini App + PIN (Argon2id in the gate, 5 wrong tries freeze for 15 minutes); biometric
  A2+ and passkey A3 (external browser) come after MVP (gate ADR 0015, `docs/MVP.md`).
- The Telegram client renders the Mini App; a revealed value is on screen inside Telegram's WebView, so
  reveal-on-tap, auto-hide and clipboard clearing matter; nothing goes into chat messages.

## 4. What nobody has (our niche)

- A person's password manager whose **front is a chat assistant + Telegram Mini App**, where the assistant
  uses every secret by handle and the person reveals values on the phone with a second factor.
- One release journal across fill, inject, process release and owner reveal.
- Integration with an outgoing-content firewall (paseka-gate `VaultSecret` source, Never by default toward
  peers) and with a memory that stores only pointers.

## 5. Recommendations (input for the ADRs)

1. Do not build a store: Vaultwarden stays the backend (Bitwarden protocol), reached by a Rust client
   (`rbw`-style or Bitwarden SDK under GPL-3.0; evaluate Bitwarden Agent Access as the wire).
2. Three release paths only: fill (owner logins), inject proxy (service API keys, tokenizer-style), process
   release to a named consumer (runtime tokens). No tool returns a value to the model.
3. Owner reveal only in the Mini App, with a second factor; PIN first, biometrics later.
4. State the trust boundary honestly: with a root agent on the same host this is protection against
   accidents and injected tool use, not against the agent; real separation is a separate host/VM or device.
5. Licence policy: AGPL-3.0-only for us; allow Apache-2.0/MIT/BSD/MPL-2.0/GPL-3.0 dependencies; refuse BSL
   and the Bitwarden SDK License.

## Sources

- <https://github.com/bitwarden/agent-access> · <https://bitwarden.com/blog/introducing-agent-access-sdk/> ·
  <https://docs.rs/crate/ap-cli/0.6.1/source/Cargo.toml>
- <https://bitwarden.com/blog/how-bitwarden-helps-secure-agentic-ai-access-to-your-credentials/>
- <https://1password.com/blog/closing-the-credential-risk-gap-for-browser-use-ai-agents> ·
  <https://1password.com/press/2026/mar/1password-unified-access> · <https://1password.com/press/2026/july/1password-for-claude>
- <https://github.com/Infisical/agent-vault> · <https://infisical.com/blog/agent-vault-the-open-source-credential-proxy-and-vault-for-agents>
- <https://github.com/superfly/tokenizer> · <https://fly.io/blog/tokenized-tokens/>
- <https://github.com/huydnd/ucanrun> · <https://github.com/agentcordon/agentcordon> · <https://github.com/arturayupov/keyward> ·
  <https://github.com/NathanielInman/credential-broker> · <https://github.com/KromaITSTL/agent-secret-broker> · <https://github.com/the-17/agentsecrets>
- <https://core.telegram.org/bots/webapps> (BiometricManager 7.8, SecureStorage/DeviceStorage 9.0)
- Earlier survey (2026-11-20): Hermes secret sources and browser_vault (MIT), Bitwarden sdk-internal/sdk-sm/MCP server,
  OpenBao, HashiCorp Vault (BSL), CyberArk Secretless Broker.
