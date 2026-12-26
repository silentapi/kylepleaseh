"""Monster Town music beds and sound effects from ElevenLabs (D-038). Paid; covered by the owner's series spending statement.

Cached by request hash under audio/gen/, every call logged in audio/gen/ledger.jsonl. Files are ours to use (ElevenLabs Starter terms).
  python productions/monster-town/tools/audiogen.py plan|run [music|sfx]
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

P = Path(__file__).resolve().parents[1]
OUT = P / "audio" / "gen"
OWNER = "you can spend whatever credits you need to just get five fully built videos (owner, 2026-12-26)"

STYLE = "Instrumental only, no vocals. Kids horror-comedy TikTok background music, catchy, loopable, clean mix that sits under narration."
MUSIC = {
    "ep1_shadows": "Sneaky mischievous pizzicato strings and a whistled melody over a soft bouncy trap beat, golden-hour warmth that turns eerie, minor key, 120 bpm.",
    "ep2_taker": "Creepy music box melody, ticking clock percussion, deep 808 bass, tense spooky trap beat, minor key, 130 bpm.",
    "ep3_looker": "Eerie wide choir pads and a plinky celesta riff over a slow heavy hip-hop beat, ominous and huge, something watching from the sky, 90 bpm.",
    "ep4_swapper": "Playful ghostly theremin melody, church-bell accents, bouncy swing beat, spooky-silly Halloween vibe, 125 bpm.",
    "ep5_listener": "Quiet tiptoe pizzicato and soft marimba, sneaky cartoon stealth music with muted kick, suspenseful and funny, 115 bpm.",
}
SFX = {  # name: (prompt, seconds)
    "card_slam": ("Heavy cinematic impact hit with a short metallic ring, horror trailer stinger", 1.5),
    "stinger": ("Sudden horror jump-scare string screech and boom", 2.0),
    "riser": ("Creepy tension riser, rising strings and breath, ends abruptly", 3.0),
    "whoosh_dark": ("Fast dark whoosh transition", 1.0),
    "heartbeat": ("Slow loud heartbeat, two beats", 2.0),
    "clock_tick": ("Old clock ticking, five ticks", 3.0),
    "gasp_crowd": ("Small crowd of people gasping in shock", 1.5),
    "cheer_crowd": ("Small town crowd cheering and clapping happily", 3.0),
    "flashlight_click": ("Big flashlight switch click on", 0.5),
    "raspberry": ("Cartoon raspberry blowing sound, silly", 1.0),
    "snap_back": ("Cartoon rubber band snap and magical click into place", 1.0),
    "wind_eerie": ("Eerie evening wind through trees, soft", 4.0),
    "grate_creak": ("Metal storm drain grate creaking open slowly", 2.0),
    "growl_low": ("Deep low monster growl from a drain, creepy but not gory", 2.5),
    "bell_midnight": ("Big clock tower bell, single deep dong with long ring", 3.0),
    "pots_bang": ("Pots and pans banged together loudly", 1.5),
    "suck_whoosh": ("Cartoon monster getting sucked down a drain, swirling whoosh and pop", 2.0),
    "rumble_sky": ("Deep ominous rumble from the sky, giant presence", 3.0),
    "phone_buzz": ("Smartphone vibrating and ringing on a roof", 2.0),
    "wind_gust": ("Sudden gust of wind", 1.5),
    "float_hum": ("Magical eerie levitation hum, rising", 2.5),
    "mirror_shine": ("Bright glass shine sparkle ding", 1.0),
    "pigeon_flutter": ("Pigeon wings flutter and land", 1.5),
    "bell_ding": ("Church tower bell, one clear loud ding", 2.5),
    "ghost_whoosh": ("Spooky ghost wail flying past", 2.0),
    "bell_clunk": ("Muffled dull clunk of a bell stuffed with wool", 1.0),
    "ringtone_ding": ("Phone ringtone that sounds like a small bell, ding ding", 1.5),
    "gurgle": ("Loud cartoon stomach gurgle", 1.5),
    "sniff_giant": ("Giant creature sniffing loudly", 2.0),
    "splash_big": ("Huge splash of something heavy falling into a lake", 2.5),
    "knock3": ("Three slow knocks on a wooden dock at night", 2.5),
    "sneeze": ("Cartoon man sneezing loudly", 1.0),
    "tiptoe": ("Cartoon tiptoe footsteps, sneaky", 2.0),
    "fart_mega": ("Enormous long cartoon fart blast, comedic, rumbling", 3.0),
    "boo_scare": ("Cartoon monster shriek of fright, comedic", 1.5),
    "spin_up": ("Slot machine counter spinning up fast", 1.5),
}


def key(kind, prompt, extra):
    return hashlib.sha256(json.dumps([kind, prompt, extra]).encode()).hexdigest()[:20]


def call(kind, name, prompt, extra):
    k = key(kind, prompt, extra)
    out = OUT / kind / f"{name}_{k}.mp3"
    if out.exists():
        return name, str(out), "cached"
    out.parent.mkdir(parents=True, exist_ok=True)
    if kind == "music":
        url, body = "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192", {"prompt": prompt, "music_length_ms": extra}
    else:
        url, body = "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128", {"text": prompt, "duration_seconds": extra, "prompt_influence": 0.5}
    for attempt in range(3):
        try:
            r = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=400) as resp:
                out.write_bytes(resp.read())
            break
        except urllib.error.HTTPError as e:
            msg = e.read()[:300]
            if e.code < 500 and e.code != 429:
                raise RuntimeError(f"{name}: {e.code} {msg}")
            time.sleep(5 * (attempt + 1))
    with open(OUT / "ledger.jsonl", "a") as f:
        f.write(json.dumps({"kind": kind, "name": name, "key": k, "prompt": prompt, "extra": extra, "file": out.name, "owner": OWNER,
                            "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    return name, str(out), "new"


def jobs(which):
    j = []
    if which in ("all", "music"):
        j += [("music", n, f"{p} {STYLE}", 64000) for n, p in MUSIC.items()]
    if which in ("all", "sfx"):
        j += [("sfx", n, p, d) for n, (p, d) in SFX.items()]
    return j


def path(kind, name):
    """Cached file for a named music bed or effect (raises if not generated)."""
    if kind == "music":
        return OUT / "music" / f"{name}_{key('music', MUSIC[name] + ' ' + STYLE, 64000)}.mp3"
    p, d = SFX[name]
    return OUT / "sfx" / f"{name}_{key('sfx', p, d)}.mp3"


if __name__ == "__main__":
    cmd, which = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "all")
    j = jobs(which)
    todo = [x for x in j if not (OUT / x[0] / f"{x[1]}_{key(x[0], x[2], x[3])}.mp3").exists()]
    print(f"{len(todo)} of {len(j)} to generate")
    if cmd == "run":
        with ThreadPoolExecutor(3) as ex:
            for name, out, st in ex.map(lambda x: call(*x), todo):
                print(st, name, flush=True)
