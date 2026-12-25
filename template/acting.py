"""Voices. "voices list" shows all speakers and styles. Read the terms of a voice before a release, references/voice-music-sound.md of the skill."""
# who: VOICEVOX style id, credit line that has to be published, fx (plain, deep, giant, announcer, system), gain = starting level in the mix
ROLES = {
    "girl": dict(id=2, credit="VOICEVOX:四国めたん", fx="plain", gain=0.55),
}
# line number: acting notes. Without notes the engine speaks with its own reading and melody. kana: ' accent, / phrase, 、 pause; edits: (phrase, mora, pitch p and vowel length v)
L = {
    2: dict(id=6, kana="イッ'ケエエエ", speed=1.0, pitch=0.03, inton=1.8, vol=1.8, ramp=(0.0, 0.3), drive=3.0, edits=[(0, -1, dict(v=3.0)), (0, -2, dict(v=1.6))]),
}
