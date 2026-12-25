# Voices, music, sound

The agent cannot listen. Measure, look at spectrograms, and tell the user what nobody has heard.

## Voices: VOICEVOX (Japanese only)

- `voices list` shows speakers, styles and ids. `voices` speaks all lines, `voices 7 9` only these. The engine runs on the CPU and only while the command runs.
- Without notes in `acting.py` a line sounds like reading aloud. Acting comes from notes: own `kana` with accent marks, `speed`, `inton` 1.5 to 2, `ramp` and stretched last vowels
  (`edits`) with `drive` for screams, `breath` and low `vol` for despair, `fx="giant"` for monsters.
- Compare the printed reading with the text literally: names and kanji words are often read wrong. Then write the line in kana.
- Every line is sped up until it fits its window. Above speed 1.5 it becomes hard to understand: give it a longer window or a shorter text.
- Every voice has its own terms and a credit line (`VOICEVOX:name`). Read them before a release; some ask companies to get in touch first, some forbid commercial use.
- Other languages: record the line or make it with a speech tool whose licence allows the use (candidates in the [tool catalogue](tool-catalogue.md)), put it into `ref/` and set `L[3] = dict(wav="ref/line3.wav")`. Set `voice_language` in the timeline.

## Music: ACE-Step 1.5 XL turbo

- `SECTIONS`: short sections (build-up, riff, chorus, dark part, comedy) of 10 to 24 s, not one long song. `musicgen` makes 8 seeds of each, 48 clips took about 5 minutes.
- Choose by picture: `look clips OUT.png chorus_s11 chorus_s23 ...` draws 12 s from 250 to 5000 Hz. Wavy stacked lines = singing. An automatic choice had taken a chorus with 5.7 s of quiet
  intro, exactly under the climax.
- `PICK`: `anchor` is the second at which the band enters, it is snapped to the beat. `PLAN` puts beats of the clip on beats of the film; a sung pickup goes before the bar line.
- Check the tempo with `look tempo`, write it as `bpm`, and prove it with `look grid`: the phase must not walk. The first guess had been 155.45 BPM instead of 161.4.
- Last chorus = the same clip with `up=2` (two semitones), synthesised hits transposed with it.

## Effects and mix

- `events(ev)` places synthesised sounds on beats, sample exact. `sounds.py` has 17 of them; `S(a, b)` layers them, `reverb`, `lp`, `hp`, `pan` shape them.
- `sound` builds music, effects and mix. `look levels` prints the loudness of each stem per section. Hits that are 8 dB too loud make the band between them sound thin although the total is right.
- Targets that worked in the music stem: chorus -14 to -15 LUFS, build-up -26 rising to -23, comedy -24. Whole film -14 LUFS, true peak below -1 dBTP; the mix sets this itself.
- `measure` prints the clearness of each line. Below 4 dB: less music there, a higher `gain` of the role, or a clearer reading.
- Silence is an effect: a hard stop before the last attack makes it bigger than any extra layer. Put it into `SILENCE` and prove it with `look beats 29 41`. A "quiet" drone under a pause had been
  louder than the build-up before it, so nothing stopped.
- To change only the sound of a finished film: `ffmpeg -i film.mp4 -i audio/mix.wav -map 0:v -map 1:a -map 0:s? -c:v copy -c:s copy -c:a aac -b:a 320k new.mp4`.
