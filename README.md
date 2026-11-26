# PolyGo

A small real-time family translator. Two people who share no language talk through one web page on their phones: it listens, translates, shows the result and speaks it. Built for **Assamese ⇄ German** (Hindi and English also work).

**Status:** working. Runs on a dedicated Raspberry Pi 4, reachable from anywhere over a public HTTPS link; only phones that an admin has set up get in. The Pi stays at home; phones reach it over their own internet. Next: more use by the family, and the iPhone test.

## How a translation works

```mermaid
sequenceDiagram
    participant P as Phone browser
    participant S as PolyGo server (FastAPI)
    participant C as Claude Code session
    P->>P: tap mic, words appear live (Web Speech API)
    P->>S: text, the two languages, tone (needs the phone's device key)
    S->>C: translate between the pair
    C-->>S: translation, ok flag, detected language
    S-->>P: translation + which side spoke
    P->>P: show it, speak it (phone voices)
    P->>S: "Wrong?" with the right wording (optional)
    S->>S: save the correction, start a fresh session that knows it
```

```mermaid
flowchart LR
    P["Phones: mic and speaker"] -->|"HTTPS (Tailscale Funnel)"| W
    subgraph PI["Raspberry Pi 4"]
      direction TB
      W["PolyGo server, localhost only"] --> C["Claude Code session: no tools, no MCP"]
    end
    C -->|internet| A[Anthropic]
    P -.->|"speech recognition (Chrome)"| G[Google]
```

## What it does

- **Auto-detects** which of the two languages was said and translates into the other.
- **Tone** dropdown: formal (Assamese *apuni*, German *Sie*), informal (*tumi*, *du*) or match the speaker. The intimate forms *tur/tar/tahator* are never used.
- **Assamese** is shown in Latin letters (how the family chats), or in script via a header switch. If the phone has an Assamese or Bengali voice, it speaks the script version; otherwise an Indian-English voice reads the Latin text. Spoken Assamese is recognised as Bengali (`bn-IN`, almost the same script) because Chrome's `as-IN` returned English-looking text; the model reads it by sound.
- **Unsure?** The model says so (`ok:false`) and answers in English; the page warns and does not auto-play it.
- **Family glossary** (`glossary.txt`, private): names, relatives, time words, grammar rules (*tumi … asa*, *apuni … ase*) and example sentences the model must follow.
- **Assamese voice test:** ⋯ → *More settings* → *Assamese voice on this phone* says which Bengali or Assamese voice the phone has (many phones have none, and a desktop Chrome has only Hindi) and plays the same sentence read from the script and from Latin letters, so each phone can be judged by ear. When a script voice exists the app speaks the Assamese **script** (the `n` field); otherwise an English voice reads the Latin letters, which sounds poor. The translator now writes the Assamese in script first and spells the Latin text from it, so the two always agree (verb endings like *asu* / *asa* / *ase* by person), and its script has no Latin letters so a Bengali voice can read it.
- **Learns as we go:** a **Wrong?** button on every answer lets anyone type the right wording. It is saved (`corrections.jsonl`, private, newest 200 kept), a fresh session picks it up, and **Settings → Saved corrections** lists and deletes them.
- **One simple view** for everyone: two huge mic buttons named in each language (Axomiya, Deutsch), a typing box with a send arrow, big text, a banner that says Listening / Translating / Speaking, a **Talk together** button and a **⋯** menu next to the title. Each big mic button has a small **⚙** that picks the language that button listens for; the dropdown at the top changes only the words on the page (the invite's language sets both at first). The menu has zoom (🔍 − / 🔍 +), **Change language from / to**, Invite someone, New conversation, and *More settings* (tone, Assamese in Latin letters or script, speaking speed, voice-recognition choices, saved corrections). Admins also get **Invite another admin** and **Devices**. Answers are always spoken. There is no separate "full view" any more.
- **Devices and invites:** every phone is a *device* with its own random key, kept in an HttpOnly cookie; the server stores only a hash. The **first admin** claims the server with the passcode (`passcode.txt`), once, while no admin exists. After that the passcode opens nothing. An admin makes a named invite (⋯ → **Invite someone**: name, language `en/de/hi/as`, tone, and family = link never expires / friend = N days of access / admin = link valid 24 h) and shares the link `/#i=<token>` or its QR. The token is 128 random bits, stored only as a hash, works once, and travels after the `#` (never sent to a server). Opening it enrols the phone, which takes over the languages and tone of the invite; afterwards the plain address recognises it. **Devices** lists phones and waiting invites with two-tap Remove / Cancel; the server refuses to remove the last admin, and a banner nags until a second admin exists. If every admin phone is lost: `python devices.py recovery` on the Pi prints a fresh one-time admin link. State lives in `devices.json` (private, git-ignored, mode 600). The QR is drawn by the server (`/api/qr`, `segno`), never by an outside service.
- **Stats (admins only):** ⋯ → **Stats** shows messages today / 7 days / 30 days, a 14-day column chart (only the busiest day and today are labelled, hover or focus any column for its number, a table view lists them all), each phone's messages and Claude tokens for the week, the translator's answers, average time, slow answers (over 8 s), errors and restarts, open sessions, and the Pi's memory, temperature, load, disk and uptime. **Counters only**: counts, characters and token numbers, never the words that were said. They live in memory and are saved to `stats.json` (private, git-ignored) every 5 minutes and on shutdown. The server refuses the numbers to anyone who is not an admin.
- **Shared conversations (rooms):** **Talk together** starts a room and opens a three-step screen: 1 a **searchable list of every phone that is set up** (names and languages only): tick some, tap **Invite**, and the invitation pops up on those phones by itself, with **Join** and **Not now** (the QR code and link are still there under *Other way*), 2 the people, which appear live as they join (invited ones show as "Invited…"), 3 a big **Start talking** button (pinned to the bottom so it is always visible). **Anyone in the conversation can invite more people at any time** (👥, or tap the bar). Everyone gets the same list and the same rules. People an admin has invited but whose link is not opened yet are in the list too ("Link not opened yet"), and the list refreshes itself while the screen is open. An invitation lasts 2 hours and lapses when nobody is left in the conversation. **It shows as a red bubble**: a red bar with a number and "Abir invites you. Tap here to join" at the top of PolyGo, which appears within a few seconds of opening the app (phones with PolyGo open check every 8 seconds). It just sits there quietly (no sound, no buzz, no pop-up, no permission question); one tap on it joins, the little ✕ dismisses it. The number is also in the browser tab title and, where the phone allows, on the app icon. An **Exit** button next to the title leaves the conversation after one "Stay / Leave" question. Inside the room a bar under the title says **Talking with Smita (English), Mechthild (German)**, or **Waiting for others… tap here to share the link** while alone, and tapping it reopens the screen. Each phone joins in its own language and every message arrives translated into each person's language, so different languages can mix in one conversation. A message goes to the translator once, into all needed languages in a single call. In a room a phone has **one mic**, and its ⚙ sets the language you speak in that room (your page language does not change). The page text can be English, German, Hindi, or Assamese in Latin letters (the last one a draft), other people's messages are spoken (queued, not cut off), and the 👥 screen has the people, size, leave and end for everyone under *More settings*.
  - *Joining:* the link says `#room=…` (optionally the person's language `l=` and name `n=`). A phone that was never set up sees "ask for a link" first (an admin invites it); the join screen then pre-selects the language from the link, else from the phone's first language setting (German, Hindi, Assamese are trusted, English is not and asks once with four big buttons), and its Join tap also unlocks speech on iPhones. Reloading the page resumes the conversation as the same person.
  - *Rules:* a link lasts 24 h; 2 to 10 phones (default 4, the creator can change it, ceiling `POLYGO_ROOM_MAX`); latecomers see nothing from before they joined; everything stays in memory only (never on disk, a restart ends all rooms); at most 8 messages per person per 30 s. Delivery is long-polling (`/api/rooms/{id}/events`), so a phone that drops out simply asks again from where it was; the screen is kept awake where the browser allows it.
- **Light or dark:** the page follows the phone's own setting; ⋯ → **Appearance** lets a phone pin Light or Dark (remembered on that phone only).
- **Home-screen icon:** a web app manifest (`display: browser`) and icons, so a phone can keep a PolyGo shortcut. It opens in the normal browser on purpose, so the device key (cookie) and speech recognition keep working; Chrome therefore says "This app cannot be installed" and offers **Create shortcut**, which is the right choice. iPhone: Safari → Share → Add to Home Screen. ⋯ → More settings → "Put PolyGo on the home screen" shows the steps.
- **Login keep-alive:** see [Keeping the Claude login alive](#keeping-the-claude-login-alive).
- Mic, play button, speaking speed, one-request-at-a-time queue, automatic restart after 40 turns or a hang.

## Setup

Needs Python 3.11+ and the [Claude Code](https://claude.com/claude-code) CLI, logged in, on the machine that runs the server.

```bash
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
echo "pick-a-passcode" > passcode.txt && chmod 600 passcode.txt     # only used once, to claim the first admin (open the page and follow the screen)
POLYGO_MODEL=claude-sonnet-5-5 ./venv/bin/uvicorn server:app --host 127.0.0.1 --port 8765
```

**Speed.** `POLYGO_EFFORT` (`low`, `medium`, `high`, `xhigh`, `max`; unset = the CLI's default) sets how long the model thinks before it answers. On the Pi, `low` roughly halved the average wait (about 3.6 s against 7.8 s for a sentence, and the slowest fell from about 20 s to 7 s). Quality is a judgement call, especially for Assamese, so compare the same few sentences both ways and delete the `POLYGO_EFFORT` line in the service to go back. `python tests/effort_test.py` checks the setting is read safely (an unknown value is ignored).

**Who is speaking.** In a conversation, the other phones see "Maya is speaking…" while Maya's microphone is open, then "Translating what Maya said…" until the message arrives. Only that fact is shared, never any words, and nothing is stored. If a phone goes quiet without saying so, "speaking" lapses after about 12 seconds. `python tests/activity_test.py` checks these rules (no server or Claude login needed).

**When a message may not have come across.** The speaker cannot read the other languages, so if the translator was not sure, or someone's translation is missing, the speaker's message loses its tick and shows "This may not have come across to Jonas. Please say it again in short, simple words." (with the names, in the speaker's page language). `python tests/doubt_test.py` checks who gets named.

**Invitation test.** `python tests/invite_test.py <server url> <admin token from python devices.py recovery>` runs 37 checks of the phone list and invitations against a running server (it makes and deletes its own test phones; no Claude login needed).

A systemd user unit is in `deploy/polygo-api.service`. Private, git-ignored files: `passcode.txt`, `devices.json`, `stats.json`, `keepalive.json`, `glossary.txt` (start from `glossary.example.txt`), `corrections.jsonl`.

### Public HTTPS link (Tailscale Funnel)

Browsers only allow the microphone on HTTPS. [Tailscale Funnel](https://tailscale.com/kb/1223/funnel) gives a free `*.ts.net` address with a real certificate, no domain and no open router port.

```bash
# on the Pi, once (needs sudo)
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up                      # prints a login link
sudo tailscale set --operator=$USER
# then, without sudo
tailscale funnel --bg 8765             # first run prints a link to enable Funnel/HTTPS in the admin page
```

A brand-new name can take a while to show up in public DNS. Before travelling, disable key expiry for the device in the Tailscale admin page.

## Keeping the Claude login alive

The engine is the Claude Code CLI signed in with a subscription. Its token is renewed each time it is used (access token about 8 hours, renewal token about 8 days, rolling), stored in `~/.claude/.credentials.json` on the Pi. **Since 2026-11-26 the Pi uses a one-year token from `claude setup-token` instead** (in a private systemd drop-in, `polygo-api.service.d/token.conf`), which takes priority over that file. If PolyGo sits unused for about a week the renewal can lapse, and then every translation fails with the generic "Could not translate" message.

**Keep-alive (`keepalive.py`, automatic).** If a whole day passes with no successful Claude call, the server makes one tiny Haiku call (about 550 tokens, a hundredth of a cent). It checks 60 seconds after start-up and every 30 minutes. A real translation counts as use, so on a normal day it never fires. The result is in ⋯ → **Stats** → Translator → **Claude login** ("working, last used 3 h ago", or "PROBLEM: …" plus a hint if it looks like a login problem). Settings (environment): `POLYGO_KEEPALIVE_HOURS` (24), `POLYGO_KEEPALIVE_CHECK_SECONDS` (1800), `POLYGO_KEEPALIVE_MODEL` (`claude-haiku-5-5`). State is a few numbers in `keepalive.json`. `python tests/keepalive_test.py` runs its 26 checks.

## If something breaks: fix it from your phone

The public link only serves the web page. Repairs need SSH, which is reachable from outside the home **only over Tailscale**.

### Set up once, while at home

Checked on 2026-11-26: the Pi's Tailscale network had **no phone or PC in it yet**, so remote access does not work until this is done.

1. Install the **Tailscale** app on your phone and sign in with **the same account the Pi uses**. `polygo` must appear in the app's list of devices.
2. Install an SSH app (Termius, Blink, JuiceSSH, ...). New host: address `100.76.2.93`, user `spidey`, password: the Pi's password. (Your PC's key stays on the PC. Optional: `sudo tailscale set --ssh` on the Pi turns on Tailscale SSH. It is off.)
3. **Rehearse with the phone's Wi-Fi switched off:** connect, then run `systemctl --user status polygo-api` (press `q` to leave).

To use a laptop away from home too, install Tailscale on it and sign in the same way.

### When something is wrong

First, in any browser, open `<public address>/api/health`. If it shows `"ok": true`, the Pi, the server and the public link are working, so look at that one phone or at the Claude sign-in (⋯ → **Stats** → **Claude login**). If it does not load, connect with SSH (Tailscale on, then the SSH app).

| Problem | Command on the Pi |
|---|---|
| Is PolyGo running? | `systemctl --user status polygo-api` (`q` leaves) |
| Restart PolyGo (try this first; it ends open conversations) | `systemctl --user restart polygo-api` |
| Public link does not load | `tailscale funnel status`, and to switch it on again `tailscale funnel --bg 8765` |
| Is the Pi healthy? | `uptime; free -h; df -h /; vcgencmd get_throttled` (`throttled=0x0` is good) |
| Restart the whole Pi (asks for the password) | `sudo reboot`, then wait 2 to 3 minutes |
| Every admin phone is locked out | `cd ~/polygo && ./venv/bin/python devices.py recovery MyPhone` and open `<public address>/#i=<the token it prints>` (use a name that is not taken) |

PolyGo, Tailscale and SSH are set to start by themselves after a reboot.

**Translations fail and Claude login shows a problem** (for example, the one-year token ran out):

1. `~/.npm-global/bin/claude setup-token`. Open the address it prints on your phone, sign in, and copy the token it shows.
2. `bash ~/polygo/new-token.sh` and paste the token.
3. Translate one sentence to check.

Running `/login` alone does **not** help while a token is installed, because the token takes priority. To drop the token and sign in the old way: `rm ~/.config/systemd/user/polygo-api.service.d/token.conf && systemctl --user daemon-reload && systemctl --user restart polygo-api`, then `~/.npm-global/bin/claude`, type `/login`, and restart `polygo-api` again.

**If SSH cannot connect at all:** check that Tailscale is on and `polygo` shows as online. If it is offline, someone at home has to check the Pi's power and the home internet: unplug the Pi, wait 10 seconds, plug it in, wait 3 minutes. Nothing can restart a frozen or offline Pi remotely. (Pulling the plug can damage the SD card, so use `sudo reboot` whenever SSH works.)

## Backup

The phone list, family notes, corrections and counters exist only on the Pi. In Git Bash, on the PC:

```bash
bash deploy/backup-pi.sh
```

It copies `devices.json`, `glossary.txt`, `corrections.jsonl`, `stats.json` and `keepalive.json` into a new dated folder under `E:\PolyGo-backup` (outside the code folder, because it is private data) and checks that every copy matches. Away from home, add `spidey@<the Pi's Tailscale address>`. The Claude token is not backed up; make a new one with `claude setup-token`.

To restore on a new or wiped Pi (after the normal setup): copy those files into `~/polygo/`, run `chmod 600` on them, and restart `polygo-api`. Phones that were set up keep working, because the server recognises their keys from `devices.json`, as long as the public address stays the same. This restore has not been rehearsed yet.

## Security

| Threat | Protection |
|---|---|
| Strangers use the translator | Every translate, reset, correction, room and QR call needs a device key (only a hash is stored; keys are 256 random bits in an HttpOnly, Secure, SameSite=Strict cookie). Wrong keys, links and passcode guesses are serialised to about one per second overall. The passcode only claims the first admin and only while none exists. |
| Someone on the same Wi-Fi reaches the app | It listens on `127.0.0.1` only; only the Funnel link reaches it. |
| The model is tricked by the text it translates | The Claude session starts with no tools, no MCP servers and no slash commands, so it can only produce text. Injection attempts are translated, not obeyed. |
| Hostile text in a correction | Corrections are flattened to one line, length-capped, quoted and labelled as data before they reach the model; only passcode holders can save them. |
| API docs reveal the API | `/docs`, `/redoc`, `/openapi.json` are disabled. |
| A room link leaks | The link alone does not get anyone in: every room call needs a set-up phone's device key too. A room id is 128 random bits, a room dies after 24 h or when its creator ends it, size and message rate are capped, and nothing is stored on disk. |
| An invite link leaks | It works once, on one phone, and carries no secret except its own token. If the wrong person opens it first, the real person is told it was used and you see an unknown device under **Devices** and remove it. Admin links expire after 24 h; a lost or stolen phone is removed by an admin in two taps. Link-preview bots cannot use it up: the token sits after the `#` and is redeemed by a POST from the page. |
| The stats expose what people say | They cannot: only counts are stored (messages, characters, token numbers, answer times), never text. Only admins can read them (the server returns 403 to other phones, 401 to unknown ones). |

Honest limits: someone who steals an unlocked phone has that phone's access until an admin removes it. An iPhone that opens a link inside WhatsApp's built-in browser keeps the key there, not in Safari (open links in Safari or scan the QR). The Claude login on the Pi cannot be restricted to "translator only"; if the Pi is lost, sign out all Claude sessions and remove the device in Tailscale. Chrome's speech recogniser sends audio to Google. The engine is the Claude Code CLI, not the API; `translator.py` is the only file that touches it, so it can be swapped (check Anthropic's current terms for how you may use it).

## Roadmap

- [x] Translation, tone, glossary, mic, voices, public HTTPS link, "Wrong?" corrections
- [x] Parent-friendly: one simple view, big named mic buttons, typing box, zoom, language dropdown, page texts in English, German, Hindi and Axomiya (Latin letters, draft)
- [x] Shared conversations (sessions): rooms with joining, capacity, expiry, per-person languages and live delivery
- [x] Devices and invites: a key per phone, single-use invite links and QR, family / friend / admin, device list with remove, recovery command; the shared passcode is retired
- [x] Admin stats panel (counters only), Claude login keep-alive, light / dark / automatic appearance, home-screen icon
- [ ] **Spam guardrail** for invitations (one phone sending many): later. For now a room holds at most 30 open invitations, one request invites at most 10, and asking the same person again within a minute is ignored.
- [ ] To check on real phones: the red invitation bubble (does it show when PolyGo is opened, does one tap join), the first real session with the family, the microphone and voices in a room, iPhone speech and screen-on behaviour, Android voices, the Axomiya texts (draft) by a speaker, the German by a speaker, the Hindi
- [ ] Wi-Fi setup hotspot (comitup, `deploy/set-hotspot.sh`): installed, but **not needed**, since the Pi stays at home. No outdoor test planned.
- [ ] Rerun `bash deploy/backup-pi.sh` after setting up new phones; rehearse a restore once
- [ ] Ideas, only if testing shows a need: clearer errors (such as the usage limit), **quick phrases**, an in-app-browser hint, per-device message limits, tailnet-only access instead of the public link
- [ ] Parked: commercial use (would need the Claude API or commercial terms, not a subscription), a Pi Zero 2W belt box (too little RAM for the Claude CLI)

### Planned: Wi-Fi setup hotspot (comitup)

The Pi only needs internet, from anywhere; phones reach it through the public link with their own data. When it finds no Wi-Fi it knows, it opens a password-protected hotspot, like an IoT device.

```mermaid
flowchart TD
    A[Power on] --> B{Known Wi-Fi in range?}
    B -- yes --> C[Join it]
    B -- no --> D["Start the setup hotspot, protected by its own password"]
    D --> E["Phone joins the hotspot, setup page opens"]
    E --> F["Pick a Wi-Fi or phone hotspot, enter its password"]
    F --> G["Pi saves it, stops the hotspot, joins"]
    G --> C
    C --> H{Internet reachable?}
    H -- yes --> I[PolyGo is reachable on the public link]
    H -- no --> D
```
