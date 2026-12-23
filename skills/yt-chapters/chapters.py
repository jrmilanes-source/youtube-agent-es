#!/usr/bin/env python3
"""chapters.py - YouTube chapters from a timestamped transcript.

    python3 chapters.py transcript.srt            # or .vtt / whisper .json
    python3 chapters.py transcript.srt --target 8 --json

Prints a description block you can paste straight under a video. YouTube's own rules, enforced here
rather than assumed: the list must start at 00:00, needs at least three entries, and each chapter
must be at least 10 seconds long. A block that breaks any of those silently does not become
chapters, which is why this checks instead of trusting.

Boundaries come from the gaps - the pauses you actually took between sections - scored by how long
the pause was and how much the vocabulary changes across it. It is a first draft you retitle, not a
summariser.
"""
import json, os, re, sys, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-edit"))
from deadair import load, parse_ts  # noqa: E402  (same parser, one implementation)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "yt-script"))
from hookscore import is_spanish  # noqa: E402

STOP = set("the a an of for to in on and or is are was were be been with this that it as at by from "
           "you your i my we our they them he she but so if then than there here what which who how "
           "when where why not no yes do does did just really very like about into over out up down "
           "can could will would should have has had get got make made go going went one two".split())

# Only words of four letters or more: shorter ones never reach this list.
STOP_ES = set("para pero porque como cómo cuando cuándo donde dónde quien quién cual cuál cuales este esta "
              "esto estos estas ese esos esas aquel aquella aquello está están estás estoy estamos estaba "
              "estar unos unas ellos ellas nosotros vosotros usted ustedes nuestro nuestra vuestro vuestra "
              "suyo suya tuyo mío sobre entre desde hasta hacia según durante mediante contra también "
              "tampoco además entonces luego después antes ahora aquí allí ahí siempre nunca todavía aunque "
              "mientras pues bueno vale vamos vais mira digamos decir digo dice dicen hacer hace haces hacen "
              "hago hacemos haciendo hecho hizo tener tiene tienes tienen tengo tenemos tenéis tenía haber "
              "habrá había habían puede puedes pueden puedo podemos podéis poder podría quiere quieres "
              "quiero querer queremos debe debes deben sería será serán eres somos sois fueron fuera sido "
              "siendo todo toda todos todas cada otro otra otros otras mismo misma mucho mucha muchos muchas "
              "poco poca algo alguien algún alguna algunos algunas nada nadie ningún ninguna solo sólo "
              "tanto tanta casi quizá quizás cosa cosas básicamente literalmente realmente simplemente "
              "sabes sabéis hola gente chicos vídeo video vídeos videos canal veis verás vemos dentro "
              "parte forma manera tipo primero primera segundo segunda último última viene vienen siguiente tres "
              "cuatro cinco".split())

def keywords(text, es=False):
    if es: return {w for w in re.findall(r"[^\W\d_]{4,}", text.lower()) if w not in STOP_ES}
    return {w for w in re.findall(r"[a-z']{4,}", text.lower()) if w not in STOP}

def draft_title(text, es):
    low = text.lower()
    # ties go to the word said first, so the same file always gives the same draft
    kw = sorted(keywords(text, es), key=lambda w: (-low.count(w), low.find(w)))[:3]
    if es: return " ".join(kw).capitalize() or "Sección"
    return " ".join(w.capitalize() for w in kw) or "Section"

def mmss(t):
    t = int(t); h, m, s = t // 3600, (t % 3600) // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

def main():
    a = sys.argv[1:]
    as_json = "--json" in a; a = [x for x in a if x != "--json"]
    target = int(a[a.index("--target") + 1]) if "--target" in a else 7
    a = [x for x in a if not x.startswith("--") and not x.isdigit()]
    if not a or not os.path.exists(a[0]): print(__doc__); sys.exit(1)
    cues = load(a[0])
    if len(cues) < 6: print("too few cues to chapter"); sys.exit(1)
    cues = [(s, e, unicodedata.normalize("NFC", t)) for s, e, t in cues]
    es = is_spanish(" ".join(c[2] for c in cues))
    dur = cues[-1][1]
    cand = []
    for i in range(1, len(cues)):
        gap = cues[i][0] - cues[i - 1][1]
        before = " ".join(c[2] for c in cues[max(0, i - 12):i])
        after = " ".join(c[2] for c in cues[i:i + 12])
        kb, ka = keywords(before, es), keywords(after, es)
        shift = 1 - (len(kb & ka) / len(kb | ka)) if (kb | ka) else 0
        cand.append((gap * 1.6 + shift * 3.2, cues[i][0], i))
    cand.sort(reverse=True)
    picked, MIN = [0.0], 10.0
    for _, t, i in cand:
        if len(picked) >= target: break
        if all(abs(t - p) >= MIN for p in picked) and dur - t >= MIN:
            picked.append(t)
    picked.sort()
    chapters = []
    for n, t in enumerate(picked):
        end = picked[n + 1] if n + 1 < len(picked) else dur
        text = " ".join(c[2] for c in cues if c[0] >= t and c[1] <= end)
        title = draft_title(text, es)
        chapters.append({"start": round(t, 2), "label": mmss(t), "draft_title": title,
                         "seconds": round(end - t, 2)})
    ok = len(chapters) >= 3 and chapters[0]["start"] == 0 and all(c["seconds"] >= MIN for c in chapters)
    if as_json:
        print(json.dumps({"valid": ok, "chapters": chapters}, indent=1)); return
    print()
    for c in chapters: print(f"  {c['label']} {c['draft_title']}")
    print(f"\n  {len(chapters)} chapters"
          f"{'' if ok else '  -- INVALID: YouTube needs 3+, a 00:00 first entry and 10s minimum each'}")
    print("  Retitle every line before pasting. These are the topic words, not your words.\n")

if __name__ == "__main__":
    main()
