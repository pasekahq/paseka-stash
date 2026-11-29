# ADR-0006: Owner access and approvals: a confirmer Mini App with a key on the phone

Status: Proposed
Date: 2026-11-29

## Context

- The owner talks to the assistant in Telegram and wants a Mini App to see secrets and approve
  their use from the phone. Biometrics are optional: the owner turns them on if wanted.
- ADR-0003 makes the agent the adversary and requires that no key able to decrypt a value is on
  its host. So the phone must hold the key, and the code that touches it must not be the agent's.
- Facts from [telegram-approval](../research/telegram-approval.md):
  - whoever holds a bot's token chooses the URL its menu button and `web_app` buttons open, and
    can make its bot a manager of new bots and read their tokens;
  - the main Mini App and direct-link app URLs are set in BotFather only;
  - Mini App SecureStorage (Keychain on iOS, Keystore on Android) and the BiometricManager token
    are kept per account and bot, not per URL, and the Bot API cannot read them; SecureStorage
    reads need no presence check, the biometric token needs biometrics (iOS allows the
    passcode);
  - Telegram Desktop and the web clients have neither;
  - signed `initData` is genuine but binds to no action and can be minted by any session of the
    account; HMAC-checked `initData` can be forged with the token;
  - a `startapp` parameter carries up to 1024 characters (`A-Z a-z 0-9 _ -` and `=`) into a
    main or direct-link Mini App (measured on a main Mini App, L9); menu and keyboard buttons
    carry none (L10); a bot `start` parameter carries up to 64 characters back (L11);
  - public IPFS gateways differ: some refuse plain HTTP clients, one CDN in front of a gateway
    changed the bytes, and the one that served them unchanged did so as a path gateway with a
    strict CSP (L12).
- The earlier version of this ADR served the Mini App from Stash on the agent's host and kept a
  PIN hash there. Against the agent both are decorative.

## Decision

1. **Confirmer bot.** The owner creates a separate bot in BotFather from the personal account.
   It is never created through the agent's bot (a managed bot's token is readable by its
   manager). Its token never reaches the agent's host; the install never asks for it. It has no
   back end and needs none: it exists to own a Mini App and that Mini App's device storage.
2. **Pinned code.** The confirmer's direct-link Mini App URL, set in BotFather, points at a
   content-addressed release (an IPFS CID through a gateway) of a static app built
   reproducibly from a signed tag of this repository. New code means a new URL, which only the
   owner sets, after the release's hash is published. The gateway is a trust root: it must serve
   the bytes unchanged, and a subdomain gateway (one origin per CID) is preferred to a path
   gateway. The app ships all its code itself, Telegram's script included, with no inline
   script, so it runs under a CSP of `default-src 'self'`; it never navigates away and never
   loads remote code. The same-origin protection of Mini Apps is never turned off.
   Alternative: a static host under an account whose credentials are never on the agent's host
   (question 2).
3. **Phone key.** On first open the Mini App makes an X25519 key pair on the phone. Biometrics
   are optional:
   - By default the private key goes into SecureStorage, wrapped under a key derived from a
     local PIN. An approval is the PIN and a tap; no biometrics are asked for.
   - In the Mini App's settings the owner can turn biometrics on. The same private key is then
     kept as the BiometricManager token (Secure Enclave on iOS, a biometric Keystore key on
     Android), and an approval is a biometric check and a tap. Turning biometrics off moves it
     back under the PIN. Neither step makes a new key.

   The public key is shown as a short fingerprint; the owner compares it with the one the broker
   reports before the first item is wrapped to it.
4. **Approval is unwrapping, not a yes.** A release request carries the item's wrapped key
   (ADR-0012), a one-time public key made by the broker for this request, a request id and the
   agent's stated purpose. The Mini App unlocks the phone key, opens the wrap, shows the item's
   name from inside the wrap (bound at wrap time) next to the purpose, marked as the assistant's
   words, and on the owner's tap returns the item key encrypted to the one-time key and bound to
   the request id. A refused or unopened request returns nothing.
5. **Transport inside Telegram.** The agent's bot sends a button with
   `https://t.me/<confirmer>/<app>?startapp=<request>`; the Mini App answers with
   `openTelegramLink("https://t.me/<agent-bot>?start=<answer>")`. The request must fit the
   1024 characters of `startapp`. The answer is the 32-byte item key sealed with an AEAD key
   derived from the phone key, the one-time key and the request id: 48 bytes with the tag, 64
   base64url characters, the limit of `start`. The broker needs no public endpoint. An install
   with an HTTPS endpoint may carry larger payloads (a document to reveal) by `fetch` instead.
6. **Reveal.** Owner-only items and reveals are decrypted in the Mini App on the phone and never
   sent to the host in plaintext. The value is hidden by default, shown on tap, hidden again
   after a short timeout; copy clears the clipboard after a timeout where the platform allows.
7. **Adding items.** The owner types a new value into the Mini App; it is encrypted on the phone
   to the item key and wrapped to the phone key and the recovery key. The host gets ciphertext
   only.
8. **`initData` is not trusted for anything.** It may be checked with Telegram's Ed25519 key to
   show the owner's name; it never authorises a release.
9. **Key ceremonies.** The Mini App never imports or replaces the phone key because of a bot
   message. A new phone key (new phone, lost data) is made only by the owner's recovery ceremony
   with the offline key (ADR-0012), started from the Mini App's own settings.
10. **Clients.** Approvals and reveals work on Android and iOS. Desktop and web clients see a
    notice that the key lives on the phone.

## Options considered

- **Mini App of the agent's own bot, served from its host** (earlier version). The agent serves
  the code and holds the token; its pages can read its bot's storage. Not taken.
- **Mini App of the confirmer bot on a host the owner's tokens can write** (for example Pages of
  the owner's GitHub account). The assistant uses those tokens, so it can change the code. Not
  taken.
- **HTML widget as the key holder** (Bot API 10.4). Telegram keeps the code fixed after sending,
  runs it with no network and keeps `localStorage` per message on the device; requests to the
  bot (64 bytes) and chat data (1024 bytes) fit this protocol, and no hosting is needed. But the
  key is in ordinary app storage, not hardware-backed, and is lost with "Clear cache"; there is
  no keyboard; the widget must be sent by the agent's bot, so its code has to be checked when it
  is sent; the feature is new and untried on a phone. Kept as the candidate for a phone test
  (question 3).
- **CloudStorage for the key.** Telegram's servers, plain JSON, readable by any session of the
  account. Not taken.
- **PIN checked on the host** (earlier version). Root skips the check. Not taken.
- **Telegram wallet `signData` as the approval.** A native window shows the text and the key is
  on the device, but a signature cannot unwrap a key. Possible later as a signed journal entry.
- **Passkeys in an external browser.** Off Telegram; a WebAuthn assertion is also a signature,
  not a decryption. Not taken for v1.
- **Reveal in chat after a code.** The value stays in chat history and on Telegram's servers.
  Not taken.

## Consequences

- No second server and no public endpoint; the trust is in the phone, Telegram and a pinned
  release.
- Each code update of the Mini App is a deliberate step by the owner in BotFather.
- The owner keeps one more bot, with no server behind it.
- The owner's Bitwarden apps show wrapped items as ciphertext; they are read through the Mini
  App.
- A lost phone or wiped Telegram data needs the recovery key; there is no cloud copy of the
  phone key by design.
- Telegram sees Mini App traffic metadata and renders revealed values (ADR-0003, A14).

## Questions for the owner

1. Resolved on 2026-11-29: biometrics are optional. By default the phone key is unlocked with a
   local PIN and a tap; the owner turns biometrics on in the Mini App's settings if wanted
   (decision 3).
2. Code host: content-addressed (an IPFS gateway that serves the bytes unchanged; which one, given
   L12) or a static host under a separate account with no credential on the assistant's host?
3. Test the widget variant on the phone before choosing (a short test the owner runs once)?
