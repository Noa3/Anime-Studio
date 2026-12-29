# Voices, music, sound

The agent cannot listen. Measure, look at spectrograms, and tell the user what nobody has heard.

## Voices: VOICEVOX (Japanese)

- `voices list` shows speakers, styles and ids. `voices` speaks all lines, `voices 7 9` only these. The engine runs on the CPU and only while the command runs.
- Without notes in `acting.py` a line sounds like reading aloud. Acting comes from notes: own `kana` with accent marks, `speed`, `inton` 1.5 to 2, `ramp` and stretched last vowels
  (`edits`) with `drive` for screams, `breath` and low `vol` for despair, `fx="giant"` for monsters.
- Compare the printed reading with the text literally: names and kanji words are often read wrong. Then write the line in kana.
- Every line is sped up until it fits its window. Above speed 1.5 it becomes hard to understand: give it a longer window or a shorter text.
- Every voice has its own terms and a credit line (`VOICEVOX:name`). Read them before a release; some ask companies to get in touch first, some forbid commercial use.

## Voices in other languages

- VOICEVOX speaks other languages only with an accent. Record the line, or make it with a speech tool that is native in this language, put it into `ref/` and set `L[3] = dict(wav="ref/line3.wav")`. Then `sound` treats it like every other line. Set `voice_language` in the timeline.
- First one sample line per candidate voice. The user listens and chooses, then the whole dialogue.
- For a film that gets published: [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (Apache-2.0, runs locally, 10 languages) makes a voice from a description. Tried in English: 8 samples of 12 s
  in under two minutes, 4.3 GB of video memory. Use its Base model to clone the chosen sample for more takes, make 5 to 9 takes per line with an acting note each, and choose by transcript, pitch range and speaker likeness.
  Write an invented name the way it is spoken, and check the transcript of the finished mix as well: a pop or sparkle on the first letter turned "hands" into "pans".
- Only for drafts: `edge-tts` is free, but it uses the online service of the Edge browser, and we found no permission to publish its voices. ElevenLabs allows only [non-commercial use](https://elevenlabs.io/terms-of-use) without a paid plan. Both send the text to a server.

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

## Dialogue over music without `sound`

`sound` sets the level of every line and lowers the music under it. Only for a film that was cut elsewhere:

- Bring every line to its level **before** the voice track is put together. `loudnorm` over a whole track that is mostly silence does little: one line of a second in ten seconds rose by 0.7 dB.
- Start a line at its place or 0.15 s after the end of the one before, whichever is later, and keep its natural speed.
- Lower the music with the voice as control signal: `[music][voice]sidechaincompress=threshold=0.012:ratio=14:attack=8:release=280`, then `amix=normalize=0` and `alimiter=limit=0.9`.
- Measure with `volumedetect` during a line and in a gap. The line has to be several dB louder than the music in the gap.
- The last line is longer than the picture: hold the last frame with `tpad=stop_mode=clone:stop_duration=2` instead of cutting the line off with `-shortest`.
