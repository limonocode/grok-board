"""xAI voice catalog, per-device voice choice and cached English voice samples.

Catalog source: docs.x.ai, Text to Speech > Voices (checked 2026-12-12). The live list is
GET https://api.x.ai/v1/tts/voices; the server refreshes the catalog from it and falls back to this
snapshot. Voice IDs are case-insensitive. Samples cost API balance, so they are generated once per
(voice, text) and served from disk afterwards."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable

DEFAULT_VOICE = "carina"
SAMPLE_TEXT = "Hi! I'm your desk companion. Ask me anything, or just tell me how your day went."

# (voice_id, description) as listed on docs.x.ai
CATALOG: tuple[tuple[str, str], ...] = (
    ("carina", "Soft, empathetic, and soothing"),
    ("zagan", "Powerful, dramatic, and unmistakable"),
    ("helix", "Bold, dynamic, and adrenaline-fueled"),
    ("orion", "Rich, cinematic, and resonant"),
    ("luna", "Gentle, patient, and deeply nurturing"),
    ("iris", "Friendly, upbeat, and naturally charming"),
    ("altair", "Elegant, refined, and effortlessly premium"),
    ("zenith", "Sharp, focused, and driven"),
    ("perseus", "Strong, confident, and trustworthy"),
    ("helios", "Upbeat, energetic, and endlessly versatile"),
    ("lux", "Grounded, calm, and quietly wise"),
    ("kepler", "Inventive, forward-thinking, and charismatic"),
    ("rigel", "Precise, professional, and calmly confident"),
    ("cosmo", "Bright, curious, and easy to follow"),
    ("celeste", "Compassionate, confident, and reassuring"),
    ("ursa", "Friendly, warm, and steadfast"),
    ("sirius", "Quick-witted, clever, and playful"),
    ("lumen", "Warm, articulate, and engaging"),
    ("castor", "Charismatic, down-to-earth, and easygoing"),
    ("naksh", "Warm, thoughtful, and wise"),
    ("atlas", "Confident, commanding, and reassuring"),
    ("aurora", "Serene, steady, and radiant"),
    ("liora", "Calm, grounded, and luminous"),
    ("ara", "Warm and friendly"),
    ("eve", "Energetic and upbeat"),
    ("leo", "Authoritative and strong"),
    ("rex", "Confident and clear"),
    ("sal", "Smooth and balanced"),
)

VOICE_IDS = tuple(v for v, _ in CATALOG)


def normalize(voice_id: str) -> str:
    v = (voice_id or "").strip().lower()
    if v not in VOICE_IDS:
        raise ValueError(f"unknown voice: {voice_id!r}")
    return v


class SampleCache:
    """Generate each (voice, text) sample once via an injected TTS function, then serve from disk."""

    def __init__(self, directory: Path, tts: Callable[[str, str], bytes]):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.tts = tts
        self.generated = 0

    def path_for(self, voice_id: str, text: str = SAMPLE_TEXT) -> Path:
        h = hashlib.sha256(f"{normalize(voice_id)}|{text}".encode()).hexdigest()[:16]
        return self.dir / f"{normalize(voice_id)}-{h}.mp3"

    def get(self, voice_id: str, text: str = SAMPLE_TEXT) -> Path:
        p = self.path_for(voice_id, text)
        if not p.exists():
            data = self.tts(normalize(voice_id), text)
            tmp = p.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(p)
            self.generated += 1
        return p
