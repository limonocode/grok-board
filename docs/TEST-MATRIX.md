# Test matrix: feature → test

Status legend: **pass** — test exists and passes; **pending** — test exists and is skipped / expected to fail until the feature is written.

## Parity with the stock firmware (must not regress)

| # | Feature | Test | Status |
|---|---|---|---|
| P1 | Server activation / OTA check endpoint | server/tests/test_device_protocol.py::test_ota_check | pending |
| P2 | WebSocket session: hello, audio up/down | server/tests/test_device_protocol.py::test_hello | pending |
| P3 | Opus 16 kHz up / 24 kHz down | server/tests/test_audio_fixtures.py | pending |
| P4 | Wake word on device | firmware QEMU run (qemu/README.md) | pending |
| P5 | Device AEC and barge-in | e2e/test_e2e.py::test_barge_in | pending |
| P6 | 21 emotions on screen | firmware/test/host test_emotion_map + server test_emotions | pass |
| P7 | Weather on screen | server/tests/test_tools.py::test_weather_tool_shape; firmware snapshot | pass / pending |
| P8 | Clock on idle screen | firmware snapshot test | pending |
| P9 | Wallpapers (upload, show) | firmware snapshot test | pending |
| P10 | Touch: tap to talk / interrupt | firmware/test/host test_gestures | pending |
| P11 | BOOT button: Wi-Fi setup | firmware QEMU run | pending |
| P12 | Battery level and charging | firmware/test/host test_battery | pending |
| P13 | Dim after 60 s, sleep after 290 s on battery | firmware/test/host test_power_timers | pass |
| P14 | Wi-Fi setup portal | firmware QEMU run | pending |
| P15 | Device tools: volume, brightness, theme, screen element, snapshot, reboot, OTA | server/tests/test_tools.py | pass (registry) |
| P16 | OTA with rollback | firmware QEMU run | pending |

## New capabilities

| # | Feature | Test | Status |
|---|---|---|---|
| N1 | Accounts, device binding by one-time code | server/tests/test_accounts.py | pass |
| N2 | Per-user data isolation | server/tests/test_accounts.py::test_isolation | pass |
| N3 | Router: commands → intents → chat | server/tests/test_router.py | pass |
| N4 | Emotion detection, 7 moods → 21 faces | server/tests/test_emotions.py | pass |
| N5 | Realtime bridge to xAI (mock WebSocket) | server/tests/test_realtime_bridge.py | pass |
| N6 | Idle-session guard, 90 s | server/tests/test_session_guard.py, firmware test_silence_guard | pass |
| N7 | Spoken audio fixtures through the pipeline | server/tests/test_audio_fixtures.py | pending |
| N8 | Thinking layer (think_deep) | server/tests/test_layers.py::test_think_deep | pending |
| N9 | Memory: summary every 5 turns, facts | server/tests/test_layers.py::test_summary_cadence | pending |
| N10 | Safety: crisis reply | server/tests/test_layers.py::test_crisis | pending |
| N11 | CRT snapshots of LVGL screens | firmware/test/snapshots | pending |
| N12 | End-to-end: board emulator ⇄ server ⇄ mock xAI | e2e/test_e2e.py | pending |
| N13 | Voice catalog, choice applied to session.update | server/tests/test_voices.py | pass |
| N14 | Voice samples generated once, then cached | server/tests/test_voices.py | pass |
| N15 | Wake phrase settings and settings message | server/tests/test_wakeword.py | pass |
| N16 | Device applies wake setting or downloads model | server/tests/test_wakeword.py | pending |
| N17 | Locale packs (English built in, private overlay) | server/tests/test_locale.py | pass |
