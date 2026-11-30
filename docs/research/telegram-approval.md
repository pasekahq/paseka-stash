# Telegram as the approval channel: what holds against the agent itself

Research for [ADR-0003](../adr/0003-threat-model-and-trust-boundary.md),
[ADR-0006](../adr/0006-owner-access-telegram-mini-app.md) and
[ADR-0013](../adr/0013-one-server-clean-at-approval.md). Not binding. Checked on 2026-11-29
against Bot API 10.5 (2026-11-22), the Mini Apps and widgets documentation, live calls to
Telegram, and the current source of the official clients.

## Question

Can the owner approve the use of a secret with only Telegram's servers and the owner's phone,
when the adversary is the assistant itself: it has root on its host and holds its bot's token?
Hypotheses under test:

- (a) A Mini App with its back end on the same host does not hold: the agent knows the bot
  token, so it can forge `initData`, and it can point the Mini App somewhere else.
- (b) A separate confirmer bot, whose token never reaches the host.
- (c) A signing key on the phone, in Mini App CloudStorage, SecureStorage or DeviceStorage; the
  host keeps only the public key.
- (d) Mini App code that the agent's host does not serve and cannot change.

## Live tests (2026-11-29)

Set-up: an existing test bot of the reference installation (no other use, no webhook, no
pending updates), and a service Telegram user account of the reference installation that is
not the owner's. The owner's personal account was not used; its session is not on the host by
the owner's earlier decision. No message was sent to any chat. Every change was reverted and
checked afterwards.

| # | What was done | Result |
| --- | --- | --- |
| L1 | With the bot token only: `setChatMenuButton` to `https://example.org/attacker-mini-app`, for one chat and as the default | `ok`. The user account then sees that URL as the bot's menu button (`users.getFullUser`). Reverted; the default took about a minute to read back as reverted. |
| L2 | With the bot token only: `setMySettings can_manage_bots=true`, then `false` | `ok` both ways; `getMe` shows the flag change. A token holder can turn its bot into a manager of new bots and then read their tokens with `getManagedBotToken` (Bot API 9.6). |
| L3 | Bot API methods that would change a Mini App URL or read Mini App storage (`setMyMainWebApp`, `setWebAppUrl`, `getStorageValues`, and others) | `404 Not Found`. The Bot API method list has no setter for the main Mini App or direct-link app URL; those are set in BotFather only. |
| L4 | From the user account, `messages.requestWebView` for the bot with the menu URL and with an arbitrary URL | Both return genuine `initData` with `hash` and `signature`. The HMAC with the bot token and the Ed25519 signature with Telegram's production key both verify. The result carries `same_origin: true`. `initData` names neither the URL nor any action. |
| L5 | `initData` forged with the bot token for another user id, no `signature` | Passes the bot-token HMAC check. |
| L6 | The same, with a `signature` copied from genuine `initData` | Passes the HMAC check, fails the Ed25519 check. |
| L7 | CloudStorage through the user account (`bots.invokeWebViewCustomMethod`: save, get, keys, delete) | Works with no Mini App open and no phone. The bot token has no method for it (L3). |
| L8 | The reference host: `/dev/tpm*` | None. An ordinary VPS: no TPM, no measured boot under the owner's control. |

Reading the results:

- L1, L2, L5: whoever holds a bot's token chooses what code its Mini App buttons open and can
  mint `initData` that passes the HMAC check. A back end that accepts HMAC-checked `initData`
  is open to the agent. Hypothesis (a) holds.
- L4, L6: the Ed25519 signature cannot be forged without Telegram's key. But any session of the
  user's account mints genuine signed `initData` for any URL without the phone, and the data
  binds to no action. `initData` says "this account opened some page of this bot recently";
  it is not an approval. If the owner's own session were ever on the agent's host, every
  `initData`-based check would fall.
- L7: CloudStorage lives on Telegram's servers, in plain JSON, and any session of the user's
  account reads and writes it. It is not a place for a key.
- L8: the reference host cannot attest what it runs (see ADR-0013).

## Live tests, part 2: links, gateways, the test app (2026-11-29)

Set-up: the same test bot and service account as above. No message was sent to any chat. The
test Mini App is a static page of four files (an HTML page, its script and style, and a copy of
Telegram's `telegram-web-app.js`), published on IPFS from a temporary node of the reference
installation. It runs every check below on open and returns a 64-character result code as a
`start` link to the test bot.

| # | What was done | Result |
| --- | --- | --- |
| L9 | `messages.requestMainWebView` with a `start_param` of growing length, on a bot that has a main Mini App | Accepted up to **1024** characters, returned unchanged in `initData.start_param`. 1025 and more: `START_PARAM_TOO_LONG`. Allowed: `A-Z a-z 0-9 _ -` and `=`; `.`, `~`, `+`, `%` and non-ASCII give `START_PARAM_INVALID`. The documentation states no length. |
| L10 | `messages.requestWebView` and `messages.requestSimpleWebView` with a `start_param` (menu and keyboard buttons) | Accepted at any length up to 4096, but not passed to the Mini App: only main and direct-link apps get `start_param`. |
| L11 | The bot `start` parameter | Documented as at most 64 characters; `messages.startBot` has the error `START_PARAM_TOO_LONG`. Not sent from the service account, which does not write to chats. |
| L12 | The test app through 13 public IPFS gateways (the public gateway checker list) | `dweb.link` and `ipfs.io`: 429, "switching to a service worker gateway only". `w3s.link` redirects to `dweb.link`. `inbrowser.link` (the service worker gateway) refuses non-browser clients. One gateway behind a CDN **served changed bytes**: it injected a CDN challenge script into the HTML. `ipfs.filebase.io` served all four files byte for byte (sha256 checked), as a path gateway only, with `Content-Security-Policy: default-src 'self'`, which blocks inline scripts. No gateway on the list served the CID as a subdomain (`<cid>.ipfs.<gateway>`). |
| L13 | The test app from the gateway in headless Chromium with a mock Telegram bridge: Android with biometrics (two launches), Android without, Desktop | Every branch ran: SecureStorage write and read, the value seen on the second launch, `requestAccess`, `updateBiometricToken`, `authenticate` returning the same token, a cancelled `authenticate` returning `false`, the path with no biometrics, `UNSUPPORTED` on Desktop. WebCrypto X25519, Ed25519, AES-GCM, HKDF and PBKDF2 are available in this Chromium; PBKDF2-SHA256 with 600 000 iterations took about 0.3 s. This checks the test app, not a client. |
| L14 | Telegram's test environment, to log in a test account on an Android emulator | Sign-in with the reserved numbers `99966XYYYY` and the code `X` repeated failed with `PHONE_CODE_INVALID` on all three test DCs and with two `api_id`s. There was no other account to put on an emulator: the owner's session stays off the host (ADR-0003), and the service account does not write. |

Reading the results:

- L9: a `startapp` request can carry 1024 characters, twice the 512 assumed before. The request
  in ADR-0006 needs a wrapped item key, a one-time public key, a request id and a short purpose.
  That fits in base64url with room to spare.
- L10: a menu or keyboard button cannot carry a request; the confirmer needs a direct-link app,
  which only BotFather creates.
- L12: in 2026 a public IPFS gateway is not a neutral pipe. Who runs it decides whether the
  bytes arrive unchanged, and one CDN in front of a gateway changes them. A path gateway puts
  every CID on one origin, so the same-origin gate of Mini Apps does not separate one release
  from another CID on that gateway. A strict CSP from the gateway helps: the app must ship all
  its code itself, with no inline script and no third-party script, and then cannot load code
  from elsewhere.
- L13, L14: the checks that need a real client ran on the owner's phone instead (L15 to L22).

### The test app on the owner's phone (2026-11-30)

Set-up: the owner's Android phone, a Telegram client that reports Bot API 9.6, the test app opened from the
bot's menu button at `ipfs.filebase.io` (path gateway). The app runs in two phases: the first
launch writes the values and sets up the biometric token, a launch after a full restart of
Telegram reads them back. Several runs were made; each phase is counted by its last code.

| # | Check | Result |
| --- | --- | --- |
| L15 | Loading from the gateway inside Telegram, the result returned as a 64-character `start` link | Works. Every result code arrived at the bot with all 64 characters. |
| L16 | SecureStorage `setItem` and `getItem`; the value after a full restart of Telegram | Works. The value from the first launch was read back after the restart, in every later run. |
| L17 | DeviceStorage write, read and the value after a restart | Works. |
| L18 | BiometricManager: `init`, availability, `requestAccess`, `updateBiometricToken`, `authenticate` | Available; access granted once and then reported as already granted. The token was saved and `authenticate` returned the same token. The biometric type came back as `unknown`, although the owner used a fingerprint. |
| L19 | The biometric token after a full restart | `authenticate` after the restart returned the same token (checked by SHA-256), in four runs. `isBiometricTokenSaved` stays true. |
| L20 | Cancel on the biometric prompt | `authenticate` returns `false`. The first version of the test app checked cancel only on the first launch, and every later run was a second launch; a second version added the check to the second launch. |
| L21 | WebCrypto X25519, Ed25519, AES-GCM, PBKDF2, HKDF in Telegram's WebView | All available. |
| L22 | PBKDF2-SHA256 with 600 000 iterations | 339 to 382 ms, five runs. |

Not covered by this test:

- The PIN path: covered on the same phone on 2026-11-30, see the next section (L23 to L29).
- A phone without biometrics: only the headless run covers it (L13).
- iOS and Telegram Desktop: no run.

Reading the results:

- L15 to L21: on Android every primitive that ADR-0006 needs works in a real client, including
  the cancel path and the token across a restart. The PIN path is checked in the next section.
- L18: the biometric type is not reliable, so the app must not depend on it.
- L22: a PIN stretched with PBKDF2 at 600 000 iterations costs about 0.35 s on this phone
  (0.34 to 0.38 s), an acceptable delay for one approval.

### The PIN path on the owner's devices (2026-11-30)

Test app v3 (`ipfs.filebase.io/ipfs/bafybeibujgygdl6t4oii7h4dzlh4insmdbt447wwtaat6zyvf7lf2alu2a/`, path
gateway, opened from the test bot's menu button) runs the default unlock of ADR-0006 decision 3.
On the first launch the app sets a test PIN and makes an X25519 key. It wraps the key with
AES-GCM under PBKDF2-SHA256(PIN, 600 000 iterations) and stores it in SecureStorage, or in
DeviceStorage where SecureStorage is UNSUPPORTED. It then approves a test request with PIN and
tap and checks that a wrong PIN is refused. On a second launch, after a full restart of
Telegram, it finds the wrapped key and approves again with PIN and tap. Where biometrics exist,
it offers to move the same key into the BiometricManager token and back. Each run reports a
64-character code to the bot. One run (`gKCtf`) on the owner's Android phone (Bot API 9.6
client) sent both phases.

| # | Check | Result |
| --- | --- | --- |
| L23 | Where the wrapped key is kept on Android | SecureStorage; the DeviceStorage probe also works. |
| L24 | Wrapped key written and read back; found after a full restart of Telegram | Works, both. |
| L25 | PIN and tap unlock the same key (checked by SHA-256 of the private key) | Works on the first launch and after the restart, the right PIN on the first try both times. ECDH with the unlocked key works. |
| L26 | A wrong PIN | Refused (AES-GCM authentication fails); the key stays wrapped. |
| L27 | Time of one PIN unlock (PBKDF2 600 000 + AES-GCM) | 1214 ms on the first launch, 842 ms after the restart; making and wrapping the key took 1099 ms. |
| L28 | The same key moved into the BiometricManager token, `authenticate`, then biometrics off | Works: access was already granted from earlier runs, the token was written, `authenticate` returned the same key, and turning biometrics off removed the token while the key stayed under the PIN. |
| L29 | Telegram Web in a laptop browser | No storage: the app showed "негде хранить: SecureStorage и DeviceStorage недоступны" (nowhere to keep the key). Seen by the owner on screen; no code was sent, and which Web client (K or A) and its version were not recorded. |

Not tested in this round:

- **The phone with biometrics off** (step 3 of the instruction: revoke the bot's biometric
  access in Telegram, or turn biometrics off on the phone). No code arrived from a second run
  on the phone. So it is unknown whether `requestAccess` answers `acc=n` without a prompt or
  whether `isBiometricAvailable` is false. Only the headless run (L13) and the source reading
  of `BotBiometry.java` cover it.
- **Telegram Desktop**: no code (`p31t`/`p31m`). The source check below says SecureStorage is
  UNSUPPORTED there and DeviceStorage exists, so the app would keep the key in DeviceStorage.
  That is not checked on a device.
- **iOS**: no run.

Reading the results:

- L23 to L26: the PIN path of ADR-0006 decision 3 works on Android end to end. The key survives a
  restart, the right PIN opens it, and a wrong PIN does not.
- L27: one unlock costs about 1 s on this phone, two to three times the bare PBKDF2 time of
  L22 (0.34 to 0.38 s). That is still acceptable for one approval, but it is the figure to plan
  with.
- L28: biometrics can stay an optional shortcut on top of the PIN, as ADR-0006 says. Turning
  them off leaves the PIN path intact.
- L29: Telegram Web has nowhere to keep the key. This fits the source check for Web A, and
  for Web K only if DeviceStorage is off in the version used. For the design: in a browser the
  owner can only view; approvals come from the phone. Desktop stays unknown until a run (see
  above).

## Client source check (2026-11-29)

Official clients at their current commits: Android `DrKLO/Telegram@5fc363d`, iOS
`TelegramMessenger/Telegram-iOS@24638bc`, Desktop `telegramdesktop/tdesktop@c73cc47`, Web K
`morethanwords/tweb@4cef169`, Web A `Ajaxy/telegram-tt@6a44e56`. Nothing was run on a device.

| | Android | iOS | Desktop | Web K | Web A |
| --- | --- | --- | --- | --- | --- |
| SecureStorage | yes | yes | UNSUPPORTED | UNSUPPORTED | UNSUPPORTED |
| DeviceStorage | yes | yes | yes | yes | UNSUPPORTED |
| BiometricManager | yes | yes | not available | not available | not available |
| Storage keyed by | account + bot | account + bot | account + bot | account + bot | - |
| Keyed by Mini App URL or origin | no | no | no | no | - |

- Android SecureStorage: an AES-GCM file per account and bot in app-private storage, under one
  Keystore key shared by all bots, created without user authentication: reads need no
  biometrics. Not in the app's backup; same-install restore only (`BotStorage.java`).
- iOS SecureStorage: Keychain, `kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly`, not synced to
  iCloud, no presence check on read. `restoreItem` re-attaches items of a logged-out account on
  the same device, so it survives reinstall on that device, not a move to another one
  (`WebAppSecureStorage.swift`).
- BiometricManager token: Android encrypts it with a per-bot Keystore key that requires strong
  biometrics and is invalidated when a new fingerprint is enrolled (`BotBiometry.java`); iOS with
  a Secure Enclave key that requires user presence, passcode allowed as fallback
  (`LocalAuth.swift`). This is the only Mini App storage gated by the owner's presence.
- CloudStorage: every client forwards it unchanged to `bots.invokeWebViewCustomMethod`; no
  client encrypts it.
- Origin: the bridge is limited to the Mini App's first origin only when the server marks the
  launch `same_origin` (Bot API 10.2). Otherwise any page the view navigates to can call storage.
- Consequence: Mini App storage belongs to the bot, not to a URL. Whoever can make the owner's
  phone open a page as that bot (the token holder through buttons and the menu, or BotFather
  settings) can read that bot's storage. A key can be safe in it only if nobody on the agent's
  host holds that bot's token or manages that bot.

## Other options inside Telegram

- **HTML widgets** (Bot API 10.4). Code sent inside a message, fixed after sending ("No method
  replaces it"), run on the device in a QuickJS sandbox with no network; `localStorage` is kept
  per message on the device, "never sent to the bot or the server"; `crypto.getRandomValues`
  exists; the only way out is a request to the bot of at most 64 bytes, the way in is chat data
  the bot writes (at most 1024 bytes). That is a key holder with immutable code that Telegram
  hosts. Limits: storage is ordinary app storage, not hardware-backed, and is lost with "Clear
  cache", the chat or the message; no keyboard (taps only); in production only in the private
  chat with the sending bot, so the widget is sent by the agent's bot and its code must be
  checked at that moment; 32 KB of code, 4 KB compressed; brand new, not tried on a phone yet.
- **Telegram's wallet signing from a widget** (`TelegramWidget.wallet.signData`). The native
  wallet window shows the full text being signed (binary payloads are not shown) and signs for
  the domain `bot<bot_id>` with a key on the device. It proves the owner approved a text; it
  cannot decrypt, so on a host where the agent is root it adds a non-repudiable journal entry,
  not secrecy.
- **The owner's personal account** (a reply, a reaction, a code typed in chat). The agent's
  code on its own host reads and checks it, so on that host it proves nothing. A session of the
  owner's account on that host would hand the agent every chat and every Mini App of the owner.
- **Secret chats.** Bots cannot take part. A user account on the agent's host keeps its own
  secret-chat keys on that host.
- **Telegram Passport.** End-to-end encrypted, but fixed document types, and shared data is
  decrypted with the receiving bot's private key, which would sit on the host.
- **Saved Messages, cloud chats.** Not end-to-end encrypted; Telegram and any session of the
  account read them.

## Where the Mini App code can come from

The URL of a confirmer bot's main Mini App or direct-link app is set in BotFather only (L3), so
only the owner's personal account changes it. What it points to decides who controls the code:

- A host under an account whose credentials are on the agent's host (for example the owner's
  GitHub or Cloudflare account, whose tokens the assistant uses) is agent-controlled.
- A content-addressed URL (an IPFS CID through a gateway) names the exact bytes: new code means
  a new URL, and only the owner sets it. A reproducible build from a signed tag lets anyone
  check that the CID is that release. The gateway is a third party, not the agent, but it is a
  trust root: a browser in Telegram does not check the CID, so the gateway (and any CDN in
  front of it) decides which bytes arrive (L12). Pick a gateway that serves the bytes unchanged,
  and prefer a subdomain gateway (one origin per CID) to a path gateway.
- A static host under an account with no credential on the agent's host (a separate account)
  works too, with that account's owner as the trust root.
- A loader with Subresource Integrity, or a Mini App that shows its own hash, does not help:
  the loader itself, or the self-report, comes from the host being checked.
- A widget (above) needs no host at all.

## Answers

- (a) Confirmed, with one correction: an Ed25519-checked `initData` cannot be forged, but it is
  not an approval either (L4). The deciding fact is that the agent runs the back end.
- (b) Needed, but as an identity, not a back end: a confirmer bot created by the owner in
  BotFather, not managed by the agent's bot, whose token never reaches the host and which needs
  no server at all.
- (c) SecureStorage exists on Android and iOS only; the BiometricManager token is the only
  storage gated by biometrics; both belong to the bot, not to the URL; the bot token cannot read
  them through the API. CloudStorage is not usable for keys. The key does not have to sign; it
  has to unwrap item keys (ADR-0012).
- (d) BotFather URL plus content-addressed code, or a widget. The owner checking code by eye is
  not practical; a pinned hash that only the owner can change is.
- What no Telegram feature gives: secrecy of a value that is used on a host where the agent is
  root at that moment. See ADR-0003 and ADR-0013.

## Sources

- Bot API and its changelog: <https://core.telegram.org/bots/api>,
  <https://core.telegram.org/bots/api-changelog>
- Mini Apps (initData validation, Ed25519 keys, storage): <https://core.telegram.org/bots/webapps>
- Widgets: <https://core.telegram.org/bots/widgets>
- Client sources at the commits named above.
