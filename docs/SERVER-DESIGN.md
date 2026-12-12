# Grok Board Server: design

Status: design, 2026-12-12. Only a scaffold exists in server/: accounts, router, emotions, tools, voice catalog, wake settings, a bridge to a mock xAI, and tests. This document covers what we build, component boundaries, data schema, API, deployment, publishing, tests and milestones.

## 1. Goals and principles

1. **One self-hosted server for all devices.** The device is a thin client: it listens, shows and speaks. All intelligence lives on the server.
2. **Multiple accounts.** Each user has their own devices, memory, notes and wallpapers. Data is isolated and encrypted at rest.
3. **Realtime Grok voice.** xAI Voice Agent API (grok-voice, default voice carina) with barge-in and tool calls. Other layers use Grok reasoning and Grok fast.
4. **XiaoZhi compatibility.** OTA activation and the WSS hello match XiaoZhi, so a device can be moved to this server by changing its OTA URL.
5. **Standalone product.** The server does not depend on the firmware and can be published separately (section 10). Personal personas and configs stay private.
6. **Tests before code.** Every component has a row in TEST-MATRIX.
7. **Secrets only in environment variables.** Never in code or in the repository.
8. **English first, i18n ready.** The dashboard and voice prompts ship in English; other locales are packs loaded from GB_LOCALE_DIR.

## 2. Components and boundaries

```mermaid
flowchart LR
  subgraph Board["ESP32-S3 device"]
    FW["firmware: AFE, wake word, Opus, CRT screens, device MCP"]
  end
  subgraph Server["Grok Board Server (Docker)"]
    OTA["OTA and activation<br/>POST /ota/"]
    GW["Device gateway<br/>WSS /ws"]
    VB["Voice bridge<br/>xAI realtime"]
    ORC["Layer orchestrator<br/>router · thinking · emotions · safety"]
    BG["Background jobs<br/>summary · facts · profile · observer"]
    TL["Tools<br/>time · weather · reminders · notes · Telegram · calendar"]
    SCR["Screens<br/>emotions · weather · clock · wallpaper"]
    MEM[("Storage<br/>SQLite → Postgres<br/>per-user encryption")]
    WEB["Web dashboard + REST API"]
    BUS(("event bus"))
  end
  XAI["xAI API<br/>realtime · TTS · reasoning · fast"]
  TG["Telegram Bot API"]
  OM["Open-Meteo"]

  FW -- "HTTPS" --> OTA
  FW <-- "WSS: hello, Opus, JSON" --> GW
  GW <--> VB
  VB <-- "WSS (optional egress proxy)" --> XAI
  VB <--> ORC
  ORC --> TL
  ORC --> SCR --> GW
  ORC --> BUS --> BG
  BG --> XAI
  ORC --> MEM
  BG --> MEM
  TL --> OM
  TL --> TG
  WEB --> MEM
  WEB --> OTA
```

| Component | Owns | Does not own |
|---|---|---|
| **OTA and activation** | Device reports version and device_id; gets WSS URL, token, firmware update or a binding code | Storing binaries outside the release catalog |
| **Device gateway** | WSS accept, token check, hello, Opus frames, JSON messages, MCP calls to the device, screen pushes, settings pushes | Conversation logic |
| **Voice bridge** | One xAI realtime session per conversation: session.update (voice from device settings, instructions, tools, server_vad), Opus 16 kHz ⇄ PCM 24 kHz, barge-in (speech_started → response.cancel + tts stop), close after 90 s of silence, minute accounting | Choosing tools |
| **Layer orchestrator** | Builds session instructions (persona, memory, tone hint) and handles each turn: router, thinking, emotions, empathy, safety, tool calls | Long background work |
| **Background jobs** | Summary every 5 turns, facts, profile (bridge / tone / suppress), observer every 4 turns, scheduled reminders | Hot path: no synchronous LLM calls here |
| **Tools** | Function-calling registry: time, weather (Open-Meteo), reminders, notes, Telegram, calendar (ICS/CalDAV), device tools via MCP | Storing user secrets in plain text |
| **Screens** | screen and llm.emotion messages, weather and clock data, wallpaper preparation (240×240, CRT filter) | Rendering (done on the device) |
| **OTA distribution** | Release catalog, stable and beta channels, sha256 and signature, speech-model packs | Building firmware (firmware CI does that) |
| **Web dashboard** | Invite login, device binding by code, device settings (voice, wake phrase, persona, city, time zone), wallpapers, notes and reminders, data export and deletion | Server administration (admin role) |
| **Storage** | Schema, migrations, field encryption, crypto-shred deletion | — |

### Orchestrator layers

| Layer | Model | When |
|---|---|---|
| Command router | rules (locale pack) | on the input transcript: stop, reset, repeat, volume, persona switch |
| Intent router | Grok fast or rules | ambiguous phrases |
| Voice (L1) | grok-voice realtime | always |
| Thinking (L2) | Grok reasoning | think_deep tool: if no answer within 3.5 s, say "let me think…" and show the thinking face; finish the answer when ready |
| Emotions (L4) | lexicon instantly + Grok fast JSON in background | every turn: 7 moods → 21 faces → llm.emotion |
| Empathy | tone hint in session instructions | from profile signals and emotion |
| Observer | Grok fast | every 4 turns, at most once per 5 turns, spoken on the next turn |
| Memory (L3) | Grok fast | summary every 5 turns, facts, phases onboarding → active → deep |
| Safety | rules + Grok fast | crisis: interrupt and give help line; medical, legal, financial: suggest a professional; adult content: outgoing transcript filter |

## 3. Flows

### Voice turn

```mermaid
sequenceDiagram
  participant B as Device
  participant G as Gateway
  participant V as Voice bridge
  participant O as Orchestrator
  participant X as xAI realtime
  B->>G: listen start + Opus 16 kHz
  G->>V: PCM 24 kHz
  V->>X: input_audio_buffer.append
  X-->>V: speech_stopped, input transcript
  V->>O: user transcript
  O->>O: commands, safety, emotion (lexicon)
  O-->>G: llm.emotion (e.g. thinking)
  G-->>B: emotion screen
  X-->>V: function_call get_weather
  V->>O: run tool
  O-->>V: result
  V->>X: function_call_output + response.create
  X-->>V: response.output_audio.delta + transcript
  V-->>G: Opus 24 kHz, tts sentence
  G-->>B: audio and text
  O->>O: background: Grok fast emotion, summary every 5 turns, facts
```

Barge-in: the device keeps streaming the microphone while speaking, which works because AEC is on. xAI sends input_audio_buffer.speech_started; the bridge sends response.cancel and tells the device tts stop.

### Device binding

```mermaid
sequenceDiagram
  participant B as Device
  participant S as Server (OTA)
  participant U as User (dashboard)
  B->>S: POST /ota/ (device_id, version)
  S-->>B: activation.code = 6 digits, valid 5 minutes
  B->>B: shows and speaks the code
  U->>S: POST /api/v1/devices/bind {code}
  S->>S: device → user, issue device_token
  B->>S: POST /ota/ (retry)
  S-->>B: websocket.url + token
  B->>S: WSS hello (Bearer token)
```

## 4. Device settings page: voice and wake phrase

### 4.1 Voice selection

- **Catalog.** Any xAI voice can be chosen. The list comes from docs.x.ai (Text to Speech → Voices) and the live endpoint GET /v1/tts/voices; the server refreshes it daily and falls back to the snapshot in server/grokboard/voices.py (28 voices on 2026-12-12: carina, zagan, helix, orion, luna, iris, altair, zenith, perseus, helios, lux, kepler, rigel, cosmo, celeste, ursa, sirius, lumen, castor, naksh, atlas, aurora, liora, ara, eve, leo, rex, sal). The same voice IDs are accepted by the realtime session and by TTS. Default: carina.
- **Storage.** devices.settings_json.voice (per device). Validated against the catalog, stored lowercase.
- **Applied to the session.** When a conversation starts, the voice bridge reads the device settings and sends session.update with session.voice. A change in the dashboard takes effect on the next conversation; an active session gets a new session.update if the API allows a voice change mid-session, otherwise at the next turn boundary.
- **Samples.** Each voice has a short English sample ("Hi! I'm your desk companion. Ask me anything, or just tell me how your day went.") with a play button. Samples cost API balance, so they are generated **once** per (voice, text) by the server through the TTS endpoint, stored under /data/voice-samples/{voice}-{hash}.mp3 and served as static files with long cache headers. A click never calls the API. Generation is an admin action (or lazy on first play, rate-limited to one at a time). Not generated yet.

### 4.2 Wake phrase

The wake phrase is set on the same page. Options compared against the esp-sr docs:

| Option | How | CPU / PSRAM | False triggers | AEC | Verdict |
|---|---|---|---|---|---|
| **(a) Preset WakeNet model** (Hi ESP, Ni hao Xiaozhi, …) | Pick from a list; if the model is not in the device's model partition, the server sends a speech-model pack via OTA of the model partition | Lowest; WakeNet9 is built to run always-on next to AFE | Best; models are trained and benchmarked by Espressif | Designed to run after AFE (AEC, NS) | **Default** |
| (b) Free text phrase via MultiNet | MultiNet7 English commands can be set from text at runtime; one command used as the wake phrase | Higher: MultiNet is a larger model meant to run for a few seconds after wake, not always on | Worse: not trained for always-on spotting; arbitrary phrases trigger on similar speech | Works on AFE output, but more misfires during playback | Beta only |
| (c) WakeNet + server check | Device wakes on a preset, server checks the first transcript (or a short audio window) before answering | Same as (a) on the device | Lower than (a): server rejects false wakes silently | Same as (a) | Optional toggle |
| (d) Paid custom WakeNet model | Espressif trains a model for a custom phrase | Same as (a) | Same as (a) | Same as (a) | Later, if a branded phrase is needed |

Sources: [WakeNet](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/wake_word_engine/README.html), [MultiNet speech commands](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/speech_command_recognition/README.html), [custom wake words](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/wake_word_engine/ESP_Wake_Words_Customization.html), [model loading / flashing](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/flash_model/README.html), [AFE](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/audio_front_end/README.html), [benchmark](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/benchmark/README.html).

**Recommendation:** (a) by default with (c) as a toggle; (b) as a labelled beta; (d) only on demand. Touch-to-talk always works.

**Protocol.** Stored in devices.settings_json.wake ({mode, preset | phrase, model}). On change the gateway sends {"type":"settings","wake":{...}}; if the model is missing it adds model_url and model_sha256. The device either applies it (preset already present, or MultiNet text command) and replies {"type":"settings_ack","wake":"applied"}, or downloads the model pack into the model partition, verifies sha256, reboots into the new pack and acks; on failure it keeps the previous phrase and acks with an error. Offline devices get the setting on the next hello.

### 4.3 Page layout

```
┌ Device: Desk ─────────────────────────────────────────────┐
│ Voice        [ carina ▾ ]   ▶ sample   "Soft, empathetic…"   │
│              grid of 28 voices, each with ▶ and description │
│ Wake phrase  (•) Preset  [ Hi ESP ▾ ]                        │
│              ( ) Custom phrase [ hey desk buddy ]  BETA      │
│              [x] Double-check on server                      │
│              status: applied / downloading 42% / error       │
│ Persona      [ default ▾ ]   Language [ English ▾ ]          │
│ City / TZ    [ ... ]                                         │
│                                        [ Save ]              │
└──────────────────────────────────────────────────────────────┘
```

## 5. Accounts and data

- **Users and roles:** owner and admin create invites; user is a regular user. No sign-up without an invite.
- **Dashboard login:** invite link, then password (argon2id). Later passkeys and Telegram login. Session cookie (HttpOnly, Secure, SameSite=Lax) plus CSRF token.
- **Devices:** a device belongs to exactly one user. device_id is stored only as an HMAC hash; the raw MAC is never stored. device_token is 32 random bytes, only its hash is stored, and it can be revoked.
- **Isolation:** every data access goes through a repository that requires user_id. Tests check that user A sees nothing of user B. Logs never contain conversation text unless the user enables debugging.
- **Encryption at rest:** each user has a data key (DEK) wrapped with the master key from GB_MASTER_KEY (AES-256-GCM). Content fields are encrypted: history, facts, summaries, notes, profile signals, Telegram and calendar tokens. Deleting a user deletes the DEK (crypto-shredding), so backups become unreadable too.
- **Export:** JSON archive of all user data, one button in the dashboard.
- **Retention:** conversation history 90 days by default (configurable). Facts and notes are kept until the user deletes them.
- **Secrets:** XAI_API_KEY, GB_MASTER_KEY, TELEGRAM_BOT_TOKEN, GB_SECRET_KEY, XAI_HTTPS_PROXY, DATABASE_URL — environment variables only.

## 6. Database schema (SQLite in v0.1, Postgres from v0.4)

Alembic migrations, one schema for both; enc_* columns hold ciphertext.

| Table | Columns | Notes |
|---|---|---|
| users | id, email, name, role, password_hash, locale, created_at, deleted_at | |
| invites | code_hash, created_by, role, expires_at, used_by | |
| user_keys | user_id, wrapped_dek, created_at | deleting the row makes data unrecoverable |
| sessions_web | id_hash, user_id, expires_at, ip_hash | |
| devices | id, device_hash, user_id, name, board, fw_version, channel, token_hash, last_seen, settings_json | settings_json: voice, wake, persona, language |
| device_settings_log | device_id, ts, key, old, new, status | apply / ack history for voice and wake changes |
| voice_catalog | voice_id, description, source, refreshed_at | refreshed from /v1/tts/voices |
| voice_samples | voice_id, text_hash, path, bytes, created_at, cost_usd | generated once |
| speech_models | name, kind (wakenet / multinet), version, sha256, url, size | model-partition packs |
| activation_codes | code_hash, device_hash, expires_at | single use, 5 minutes |
| conversations | id, user_id, device_id, started_at, ended_at, realtime_seconds, cost_usd | |
| turns | id, conversation_id, user_id, role, enc_text, emotion, created_at | |
| facts | user_id, key, enc_value, source, updated_at | |
| summaries | user_id, conversation_id, enc_text, turn_no | |
| profile_signals | user_id, kind, usage, enc_text, confidence, when_hint | usage: bridge, tone, suppress |
| notes | id, user_id, enc_text, created_at | |
| reminders | id, user_id, due_at, enc_text, channel, status | channel: device / telegram |
| integrations | user_id, kind, enc_credentials, settings_json | telegram, caldav, ics |
| wallpapers | id, user_id, slot, sha256, path, created_at | file encrypted with the same DEK |
| personas | id, owner_user_id, name, enc_prompt, voice, is_public | private personas are private rows |
| firmware_releases | version, board, channel, sha256, signature, url, notes, created_at | |
| events | id, ts, user_id, device_id, type, data_json | no conversation text |
| usage_daily | user_id, day, realtime_seconds, tts_chars, tokens_in, tokens_out, cost_usd | |

## 7. API

### Device protocol (XiaoZhi-compatible)

- POST /ota/ with headers Device-Id, Client-Id; body: version, board, app. Response: firmware {version, url} if an update exists, websocket {url, token} if bound, otherwise activation {code, message}.
- WSS /ws with headers Authorization: Bearer, Protocol-Version: 1, Device-Id, Client-Id.

| Direction | Message | Meaning |
|---|---|---|
| device → server | {"type":"hello","version":1,"transport":"websocket","audio_params":{"format":"opus","sample_rate":16000,"channels":1,"frame_duration":60},"features":{"mcp":true,"aec":true}} | session start |
| server → device | {"type":"hello","session_id":…,"audio_params":{"sample_rate":24000,"frame_duration":60}} | reply |
| device → server | listen start / stop / detect | listening state |
| device → server | abort | screen touched while speaking |
| binary | Opus | audio both ways |
| server → device | stt {text} | what was heard |
| server → device | tts start / sentence_start {text} / stop | answer |
| server → device | llm {emotion} | one of 21 faces |
| server → device | screen {name: weather / clock / wallpaper / idle, data} | **extension** |
| server → device | settings {wake, …} / device → server settings_ack | **extension** |
| both | mcp {jsonrpc} | device tools: volume, brightness, theme, snapshot, reboot, OTA |
| server → device | wallpaper {slot, url, sha256} | **extension** |

### Dashboard REST (JSON, /api/v1)

| Method | Path | What |
|---|---|---|
| POST | /auth/invite/accept, /auth/login, /auth/logout | login |
| GET, PATCH | /me | profile, city, time zone, locale |
| GET, POST, PATCH, DELETE | /devices, /devices/bind, /devices/{id} | devices, binding, rename, unbind |
| GET, PATCH | /devices/{id}/settings | voice, wake, persona, language |
| GET | /voices, /voices/{id}/sample | catalog and cached sample (never triggers generation for users) |
| POST | /admin/voices/samples | generate missing samples once (admin) |
| GET | /wake/presets | available WakeNet presets |
| GET, POST, DELETE | /wallpapers | upload (JPEG/PNG → 240×240 CRT), slots 1–7 |
| GET, POST, DELETE | /notes, /reminders | notes and reminders |
| GET, DELETE | /memory/facts, /memory/history | view and delete memory |
| POST, DELETE | /me/export, /me | export and delete account |
| POST | /integrations/telegram/link | link Telegram with a one-time code |
| GET, POST | /admin/invites, /admin/releases, /admin/usage | admin only |

### Events (internal bus)

device.online / offline, session.started / ended, turn.user / turn.assistant, emotion.detected, tool.called, think.started / done, safety.triggered, reminder.due, settings.changed / applied, cost.tick. In v0.1 the bus is in-process (asyncio); later Redis Streams.

## 8. Stack

Python 3.12, Starlette/FastAPI (REST and WSS in one ASGI app), uvicorn, websockets (xAI client), opuslib (Opus), numpy + soxr (resampling), SQLAlchemy 2 + Alembic, cryptography (AES-GCM), argon2-cffi, APScheduler, httpx, Pillow, prometheus-client.

## 9. Deployment

```
docker-compose.yml
  caddy     :443 → TLS (Let's Encrypt) → app:8000
  app       Grok Board Server (uvicorn), /data (SQLite, wallpapers, firmware, voice samples, speech models)
  postgres  (from v0.4)
  backup    daily: sqlite .backup or pg_dump → restic, encrypted remote
  egress    (optional) WireGuard / proxy to xAI
```

- **TLS:** Caddy obtains Let's Encrypt certificates; point a subdomain at the server.
- **Logs:** JSON to stdout, docker log rotation, no conversation text.
- **Metrics:** /metrics for Prometheus: active sessions, realtime minutes, cost, time to first audio, xAI errors, tool calls.
- **Backups:** daily, 30-day retention, monthly restore test. The master key is stored separately from backups.
- **Updates:** image published to GHCR per version; docker compose pull && up -d; migrations on start.
- **xAI egress when the API is not reachable from the server's region:**

| Option | How | Pros | Cons |
|---|---|---|---|
| A. HTTPS proxy on a VPS | squid/tinyproxy with auth, XAI_HTTPS_PROXY | simple, WSS via CONNECT works | extra hop |
| B. WireGuard tunnel to a VPS | route only api.x.ai through wg | transparent, robust | host network setup |
| C. Run the whole server on a VPS | everything there | no proxy | user data hosting location changes |
| D. Third-party relay (e.g. a worker) | WS relay | cheap | the API key passes through a third party: **not recommended** |

Recommended: **B**, or **A** as a quick start. The bridge checks xAI reachability on start and reports errors in metrics.

- **Running next to an existing XiaoZhi server.** Start this server on its own subdomain and move devices one by one by changing the OTA URL in the Wi-Fi portal; roll back by restoring the old URL.

## 10. Publishing

| Option | Pros | Cons |
|---|---|---|
| **Separate repository grok-board-server** | own README, CI, releases, issues, GHCR image; visible as its own product | cross-repo links |
| Orphan branch in the firmware repo | one repository | hidden by default, confusing CI and releases |
| server/ directory in the monorepo | easy to start | harder to present separately |

Recommended: **develop in server/ of the monorepo now** (it already has its own README, pyproject, Dockerfile and CI job) and **split it into grok-board-server at v0.2** with git subtree split, keeping history.

| Public | Private (separate ops repo or a git-ignored config/private) |
|---|---|
| server code, schema, migrations, protocol, tests, Dockerfile, sample compose | personal personas and prompts |
| neutral demo persona, English locale | .env, keys, master key |
| docs, .env.example | hosts, domains, proxy configs, extra locale packs |
| | user data, backups, logs |

## 11. Tests (continues TEST-MATRIX)

| # | Component | Test | Status |
|---|---|---|---|
| S1 | OTA and activation: code, expiry, retry | tests/test_ota.py | pending |
| S2 | Gateway: hello, token, bad token → close | tests/test_gateway.py | pending |
| S3 | Opus ⇄ PCM, 16 → 24 kHz resampling | tests/test_audio_codec.py | pending |
| S4 | Bridge: session.update (voice, server_vad, tools), audio, transcript | tests/test_realtime_bridge.py | pass (mock) |
| S5 | Barge-in: speech_started → response.cancel + tts stop | tests/test_barge_in.py | pending |
| S6 | Close after 90 s of silence | tests/test_session_guard.py | pass |
| S7 | Command and intent router (locale packs) | tests/test_router.py, tests/test_locale.py | pass |
| S8 | "Let me think" after 3.5 s, then finish | tests/test_layers.py::test_think_deep | pending |
| S9 | Emotions: 7 → 21, lexicon and JSON layer | tests/test_emotions.py | pass (lexicon) |
| S10 | Safety: crisis, medical/financial, adult | tests/test_safety.py | pending |
| S11 | Memory: summary cadence, facts, phases | tests/test_layers.py::test_summary_cadence | pending |
| S12 | Observer cadence 4 and 5 | tests/test_observer.py | pending |
| S13 | Tools: time, weather (mock HTTP), reminders, notes | tests/test_tools.py | pass (time, weather shape) |
| S14 | Telegram: link by code, send (mock API) | tests/test_telegram.py | pending |
| S15 | Screens: screen and llm.emotion, 240×240 wallpapers | tests/test_screens.py | pending |
| S16 | OTA distribution: channel, sha256, signature | tests/test_releases.py | pending |
| S17 | Accounts: invites, roles, login, binding, isolation | tests/test_accounts.py | pass (binding, isolation) |
| S18 | Isolation across all tables | tests/test_isolation.py | pending |
| S19 | Encryption at rest, crypto-shred | tests/test_crypto.py | pending |
| S20 | Export and delete | tests/test_accounts.py::test_export_and_delete | pass |
| S21 | Dashboard REST: auth on every path, CSRF | tests/test_web_api.py | pending |
| S22 | xAI egress proxy and error handling | tests/test_egress.py | pending |
| S23 | End to end: device emulator ⇄ server ⇄ mock xAI | e2e/test_e2e.py | pending |
| S24 | Load: 20 concurrent sessions on the mock | tests/load/ | pending |
| S25 | Voice catalog, validation, applied to session.update | tests/test_voices.py | pass |
| S26 | Voice samples generated once, then cached | tests/test_voices.py::test_samples_generated_once_then_cached | pass |
| S27 | Wake settings validation and settings message | tests/test_wakeword.py | pass |
| S28 | Device applies wake setting or downloads model + sha256 | tests/test_wakeword.py::test_device_applies_or_downloads_model | pending |

## 12. Milestones

| Version | Scope | Days |
|---|---|---|
| v0.1 | OTA and activation, binding, gateway hello/Opus, realtime bridge, 90 s silence, barge-in, lexicon emotions, time and weather, minimal dashboard (login, devices, voice), Docker + Caddy, egress proxy | 8–10 |
| v0.2 | Orchestrator: router, think_deep, safety, memory, notes and reminders, weather and clock screens, wake phrase settings; split repository | 6–8 |
| v0.3 | Telegram, wallpapers, calendar, observer, profiler, fallback STT → Grok → TTS | 6–8 |
| v0.4 | Postgres, field encryption and crypto-shred, export and delete, backups, metrics, release channels | 4–5 |
| v1.0 | Invites and roles, full dashboard, security review, load test, docs, public release and GHCR image | 5–7 |
| **Total** | | **29–38 working days** |
