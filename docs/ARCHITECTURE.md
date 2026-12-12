# Architecture

## Principles

1. **Thin board, smart server.** The board does audio front-end, wake word, rendering and device tools. Everything that needs a model, memory or accounts lives on the server.
2. **No regressions.** Every capability of the stock XiaoZhi-class firmware the board ships with is listed in [TEST-MATRIX.md](TEST-MATRIX.md) and has a test before it is reimplemented.
3. **Tests first.** Server logic is tested with pytest against a mock xAI realtime WebSocket; firmware logic is tested on the host; full-firmware runs in Espressif QEMU.
4. **Secrets only on the server.** `XAI_API_KEY` and all credentials are environment variables on the server. The board never sees a model key.

## Board (firmware/)

| Block | Responsibility |
|---|---|
| Audio front-end | ES8311 I2S in/out, ESP-SR AFE: AEC (device side), NS, VAD, wake word |
| Session | Connect to server over WSS, Opus 16 kHz up / 24 kHz down, barge-in |
| Display | LVGL on GC9A01 240×240, CRT theme, 21 emotions + listening / speaking / thinking, weather / clock / wallpaper screens |
| Input | CST816D touch gestures, BOOT button |
| Power | battery ADC, charging detect, dim / sleep timers |
| Device tools | volume, brightness, theme, screen element, snapshot, reboot, OTA — exposed to the server as MCP tools |
| OTA | two app slots (ota_0 / ota_1), rollback on failed boot |

Partition layout keeps the standard 16 MB XiaoZhi-compatible layout so the board can switch between this firmware and the previous one.

## Server (server/)

```
device gateway ──▶ session manager ──▶ realtime bridge ──▶ xAI realtime (grok-voice, carina)
      │                  │                    │
      │                  ├─▶ router (commands → intents → chat)
      │                  ├─▶ reasoning layer (Grok reasoning, "think_deep" tool)
      │                  ├─▶ background layer (summary, facts, profile, observer)
      │                  ├─▶ emotion layer (emotion → face, tone hint)
      │                  └─▶ safety layer (crisis, YMYL, 18+)
      ▼
 accounts + per-user store (SQLite by default, Postgres optional)
```

### Accounts and data isolation

- `users`, `devices` (bound to exactly one user), `bind_codes` (one-time, short-lived), `facts`, `history`, `summaries`, `profile_signals`.
- Every query is scoped by `user_id`; tests assert that user A can never read user B's data.
- Users can export and delete their data.

### Layers

| Layer | When | Model |
|---|---|---|
| Router | every turn | rules first, then Grok fast for intent |
| Voice (L1) | hot path | grok-voice realtime, voice *carina*, tools via function calling |
| Thinking (L2) | tool `think_deep` from L1 | Grok reasoning; the face shows *thinking*, the answer is spoken when ready |
| Background (L3) | every N turns, off the hot path | Grok fast: summary every 5 turns, fact extraction, profile signals (bridge / tone / suppress), observer remark |
| Emotion (L4) | each user turn and reply | Grok fast JSON, lexicon fallback: 7 moods → 21 board emotions |
| Safety | each turn | rules + Grok fast |

### Cost and reliability

- Realtime sessions are closed after 90 s of silence and on disconnect.
- Fallback chain: realtime → cascade (Grok STT → Grok → Grok TTS) → on-device "no connection" phrase.
- Outbound access to the xAI API may be region-restricted; the server supports an HTTPS proxy via `XAI_HTTPS_PROXY`.

### Deployment

`docker compose up -d` on your own server. Configuration via `.env` (see `server/.env.example`).
