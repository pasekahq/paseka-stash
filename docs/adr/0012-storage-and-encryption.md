# ADR-0012: Storage and encryption: Bitwarden protocol over Vaultwarden, Argon2id, nothing plaintext at rest

Status: Proposed
Date: 2026-11-29

## Context

- ADR-0002 decides that sekretnitsa is not a store and sits over a Bitwarden-compatible server;
  ADR-0010 picks the client. Neither says how values are encrypted, which KDF protects them, what
  sekretnitsa itself keeps on disk, or how the broker unlocks after a reboot. This ADR does.
- Bitwarden protocol: the client derives a master key from the master password and the account
  e-mail (salt) with the account KDF, PBKDF2-SHA256 600 000 iterations by default or Argon2id
  (Bitwarden KDF page); a stretched key decrypts the user's symmetric key, which encrypts every
  item (AES-256-CBC + HMAC-SHA256 for v1 accounts, XAES-GCM for v2). Item names, URIs, fields and
  attachment names are ciphertext on the server; the e-mail, public keys and administrative data
  (dates, counts, IPs) are not ([landscape](../research/landscape.md), S1–S3).
- Organisations and collections: an organisation has its own symmetric key, shared with each
  member encrypted to that member's public key. A member decrypts only the collections it is
  granted. Vaultwarden supports organisations without a paid plan.
- What else sekretnitsa must keep: the broker's ability to decrypt after a restart, sealed
  service tokens for the injecting proxy (ADR-0005), the release journal (ADR-0007, never values),
  a local copy of the encrypted vault for offline use, and backups.
- Threat model (ADR-0003): in `co-located` an agent with root can read anything on the host,
  including the broker's memory. At-rest encryption there protects against disk and backup theft
  and accidental copies, not against the agent.
- Survey (landscape, section 5): every store decrypts in one place and none protects plaintext
  from root on that host; client-side encryption with a slow or memory-hard KDF is the norm.

## Decision

1. **Store.** Values live only in Vaultwarden and are encrypted by the Bitwarden client protocol.
   sekretnitsa speaks that protocol (ADR-0010) and never writes its own value store.
2. **Two vault identities.** The owner's personal vault holds owner-only items (2FA recovery
   codes, documents, cards, anything never released to an agent). Items the broker may release
   go into a dedicated organisation with collections per release path (fill, inject, process).
   The broker logs in as its own Vaultwarden user, a member of that organisation only, so it
   cannot decrypt the owner's personal vault even with full control of the broker process.
3. **KDF.** Both accounts use Argon2id with memory 64 MiB, 3 iterations, parallelism 4, set at
   account creation (broker) and by a KDF change (owner). PBKDF2 is accepted only while a client
   in use lacks Argon2id. The KDF never runs in the Mini App; it runs where the account is unlocked.
4. **Unlocked keys.** The broker's decrypted keys live only in memory: locked pages (`mlock`),
   zeroised on drop, core dumps disabled (`PR_SET_DUMPABLE` 0, `LimitCORE=0`), no swap of those
   pages. No plaintext value or decrypted key is ever written to disk, logs, the journal or crash
   reports.
5. **Unlock after reboot.** The broker starts locked and unlocks in one of two modes, chosen per
   install and shown in status:
   - `owner-unlock` (default): after the second factor, the owner enters the broker account's
     master password in the Mini App's unlock field (autofilled from the owner's own Bitwarden app,
     where it is kept as a personal item). It goes to the broker over the Mini App's server-side
     channel, is used for the KDF and dropped; it is never stored. Until then every release
     returns "locked".
   - `sealed-unlock`: the broker's master password is sealed with `systemd-creds` (bound to TPM2
     when the host has one, otherwise to the host key) and passed with `LoadCredential=`. Unlocks
     unattended; anyone with root on the host can unseal it.
6. **Local cache.** The broker keeps the Bitwarden sync data as the server sent it (ciphertext),
   in a file readable only by the `sekretnitsa` service user. It is never re-encrypted in an own
   format and never decrypted to disk.
7. **Sealed service tokens.** Tokens for the injecting proxy (ADR-0005) are stored in the vault
   like any item; when the proxy needs an offline form, they are age-encrypted (X25519, rage
   crate) to the proxy's key, which is itself a `LoadCredential=` credential.
8. **Journal.** The release journal holds no values (ADR-0007). It is a SQLite file owned by the
   service user, append-only with a hash chain over entries for tamper evidence. It is not
   encrypted beyond the host's disk encryption; its metadata (which handle, when, which consumer)
   is sensitive and is covered by the same backup rule.
9. **Backups.** Vaultwarden's database and attachments, the journal and sekretnitsa's config
   leave the host only as age files encrypted to an offline owner key (a hardware token through
   an age plugin, or a printed key kept offline), plus an encrypted Bitwarden export kept with
   them. Vaultwarden's own server secrets (JWT signing key, admin token as an Argon2 PHC hash)
   stay in its data directory, readable only by its service user, and are part of the backup.
10. **Transport.** The broker reaches Vaultwarden over TLS, or a Unix socket in `co-located`.
    In `separated` the agent reaches the broker only over the release API (ADR-0003), never the
    vault.

## Options considered

- **Vaultwarden + Bitwarden protocol (recommended).** Client-side encryption audited by others,
  working phone and browser clients, organisations for least privilege, already holds the owner's
  data. Costs: we follow Bitwarden's protocol and KDF changes; the e-mail and admin metadata are
  plaintext on the server.
- **Own format** (for example SQLite with XChaCha20-Poly1305 per item, key from Argon2id). Full
  control and minimal metadata, but a new crypto surface to get right, no phone or browser
  clients, a migration away from working data. Not taken.
- **age or sops files** (values sealed to recipients, kept in git or on disk). Simple, auditable,
  good for machines; no phone client, no sharing UI, no autofill, no per-item revocation. Taken
  only for backups and sealed tokens (decisions 7 and 9).
- **KeePassXC / KDBX file.** Mature open format with Argon2 and a browser fill protocol; no
  server, so sync, phone access and sharing with the broker are file-sync problems. Fallback
  export format only.
- **Passbolt.** AGPL-3.0, per-recipient OpenPGP encryption fits "one item for one consumer"; but
  team-oriented PHP server, no Bitwarden clients, migration of all data. Not taken.
- **OpenBao.** Seal/unseal and leases are good ideas; a server store built for many machines is
  too heavy for one owner and has no person-facing clients. Not taken.
- **Hosted (1Password, Proton Pass, Bitwarden cloud).** Strong designs (2SKD, E2E), but data and
  availability with a third party; 1Password is proprietary; Proton Pass cannot be self-hosted.
  Not taken; Bitwarden cloud stays possible because the protocol is the same.
- **One vault identity** (broker unlocks the owner's own account). Simpler, but then the broker
  process can decrypt everything, recovery codes included. Not taken (decision 2).

## Consequences

- The owner moves releasable items into the organisation once; owner-only items stay where they
  are. Bitwarden apps on the phone keep showing both.
- A full compromise of the broker in `co-located` exposes the organisation's items, not the
  personal vault. Root on the host while the owner's own client is unlocked there still exposes
  everything (ADR-0003, A5).
- `owner-unlock` means secrets are unavailable after every reboot until the owner taps the Mini
  App; `sealed-unlock` trades that for root-readable unattended unlock.
- Changing the owner's KDF logs out all Bitwarden clients once and needs clients with Argon2id
  support.
- Restore is tested: CI or a scheduled job decrypts a backup with a test key and checks it opens.
- Not covered: a malicious Vaultwarden server or web vault, a compromised owner device, Telegram
  seeing a revealed value (ADR-0003, out of scope).

## Questions for the owner

1. Confirm the store: Vaultwarden with the Bitwarden protocol, not an own format, KeePassXC file
   or age/sops files?
2. Agree to split the vault: owner-only items stay personal, releasable items move to an
   organisation the broker's own account can read? Which item kinds are releasable?
3. Switch the owner's account KDF to Argon2id (64 MiB, 3 iterations, parallelism 4), which logs
   out every client once?
4. Unlock after reboot: `owner-unlock` from the Mini App (default) or `sealed-unlock` unattended?
   Or `owner-unlock` for logins and `sealed-unlock` only for service tokens?
5. Offline backup key: a hardware token (which one) or a printed key, and where is it kept?
