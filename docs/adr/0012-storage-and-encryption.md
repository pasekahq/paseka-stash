# ADR-0012: Storage and encryption: Bitwarden protocol over Vaultwarden, Argon2id, nothing plaintext at rest

Status: Proposed
Date: 2026-11-29

## Context

- ADR-0002 decides that Stash is not a store and sits over a Bitwarden-compatible server;
  ADR-0010 picks the client. Neither says how values are encrypted, which KDF protects them, what
  Stash itself keeps on disk, or how the broker unlocks after a reboot. This ADR does.
- Bitwarden protocol: the client derives a master key from the master password and the account
  e-mail (salt) with the account KDF, PBKDF2-SHA256 600 000 iterations by default or Argon2id
  (Bitwarden KDF page); a stretched key decrypts the user's symmetric key, which encrypts every
  item (AES-256-CBC + HMAC-SHA256 for v1 accounts, XAES-GCM for v2). Item names, URIs, fields and
  attachment names are ciphertext on the server; the e-mail, public keys and administrative data
  (dates, counts, IPs) are not ([landscape](../research/landscape.md), S1–S3).
- Organisations and collections: an organisation has its own symmetric key, shared with each
  member encrypted to that member's public key. A member decrypts only the collections it is
  granted. Vaultwarden supports organisations without a paid plan.
- What else Stash must keep: the broker's ability to decrypt after a restart, sealed
  service tokens for the injecting proxy (ADR-0005), the release journal (ADR-0007, never values),
  a local copy of the encrypted vault for offline use, and backups.
- Threat model (ADR-0003): the agent is the adversary and may be root on its host, so it can
  read anything there, including the broker's memory and any password that unlocks a vault
  account on the host. Bitwarden encryption alone therefore protects against disk and backup
  theft and accidental copies, not against the agent. ADR-0003 requires that no key able to
  decrypt a value is on the host at rest; the owner's phone holds it (ADR-0006).
- Survey (landscape, section 5): every store decrypts in one place and none protects plaintext
  from root on that host; client-side encryption with a slow or memory-hard KDF is the norm.

## Decision

1. **Store.** Values live only in Vaultwarden and are encrypted by the Bitwarden client protocol.
   Stash speaks that protocol (ADR-0010) and never writes its own value store.
2. **Two vault identities.** The owner's personal vault holds owner-only items (2FA recovery
   codes, documents, cards, anything never released to an agent). Items the broker may release
   go into a dedicated organisation with collections per release path (fill, inject, process).
   The broker logs in as its own Vaultwarden user, a member of that organisation only, so it
   cannot decrypt the owner's personal vault even with full control of the broker process.
3. **KDF.** Both accounts use Argon2id with memory 64 MiB, 3 iterations, parallelism 4, set at
   account creation (broker) and by a KDF change (owner). PBKDF2 is accepted only while a client
   in use lacks Argon2id. The account KDF never runs in the Mini App; it runs where the account is
   unlocked. The Mini App's only KDF is the one for its local PIN (ADR-0006, decision 3).
4. **Phone-key envelope.** Inside each releasable item, the value field holds an envelope, not
   the value: the value encrypted with its own random item key (XChaCha20-Poly1305, the item's
   id and name as associated data), and that item key wrapped twice: to the phone's X25519 key
   (HPKE base mode, with the item's id and name sealed in the wrap so the phone shows them,
   ADR-0006) and to the offline recovery key (age X25519, decision 10). The
   Bitwarden layer around it stays for storage, sync and at-rest protection.
5. **Unlock per operation.** The broker never holds a key that opens more than one item. For a
   release it makes a one-time X25519 key, asks the phone (ADR-0006), receives the item key
   encrypted to that one-time key, decrypts the value in locked memory (`mlock`,
   `MADV_DONTDUMP`), uses it, and zeroises the value, the item key and the one-time key. Core
   dumps are off (`PR_SET_DUMPABLE` 0, `LimitCORE=0`); swap is off or encrypted with a key made
   at boot. No plaintext value or item key is ever written to disk, logs, the journal, crash
   reports, a process's arguments or its environment. The only exception is the owner's time
   window (ADR-0009).
6. **Vault account unlock.** Because the broker's Vaultwarden account yields only envelopes, its
   master password may be sealed with `systemd-creds` and passed with `LoadCredential=`; the
   broker unlocks it unattended after a reboot. Root on the host can unseal it and gets item
   names and ciphertext, which ADR-0003 already treats as known to the agent.
7. **Local cache.** The broker keeps the Bitwarden sync data as the server sent it (ciphertext),
   in a file readable only by the `paseka-stash` service user. It is never re-encrypted in an own
   format and never decrypted to disk.
8. **Sealed service tokens.** Tokens for the injecting proxy (ADR-0005) are stored in the vault
   like any item; when the proxy needs an offline form, they are age-encrypted (X25519, rage
   crate) to the proxy's key, which is itself a `LoadCredential=` credential. Root on the host can
   read that key, so for always-running services this is accident protection only (ADR-0003,
   ADR-0005); per-use grants go through the phone (decision 5).
9. **Journal.** The release journal holds no values (ADR-0007). It is a SQLite file owned by the
   service user, append-only with a hash chain over entries for tamper evidence. Each entry body
   (which item, when, which consumer) is encrypted to the phone key and to the recovery key; the
   host keeps only the chain, the entry ids and times. So the host has a tamper-evident chain
   without a readable list of past releases (ADR-0013); the owner reads the journal in the Mini
   App. It is covered by the same backup rule.
10. **Backups.** Vaultwarden's database and attachments, the journal and Stash's config
    leave the host only as age files encrypted to an offline owner key (a hardware token through
    an age plugin, or a printed key kept offline), plus an encrypted Bitwarden export kept with
    them. The same offline key is the recovery key of decision 4: with it the owner re-wraps every
    item key to a new phone key after losing the phone or Telegram's local data. Vaultwarden's
    own server secrets (JWT signing key, admin token as an Argon2 PHC hash) stay in its data
    directory, readable only by its service user, and are part of the backup.
11. **Transport.** The broker reaches Vaultwarden over TLS or a Unix socket. Requests to the
    phone and answers travel as Telegram links (ADR-0006). In an optional `separated` install
    (ADR-0003) the agent reaches the broker only over the release API, never the vault.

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
  only for backups and sealed tokens (decisions 8 and 10).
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
- **Broker keeps the organisation unlocked in memory** (the earlier version, with
  `owner-unlock` after a reboot or `sealed-unlock`). Root on the host reads that memory and gets
  every releasable value. Not taken (decisions 4 and 5).
- **One vault identity** (broker unlocks the owner's own account). Simpler, but then the broker
  process can decrypt everything, recovery codes included. Not taken (decision 2).

## Consequences

- The owner moves releasable items into the organisation once; owner-only items stay where they
  are. Bitwarden apps on the phone keep showing both.
- A full compromise of the broker or of root on the host exposes item names and ciphertext, not
  values: every value needs the phone. Values the owner approves for use on the host are exposed
  to an agent that is malicious during that use (ADR-0003, decision 7). The owner's personal
  vault is never unlocked on the host.
- The broker restarts unattended (decision 6); values stay unavailable without the phone.
- The owner's Bitwarden apps show releasable items as envelopes; the Mini App reads them.
- Losing both the phone key and the offline key loses the releasable items. The owner-only
  personal vault is not affected.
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
4. Agree to the phone-key envelope inside items (decision 4), with values read through the Mini
   App instead of the Bitwarden apps for releasable items?
5. Offline backup key: a hardware token (which one) or a printed key, and where is it kept?
