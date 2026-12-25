"""Small VOICEVOX ENGINE client. start() launches the engine headless on a free loopback port and stops it when the program ends."""
import atexit
import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

from studio_env import ROOT, WIN, own_home

DIR = ROOT / "tools/voicevox"
_op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_base = None


def start():
    global _base
    if _base:
        return
    exe = next(DIR.glob("engine/**/run.exe" if WIN else "engine/**/run"), None)
    if not exe:
        raise SystemExit("VOICEVOX is not installed: setup.py voicevox")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ, **own_home(DIR / "user"))
    p = subprocess.Popen([str(exe), "--host", "127.0.0.1", "--port", str(port), "--cpu_num_threads", str(min(8, os.cpu_count() or 4))], cwd=exe.parent, env=env,
                         stdout=(DIR / "engine.log").open("w"), stderr=subprocess.STDOUT)
    atexit.register(p.terminate)
    _base = f"http://127.0.0.1:{port}"
    end = time.monotonic() + 600
    while True:
        try:
            req("/version", method="GET")
            return
        except OSError:
            if p.poll() is not None or time.monotonic() > end:
                raise SystemExit(f"VOICEVOX did not start, see {DIR / 'engine.log'}")
            time.sleep(1)


def req(path, params=None, body=None, method="POST"):
    q = "?" + urllib.parse.urlencode(params) if params else ""
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(_base + path + q, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with _op.open(r, timeout=300) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise SystemExit(f"VOICEVOX {path} {params}: HTTP {e.code} {e.read().decode()[:600]}") from e


def audio_query(text, speaker):
    return json.loads(req("/audio_query", {"text": text, "speaker": speaker}))


def synth(query, speaker):
    return req("/synthesis", {"speaker": speaker, "enable_interrogative_upspeak": "false"}, query)


def kana(query):
    """Reading of an audio_query, accent phrases separated by space; ' = accent nucleus, / = pause."""
    out = []
    for ap in query["accent_phrases"]:
        s = ""
        for i, m in enumerate(ap["moras"], 1):
            s += m["text"] + ("'" if i == ap["accent"] else "")
        if ap.get("pause_mora"):
            s += "/"
        out.append(s)
    return " ".join(out)
