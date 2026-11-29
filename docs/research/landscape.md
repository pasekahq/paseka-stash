# Landscape: how others keep secrets away from an AI agent

Date: 2026-11-29 (second revision: threat model and licence per product; Passbolt, KeePassXC, sops, age,
Proton Pass and 1Password developer tools added). Input for the ADRs in [docs/adr](../adr/README.md).

Scope: what already exists for "the agent uses a secret but never sees its value", the owner's access from a
phone, and stores we could sit on. Sources are project READMEs, docs, white papers and vendor posts, numbered
S1… at the end. Claims marked *(vendor)* or *(README)* were not verified by reading code. An earlier survey
(2026-11-20, Hermes and open-source "what to take") is the starting point; this one adds what appeared since.

## 1. Patterns

| Pattern | How it works | Who does it | Fits us for |
| --- | --- | --- | --- |
| **Handle + fill** | The model sees an item's name/metadata; a trusted process writes the value into the form field (browser CDP, Android ADB) and returns ok/error | 1Password Secure Agentic Autofill, KeePassXC-Browser, Hermes `browser_vault`, the reference installation's `secret-fill` | Owner's logins on websites and apps |
| **Secret reference + run** | Config holds a URI (`op://vault/item/field`, `pass://…`, `passbolt://…`); a CLI resolves it and starts a child process with the value in its environment or a rendered file | 1Password `op run`/`op inject`, Proton `pass-cli`, `go-passbolt-cli exec`, `sops exec-env` | Runtime tokens of our own services; the handle syntax for ADR-0004 |
| **Credential-injecting HTTP proxy** | The agent sends a request with a placeholder or sealed token; a proxy outside the agent's reach swaps in the real credential | Fly.io `tokenizer`, Fly Sprites Connectors, Infisical Agent Vault, AgentSecrets, AgentCordon, Docker sandboxes | API keys of services and connectors |
| **Process-scoped release** | The value goes to one named consumer process (env/file/fd), never to the model; audit names the consumer | Hermes secret sources (at process start), keyward, credential-broker, systemd `LoadCredential=` | Runtime tokens of our own services (bot token, provider keys) |
| **Connection broker** | A proxy opens the connection to a DB/SSH/HTTP service with the credential; the app gets a plain socket | CyberArk Secretless Broker | Later, if connectors need DBs |
| **Human approval per use** | Each credential request is approved by a person (desktop prompt, phone, YubiKey, Telegram) with TTL grants | 1Password (default on), ucanrun (Telegram), credential-broker (Android/Touch ID), Bitwarden Agent Access | Risky uses; owner's reveal |
| **Agent ↔ vault tunnel** | An E2E-encrypted channel (Noise) between the agent side and a credential provider, which releases only the requested items | Bitwarden Agent Access SDK, 1Password extension link | Separated deployment (vault on another host or the owner's device) |
| **Encrypted file at rest** | Values encrypted to recipients' public keys (or a passphrase via a KDF) and kept as a file, often in git; whoever holds a recipient key decrypts | sops, age, KeePassXC (KDBX) | Backups, sealed service tokens, config of our own service |

## 2. Products and projects

How to read the threat-model columns:

- **Protects against** — who cannot get the values when the product works as designed.
- **Does not protect against** — the main gap that matters for an agent on the same host.
- **Decrypts where** — the process that holds plaintext. That process, and root on its host, is
  inside the trust boundary.

"Take" says what we can reuse given our licence, AGPL-3.0-only (ADR-0011): link or copy code (Apache-2.0,
MIT, BSD, MPL-2.0, GPL-3.0 are compatible), run it as a separate program (any OSS licence), or ideas only
(proprietary, BSL, Bitwarden SDK License).

### 2.1 Stores a person can use

| Name | What | Protects against | Does not protect against | Decrypts where | Licence → take | Src |
| --- | --- | --- | --- | --- | --- | --- |
| **Vaultwarden** | Bitwarden-compatible server, the reference installation's store | Theft of the server DB or a compromised server operator reading items: vault items (names, URIs, fields, attachment names) are encrypted by the client; the server stores ciphertext, the e-mail and admin data | Anyone with an unlocked client session or the master password; a malicious server can serve a bad web vault | In each Bitwarden client (app, extension, `bw`, `rbw`) after the master password goes through the account KDF (PBKDF2-SHA256 600 000 by default, or Argon2id) | AGPL-3.0 → run as is, as a separate service; same licence as ours, code reusable | S1, S2, S3 |
| **Bitwarden** (official clients, cloud) | Same protocol; vault data AES-256-CBC + HMAC (v1 accounts), XAES-GCM (v2 accounts) *(white paper)* | As Vaultwarden; plus Bitwarden as a company cannot read vaults | As Vaultwarden | In the client | Clients GPL-3.0 → can run; server code is under the Bitwarden licence → do not use the server | S2, S3 |
| **1Password** (app, cloud) | Hosted password manager; 2SKD: the account password (PBKDF2-HMAC-SHA256, 650 000 iterations) is combined with a 128-bit Secret Key kept on devices | 1Password and anyone with a copy of its servers: offline guessing needs the Secret Key too | Malware on an unlocked device; data lives in a third-party cloud | In the 1Password app on the device | Proprietary → ideas only (2SKD, approval UX) | S4, S5 |
| **Proton Pass** | Hosted password manager; items AES-256-GCM with a random 32-byte vault key; the vault key wrapped with OpenPGP (Curve25519) keys of the Proton account; metadata (usernames, URLs, notes) encrypted too *(vendor)* | Proton and server theft *(vendor)* | Unlocked client; the server is not open source and cannot be self-hosted, so our data would live with Proton | In the Proton Pass client | Clients and `pass-cli` (Rust) GPL-3.0 → code reusable; server closed → not a backend for us | S6, S7, S8 |
| **Passbolt** (CE) | Self-hosted team password manager, PHP (CakePHP) server, browser extension | Server theft: each secret is OpenPGP-encrypted separately for every user who has access, with that user's key *(README/docs)* | A user's extension while unlocked; with the CLI, the private key and passphrase sit in a cleartext config file (mode 0600) *(README)* | In the browser extension (or the CLI) with the user's private key | Server AGPL-3.0, `go-passbolt-cli` MIT → can run and copy; per-recipient encryption is the idea worth taking for "share one item with one consumer" | S9, S10 |
| **KeePassXC** | Offline desktop manager; one KDBX 4 file; AES-256, ChaCha20 or Twofish; master password strengthened by a configurable KDF (Argon2 or AES-KDF in KDBX 4); KeePassXC-Browser, SSH-agent client, FreeDesktop Secret Service, `keepassxc-cli` | Theft of the file: offline guessing is bounded by the KDF; there is no server to breach | Malware in the same desktop session while the database is open; sync and phone access are left to file sync and third-party apps | In the KeePassXC process on the device | GPL-2.0 or GPL-3.0 → can run and copy under GPL-3.0; KDBX is an open format (also readable from Rust crates); the browser association handshake is a model for binding a fill client to the store | S11, S12 |

### 2.2 Developer and machine secrets

| Name | What | Protects against | Does not protect against | Decrypts where | Licence → take | Src |
| --- | --- | --- | --- | --- | --- | --- |
| **1Password CLI `op`** | `op://vault/item/[section/]field` secret references; `op run` resolves them into a child's environment, `op inject` renders templates | Secrets in repos, config files and shell history: files hold only references | The child process and anyone who reads its environment; whoever holds the CLI session or token | In `op` on the host, then plaintext in the child's env or the rendered file | Proprietary → ideas only: the URI handle and the `run`/`inject` pair | S13 |
| **1Password service accounts** (Secrets Automation) | Non-human tokens scoped to chosen vaults and actions; used by `op` and the SDKs; rate-limited | A machine reaching vaults it was not granted; a person's account on servers | Whoever holds the token can decrypt everything in its scope | On the machine that uses the token (client-side, as in other 1Password clients; the docs page does not state it) | Proprietary → idea: one scoped identity per consumer | S14 |
| **1Password Connect server** (Secrets Automation) | Self-hosted REST API and cache in your infrastructure; apps call it with an access token | Apps need no 1Password account; reads keep working from the local cache | Connect holds the credentials to decrypt its vaults and hands plaintext over REST to any holder of a Connect token | Inside the Connect server, in your infrastructure | Governed by the 1Password API terms, no OSS licence → ideas only | S15 |
| **Bitwarden Secrets Manager** (`sdk-sm`, `bws`) | Machine accounts with access tokens to projects | As above: per-project scope | Token holder decrypts its scope | In the client holding the token | Bitwarden SDK License only → not usable | S16 |
| **sops** | Encrypts the values of YAML/JSON/ENV/INI (keys stay readable) with a data key wrapped to age, PGP or cloud KMS recipients; `sops exec-env`/`exec-file` hand values to a child process; CNCF Sandbox | Secrets committed to git or copied off the host: the file is ciphertext without a recipient key | Anyone holding a recipient key or KMS access; plaintext in the child after `exec-env` | Wherever a recipient key or KMS permission is: a laptop, CI, the server | MPL-2.0 → can run and link; take the "structure readable, values sealed" layout for our own config | S17 |
| **age** / **rage** | File encryption format and tool: X25519 recipients (file key wrapped with HKDF-SHA-256 + ChaCha20-Poly1305), scrypt for passphrases, 64 KiB ChaCha20-Poly1305 chunks; plugins (YubiKey PIV and others); post-quantum hybrid keys from v1.3.0 | Files at rest and in transit; with a hardware plugin the private key cannot be copied | Whoever holds an identity; no store, sharing, revocation or audit | Where the identity (or the hardware token) is | age BSD-3-Clause (Go), rage Apache-2.0 OR MIT (Rust) → link the Rust crate; use for backups and sealed tokens | S18, S19, S20 |
| **OpenBao** | Open fork of HashiCorp Vault: a server store with an encryption barrier, seal/unseal, leases | Theft of the storage backend: data is sealed until unsealed | Clients get plaintext with a valid token; an unsealed server holds keys in memory | In the server, after unseal | MPL-2.0 → can run; too heavy for one owner; take the seal/unseal and lease ideas | S21 |
| **HashiCorp Vault** | As OpenBao | As OpenBao | As OpenBao | In the server | BUSL-1.1 → not usable | S21 |

### 2.3 Agent-facing brokers

| Name | What | Protects against | Does not protect against | Decrypts where | Licence → take | Src |
| --- | --- | --- | --- | --- | --- | --- |
| **Bitwarden Agent Access SDK** (`bitwarden/agent-access`, crates `ap-client`, `ap-cli`, `ap-noise`, `ap-proxy-*`) | Open protocol + CLI/SDK: an agent requests specific logins from a credential provider over a Noise tunnel, just-in-time, with human approval *(vendor)* | An agent reading the whole vault: only approved items are released | The agent process does receive the released value | At the credential provider (the person's Bitwarden client); the value then travels to the agent side | Apache-2.0 → link; closest to our wire for `separated` (ADR-0010); early alpha, check against Vaultwarden | S22, S23 |
| **Bitwarden sdk-internal** | Bitwarden client core (crypto, vault sync) | As any Bitwarden client | As any Bitwarden client | In the process that links it | GPL-3.0 *or* Bitwarden SDK License → link under GPL-3.0 only; heavy, pin a version | S16 |
| **Bitwarden MCP server** | MCP tools over a vault | Nothing against the model: values flow to it; Bitwarden itself advises a local LLM | The model and its provider | In the MCP server process, then in the model's context | GPL-3.0 → can run, but do not: a list of tools we must not expose | S24 |
| **`bw` CLI** | Official Bitwarden CLI, used by `secret-fill` today | Disk theft (local data encrypted) | Anyone with the `BW_SESSION` key reads the whole vault | In the Node process | GPL-3.0 → run as a subprocess during the cut-over (ADR-0010) | S2 |
| **rbw** | Unofficial Bitwarden CLI with an agent daemon holding keys in memory, unlock via pinentry | Disk theft; re-typing the password | Same-user processes that can talk to the agent socket | In `rbw-agent` | MIT → copy code; model for our client (ADR-0010) | S25 |
| **1Password Secure Agentic Autofill** (10.2025; Unified Access 03.2026; "1Password for Claude" 07.2026) | Agent gets metadata and success/failure, values never; human approves each request by default; Noise-encrypted device↔extension link *(vendor)* | The model and its provider: values go from the app to the page, not to the agent | The page that receives the fill; malware on the device | In the 1Password app; plaintext only in the filled field | Proprietary → reference for UX and rules only | S26, S27, S28 |
| **Infisical Agent Vault** | HTTP credential proxy + vault for agents (Claude Code, Hermes, OpenClaw…); meant to run on a separate machine from the agents *(README)* | An agent exfiltrating keys: it never holds them, the proxy calls allowed hosts | Abuse of the proxy within allowed hosts; anyone controlling the proxy host | In the proxy/vault host | MIT (server MIT except `ee/`) → copy; reference for the proxy pattern | S29, S30 |
| **Fly.io tokenizer** | Stateless proxy: a sealed (encrypted to the proxy's key) secret in a header is decrypted and injected; requests without a sealed secret blocked | An agent or app that holds only sealed tokens: useless outside the proxy and its allowed hosts | Requests through the proxy to allowed hosts; the proxy's private key holder | Only inside the tokenizer | Apache-2.0 → port the design or code; model for service keys (ADR-0005) | S31, S32 |
| **CyberArk Secretless Broker** | Connection broker: the app gets a socket, the broker holds the credential | An app leaking credentials it never had | Abuse of the open connection | In the broker | Apache-2.0 → idea only (slow project) | S33 |
| **keyward**, **agent-secret-broker**, **credential-broker**, **ucanrun**, **AgentCordon**, **AgentSecrets** | Small 2026 brokers for coding agents: name/handle requests, per-use approval (OS prompt, phone, Telegram), injection, redaction | The model seeing values, mostly via handles and redaction | A same-host agent with the broker's user rights or root | In the broker process | Mostly MIT → copy small pieces; none is a person's password manager or has a Mini App | S34 |
| **Hermes secret sources / browser_vault** | Keys from Bitwarden SM, 1Password, any CLI at process start; browser logins by handle, "never expose a model-facing tool that returns a password" | The model seeing values | The Hermes process, which holds them in its environment | In the Hermes process | MIT → the rule we adopt verbatim; a Hermes plug-in is our route to "optional for external agents" | S35 |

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

## 5. What the threat models say together

- Every product decrypts in exactly one kind of place: the person's client (Bitwarden, 1Password, Proton
  Pass, Passbolt, KeePassXC), a server after unseal (OpenBao, Connect), or a proxy (tokenizer, Agent Vault).
  None of them protects a value from root on the host where it is decrypted. This is the same limit
  ADR-0003 states for `co-located`. (Superseded: ADR-0003 now keeps the keys on the owner's phone; see
  [telegram-approval](telegram-approval.md).)
- The products that keep values from an agent do it by moving decryption out of the agent's process
  (fill from the app, inject in a proxy) and releasing per item with approval, not by stronger ciphers.
- Every machine-access design (service accounts, Connect, Secrets Manager, sops) reduces to "a scoped token
  or key decrypts its scope". Our equivalent is one consumer identity per release path, journaled.
- Client-side encryption with a memory-hard or slow KDF is the norm for a person's store; an own format
  would have to reach the same bar with no benefit (ADR-0012).

## 6. Recommendations (input for the ADRs)

1. Do not build a store: Vaultwarden stays the backend (Bitwarden protocol, client-side encryption), reached
   by a Rust client (`rbw`-style or Bitwarden SDK under GPL-3.0; evaluate Bitwarden Agent Access as the
   wire). Storage and encryption at rest: ADR-0012.
2. Three release paths only: fill (owner logins), inject proxy (service API keys, tokenizer-style), process
   release to a named consumer (runtime tokens). No tool returns a value to the model.
3. Handles are URIs in the style of `op://` and `pass://` (ADR-0004), resolved only by the broker.
4. Owner reveal only in the Mini App, with a second factor; PIN first, biometrics later.
5. State the trust boundary honestly: with a root agent on the same host this is protection against
   accidents and injected tool use, not against the agent; real separation is a separate host/VM or device.
6. age (rage crate) for what Stash itself must keep at rest outside Vaultwarden: backups and sealed
   service tokens.
7. Licence policy: AGPL-3.0-only for us; allow Apache-2.0/MIT/BSD/MPL-2.0/GPL-3.0 dependencies; refuse BSL,
   the Bitwarden SDK License and proprietary SDKs.

## Sources

1. S1 Vaultwarden: <https://github.com/dani-garcia/vaultwarden>
2. S2 Bitwarden clients and CLI: <https://github.com/bitwarden/clients>
3. S3 Bitwarden KDF and white paper: <https://bitwarden.com/help/kdf-algorithms/> ·
   <https://bitwarden.com/help/bitwarden-security-white-paper/>
4. S4 1Password security: <https://1password.com/security>
5. S5 1Password security design (2SKD, PBKDF2 650 000): <https://agilebits.github.io/security-design/deepKeys.html>
6. S6 Proton Pass security: <https://proton.me/pass/security>
7. S7 Proton Pass repositories (GPL-3.0): <https://github.com/protonpass>
8. S8 Proton Pass CLI: <https://github.com/protonpass/pass-cli> · <https://protonpass.github.io/pass-cli/>
9. S9 Passbolt API (AGPL-3.0): <https://github.com/passbolt/passbolt_api>
10. S10 Passbolt CLI (MIT): <https://github.com/passbolt/go-passbolt-cli>
11. S11 KeePassXC: <https://github.com/keepassxreboot/keepassxc>
12. S12 KeePassXC docs: <https://keepassxc.org/docs/>
13. S13 1Password secret references, `op run`, `op inject`: <https://www.1password.dev/cli/secret-references/>
14. S14 1Password service accounts: <https://www.1password.dev/service-accounts/>
15. S15 1Password Connect: <https://www.1password.dev/connect/> · <https://github.com/1Password/connect>
16. S16 Bitwarden SDKs: <https://github.com/bitwarden/sdk-internal> · <https://github.com/bitwarden/sdk-sm>
17. S17 sops (MPL-2.0, CNCF Sandbox): <https://github.com/getsops/sops>
18. S18 age (BSD-3-Clause): <https://github.com/FiloSottile/age>
19. S19 age format: <https://c2sp.org/age>
20. S20 rage (Apache-2.0 OR MIT): <https://github.com/str4d/rage>
21. S21 OpenBao and HashiCorp Vault: <https://github.com/openbao/openbao> · <https://github.com/hashicorp/vault>
22. S22 Bitwarden Agent Access: <https://github.com/bitwarden/agent-access> ·
    <https://bitwarden.com/blog/introducing-agent-access-sdk/>
23. S23 Agent Access crate metadata: <https://docs.rs/crate/ap-cli/0.6.1/source/Cargo.toml>
24. S24 Bitwarden on agentic AI and the MCP server:
    <https://bitwarden.com/blog/how-bitwarden-helps-secure-agentic-ai-access-to-your-credentials/>
25. S25 rbw (MIT): <https://github.com/doy/rbw>
26. S26 1Password agentic autofill: <https://1password.com/blog/closing-the-credential-risk-gap-for-browser-use-ai-agents>
27. S27 1Password Unified Access: <https://1password.com/press/2026/mar/1password-unified-access>
28. S28 1Password for Claude: <https://1password.com/press/2026/july/1password-for-claude>
29. S29 Infisical Agent Vault: <https://github.com/Infisical/agent-vault>
30. S30 Infisical blog: <https://infisical.com/blog/agent-vault-the-open-source-credential-proxy-and-vault-for-agents>
31. S31 Fly.io tokenizer: <https://github.com/superfly/tokenizer>
32. S32 Fly.io blog: <https://fly.io/blog/tokenized-tokens/>
33. S33 CyberArk Secretless Broker: <https://github.com/cyberark/secretless-broker>
34. S34 Small brokers: <https://github.com/huydnd/ucanrun> · <https://github.com/agentcordon/agentcordon> ·
    <https://github.com/arturayupov/keyward> · <https://github.com/NathanielInman/credential-broker> ·
    <https://github.com/KromaITSTL/agent-secret-broker> · <https://github.com/the-17/agentsecrets>
35. S35 Hermes secret sources and browser_vault (MIT): earlier survey, 2026-11-20
36. Telegram Mini Apps (BiometricManager 7.8, SecureStorage/DeviceStorage 9.0): <https://core.telegram.org/bots/webapps>
