"""Music and sound in beats. Sounds: sounds.py in ROOT/tools/studio (thump, boom, whoosh, riser, impact, bell, sparkle, glass, wind, choir, brass ...)."""
from sounds import *

# sections for ACE-Step: 10 to 24 s, several short ones are better than one song. lyrics "[Instrumental]" or "[Chorus]\\n..." in kana
SECTIONS = {
    "main": dict(dur=14, key="D minor", lyrics="[Instrumental]", tags="explosive anime opening, distorted electric guitars, fast drums, orchestra hits, strings, hopeful, 160 bpm, instrumental"),
}
# chosen clip per name: seed, bpm = true tempo ("look tempo"), anchor = second in the raw clip at which the band enters ("look clips"), clip = other source, up = semitones
PICK = {
    "main": dict(seed=91, bpm=160.0),
}
# clip, beat inside the clip, beat of the film, beats, gain dB, optional: starts so many dB lower and grows
PLAN = [
    ("main", 0, 6, 10, 0.0),
]
SILENCE = [(5, 6)]                                                               # beats without any music, right before the jump


def layers(cv):
    """Beds under and between the clips."""
    t = tt(bt(5))
    place(cv, lp(np.sin(2 * np.pi * 73.4 * t) + 0.5 * np.sin(2 * np.pi * 110.2 * t), 400) * np.minimum(1, t / 0.5) * 0.08, 0)


def hits(cv):
    """Accents of the music, mixed 8 dB below this level."""
    place(cv, S(timpani(60, 2.0), brass([hz(m) for m in (38, 50, 57, 62, 65)], bt(2), 0.01, 0.4, 0.2, 1.0, 0.5)), bt(6), 0.9)


def events(ev):
    """ev(name, beat, sound, gain, pan, delay in seconds)"""
    ev("wind", 0, wind(bt(6), 1, 0.7), 0.4)
    ev("jump", 6, S(whoosh(bt(4), 300, 6500, 1.0, 2.0, 2) * 0.8, impact(100, 0.3, False, 3)), 0.9)
    ev("title slam", 10, S(impact(65, 0.5, True, 4, 2.2), boom(3.0, 2.0, 5, 0.8)[:, :int(2.2 * SR)]), 1.0)
    ev("sparkle", 10, sparkle(2.0, 6), 0.4, dt=0.1)
