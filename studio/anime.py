"""anime: one command for the whole film.

  anime new NAME [from=OTHER]         new project from the template, or with the plans of an own project (next episode) -> ROOT/projects/NAME
  anime PROJECT COMMAND ...           PROJECT is a name in ROOT/projects or a path

  info                                timeline: shots with start, frames and beats, lines, hits
  key seeds=1,2,3 [only=s01]          key pictures of shots.py            pick s01=2 ...    choose one
  move tag=v1 [only=s01] [seed=1]     motion of shots.py
  finish TAG [shot ...]               24 fps and 1080p
  gfx [id ...] | look id | debug id 0 graphics
  voices [n ...] | list [name]        spoken lines
  musicgen [section ...] [seeds=8]    music candidates                    look clips|tempo|grid|levels|beats ...
  sound                               music, effects and mix
  cut OUT.mp4 [sub=de] [stills=DIR@20,300]
  rig build NAME PICTURE LAYERS | rig look NAME | rig SHOT   figure in layers: talks, listens, blinks without the video model
  camera SHOT | camera look SHOT      camera move through a still: near passes far, without the video model
  clip SHOT FILE | song NAME FILE     material from Blender, Manim, p5.js, own music
  watch FILM.mp4 | watch raw TAG      contact sheets for the eyes         watch pairs TAG: all shots at a glance, watch blind TAG1 TAG2: which take is better
  measure [FILM.mp4]                  numbers                             flash FILM.mp4: only the flash check
  run JOBS.json                       own job list for studio.py          sheet OUT.jpg COLUMNS WIDTH files ...

Every command explains itself with: anime PROJECT COMMAND help
Long commands (key, move, musicgen, finish) belong into the background with a notification; their log lies in ROOT/work/PROJECT/jobs_*.log.
"""
import errno
import os
import re
import shutil
import subprocess
import sys

from studio_env import ENV, HERE, ROOT, SANDBOX, die_together, timeline

TOOL = {"key": ["jobs.py", "key"], "pick": ["jobs.py", "pick"], "move": ["jobs.py", "move"], "musicgen": ["music.py", "gen"], "sound": ["music.py", "mix"], "finish": ["finish.py"],
        "gfx": ["gfx.py"], "voices": ["voices.py"], "look": ["look.py"], "cut": ["cut.py"], "watch": ["watch.py"], "measure": ["measure.py"], "flash": ["flash.py"], "rig": ["rig.py"], "camera": ["camera.py"], "run": ["run.py"], "sheet": ["sheet.py"], "mix": ["mix.py"],
        "clip": ["clip.py", "clip"], "song": ["clip.py", "song"]}


def main():
    a = sys.argv[1:]
    try:
        os.getcwd()
    except FileNotFoundError:                                                   # the folder of the shell was deleted; torch cannot load its libraries then
        os.chdir(ROOT)
    if len(a) < 2 or a[0] in ("help", "-h", "--help"):
        sys.exit(__doc__)
    if a[0] == "new":
        if not re.fullmatch(r"[A-Za-z0-9_-]+", a[1]):
            sys.exit("project names: letters, digits, - and _")
        d = ROOT / "projects" / a[1]
        if d.exists():
            sys.exit(f"{d} exists already")
        src = ROOT / "projects" / a[2][5:] if a[2:] and a[2].startswith("from=") else ROOT / "template"
        if not (src / "timeline.json").is_file():
            sys.exit(f"no project to copy: {src}")
        shutil.copytree(src, d, ignore=shutil.ignore_patterns("__pycache__", "*.mp4", "*.srt", "audio", "picks.json"))
        print("new project", d, "- start with PRODUCTION.md and timeline.json")
        return
    d = ROOT / "projects" / a[0] if (ROOT / "projects" / a[0]).is_dir() else os.path.abspath(a[0])
    if not os.path.isfile(os.path.join(d, "timeline.json")):
        sys.exit(f"no project: {d}")
    if a[1] == "info":
        from pathlib import Path
        t = timeline(Path(d))
        print(f"{t.get('title', '')}: {t['seconds']:.3f} s, {t['frames']} frames, {t['fps']} fps, {t['bpm']} BPM, one beat = {t['frames_per_beat']} frames")
        for s in t["shots"]:
            print(f"  {s['id']:6s} frame {s['start']:5d} +{s['frames']:4d}   beat {s['beat']:6.1f} +{s['beats']:<5g} {s.get('desc', '')[:110]}")
        for l in t["lines"]:
            print(f"  line {l['n']:2d} beat {l['beat']:g} to {l['until']:g}  {l['who']}: {l['text']}")
        print("  hits", t["hits"])
        return
    if a[1] not in TOOL:
        sys.exit(__doc__)
    script, *first = TOOL[a[1]]
    if a[2:] == ["help"]:
        print((HERE / script).read_text(encoding="utf-8").split('"""')[1])
        return
    try:
        (ROOT / "work").mkdir(exist_ok=True)
        locked = not os.access(ROOT / "work", os.W_OK)
    except OSError as e:
        if e.errno not in (errno.EROFS, errno.EACCES, errno.EPERM):
            raise
        locked = True
    if locked:
        sys.exit(f"{ROOT} is read only here. {SANDBOX}")
    env = dict(os.environ, ANIME_PROJECT=str(d), ANIME_STUDIO_HOME=str(ROOT), PYTHONPATH=os.pathsep.join((str(HERE), str(d))), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
               PATH=os.pathsep.join((str(ROOT / "bin"), os.environ["PATH"])))
    sys.stdout.flush()
    die_together()
    sys.exit(subprocess.run([ENV["STUDIO_TOOLS_PYTHON"], "-u", str(HERE / script), *first, *a[2:]], env=env).returncode)


if __name__ == "__main__":
    main()
