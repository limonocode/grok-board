# grok-board

**Status: in development (pre-alpha).** Open-source firmware and self-hosted server that turn a round ESP32-S3 voice board into a realtime Grok voice assistant.


## What it is

- **Board:** ESP32-S3 (16 MB flash, 8 MB PSRAM), round 1.28" GC9A01 240×240 touch display, ES8311 codec. First target: SpotPear ESP32-S3 1.28 BOX (`sp-esp32-s3-1.28-box`). Firmware is written from scratch on ESP-IDF and is meant to be a drop-in **alternative firmware** for the board.
- **Server:** self-hosted (Docker). Holds user accounts, device binding and per-user memory. Bridges the board to the **xAI realtime Voice Agent API** (`grok-voice`, voice *carina*), with Grok reasoning and fast models for the other layers.
- **Look:** green phosphor CRT terminal style (halftone, monospace, `>` prompts) for all faces, emotions and animations.

## Architecture

```
 ┌──────────── board (ESP32-S3) ───────────┐        ┌────────── your server (Docker) ───────────┐        ┌──── xAI ────┐
 │ wake word · AEC/NS · VAD · barge-in      │  WSS   │ device gateway (Opus ⇄ PCM)               │  WSS   │ realtime    │
 │ CRT faces (21 emotions) · touch · battery│◀──────▶│ accounts · device binding · per-user data │◀──────▶│ voice agent │
 │ device tools (volume, brightness, …)     │  Opus  │ layers: router · reasoning · memory ·     │  HTTPS │ Grok models │
 │ A/B OTA with automatic rollback          │        │ emotions/empathy · safety · tools         │        └─────────────┘
 └──────────────────────────────────────────┘        └───────────────────────────────────────────┘
```

| Layer | Runs on | Model |
|---|---|---|
| L0 audio front-end, wake word, emotion rendering | board | on-device (ESP-SR) |
| L1 voice, barge-in, function calling | server ⇄ xAI | grok-voice realtime, voice *carina* |
| L2 thinking (hard questions, "let me think") | server | Grok reasoning |
| L3 background: summary, facts, profile, observer | server | Grok fast |
| L4 emotions and empathy → face on screen | server → board | Grok fast + lexicon fallback |
| Safety: crisis, medical/legal/financial, 18+ | server | rules + Grok fast |

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), server design: [docs/SERVER-DESIGN.md](docs/SERVER-DESIGN.md).

## Features (planned for v0.1)

- Live conversation with interruption (device AEC), no push-to-talk required.
- One server, many users: accounts, device binding by one-time code, isolated memory per user.
- Long-term memory (facts, rolling summary), empathic tone, emotion on the face.
- Tools via function calling: time, weather, news, reminders, notes, device controls.
- Idle-session guard (closes realtime session after 90 s of silence) to keep cost under control.
- Weather and clock screens, wallpapers in CRT style.
- A/B firmware slots with rollback; the previous firmware stays bootable.

## Tests first

Every feature gets a test before the code: see [docs/TEST-MATRIX.md](docs/TEST-MATRIX.md).

```bash
# server (pytest, mock xAI realtime over WebSocket)
cd server && pip install -e .[dev] && pytest
# firmware logic on host
cmake -S firmware/test/host -B firmware/test/host/build && cmake --build firmware/test/host/build && ctest --test-dir firmware/test/host/build
```

## Repository layout

```
firmware/   ESP-IDF project (board: sp-esp32-s3-1.28-box), host unit tests, QEMU notes
server/     Python server: device gateway, accounts, layers, xAI realtime bridge, tests
assets/     CRT-style graphics (ours, MIT)
docs/       architecture, roadmap, test matrix, flashing and rollback
.github/    CI: server tests, firmware host tests, firmware build, secret scan
```

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md).

## Flashing and rollback

See [docs/FLASHING.md](docs/FLASHING.md). Always make a full flash backup first.

## License

MIT, see [LICENSE](LICENSE). Third-party components keep their own licenses (ESP-IDF: Apache-2.0; ESP-SR wake-word models: Espressif license; LVGL: MIT). No vendor firmware images or vendor assets are included in this repository.
