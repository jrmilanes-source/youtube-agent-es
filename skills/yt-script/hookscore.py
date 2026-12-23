#!/usr/bin/env python3
"""hookscore.py - score a YouTube hook before you waste a take on it.

Five properties, 0-100 each, and a verdict that is 60% the mean and 40% the weakest one. The
weakest-link weighting is deliberate: a hook with four strong properties and one dead one is a hook
that leaks at the dead one, and averaging hides that.

    python3 hookscore.py hooks.txt            # one hook per line, ranked
    python3 hookscore.py --hook "one line"    # score a single hook
    python3 hookscore.py --json hooks.txt     # machine-readable

WHAT THIS CAN AND CANNOT TELL YOU. Measured against 74 real short-form hooks (first 15 seconds of
auto-captions, top-8 and bottom-8 by views across five channels): it separates deliberately bad
hooks from real ones well, and it separates a creator's own hits from their own misses barely at
all. Treat a low score as a reason to look again, never a high score as a promise.

SPANISH. Each hook is detected as English or Spanish and scored with that language's word lists.
The Spanish lists are a hand translation, NOT calibrated against real Spanish hooks: use them to
compare options against each other, not to compare a Spanish hook with an English one.
"""
import json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
FORMULAS = json.load(open(os.path.join(HERE, "hooks.json"), encoding="utf-8"))["hooks"]

FILLER = {"basically","actually","literally","just","really","very","so","kind","sort","like",
          "guys","hey","welcome","today","video","subscribe","channel"}
VAGUE = {"amazing","incredible","insane","crazy","huge","massive","game","changer","secret",
         "powerful","ultimate","best","revolutionary","mind","blowing","unbelievable"}
CONCRETE = re.compile(r"\b(\d[\d,.]*\s?(%|k|m|x|s|m|h)?|\$\d|\d+\s?(second|minute|hour|day|week|month|year)s?)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|youre|yourself)\b", re.I)
STAKE = re.compile(r"\b(lose|lost|wasting|waste|quit|fail|broke|cost|risk|before|stop|never|die|dying|dead)\b", re.I)
CURIOSITY = re.compile(r"\b(why|how|what|which|until|before|but|nobody|almost|except|reason|actually)\b", re.I)

# Spanish equivalents. Accents that change the meaning (que/qué, como/cómo, estas/estás) are required.
FILLER_ES = re.compile(r"\b(b[aá]sicamente|literalmente|realmente|simplemente|muy|pues|o sea|en plan|hola|"
                       r"buenas|chic[oa]s|gente|bienvenid[oa]s?|hoy|v[ií]deos?|suscr[ií]\w+|canal)\b", re.I)
VAGUE_ES = re.compile(r"\b(incre[ií]bles?|brutal(es)?|impresionantes?|alucinantes?|espectacular(es)?|locura|"
                      r"enormes?|secretos?|poderos[oa]s?|definitiv[oa]s?|revolucionari[oa]s?|"
                      r"(el|la|los|las) mejor(es)?|volar[aá]? la (cabeza|mente))\b", re.I)
# Spanish drops the pronoun, so common second-person verbs count as address too.
YOU_ES = re.compile(r"\b(t[uú]|tus|te|ti|contigo|tuy[oa]s?|usted(es)?|vosotr[oa]s|vuestr[oa]s?|os|"
                    r"eres|estás|tienes|quieres|puedes|haces|sabes|crees|necesitas|debes|deberías|vas|"
                    r"pierdes|llevas|sigues|usas|subes|publicas|grabas|buscas|piensas|dejas|gastas|"
                    r"cometes|empiezas|has|sois|\w+[áé]is)\b", re.I)
STAKE_ES = re.compile(r"\b(pierd\w+|perd(er\w*|iendo|í|iste|ió|ido|imos|ieron)|desperdici\w+|malgast\w+|"
                      r"abandon\w+|fracas\w+|fall(ar|as?|an|é|ó|ando)|arruin\w+|cuestan?|cost(ó|ar\w*)|"
                      r"riesgos?|arriesg\w+|antes|dej(a|ad|e|en|ar) de|nunca|jamás|"
                      r"muer(e|es|en|to|ta|tos|tas)|morir|murió)\b", re.I)
CURIOSITY_ES = re.compile(r"\b(por qué|cómo|qué|cuál(es)?|hasta|antes|pero|nadie|casi|excepto|salvo|"
                          r"raz[oó]n|motivo|en realidad)\b|¿\s*(por que|como|que|cual(es)?)\b", re.I)
CLOSED_ES = re.compile(r"\b(porque|por culpa de|debido a|as[ií] que|para que|lo que significa)\b", re.I)

ES_WORDS = set("de la el los las que y en un una por con para tu tus te si es lo más mi se su al del "
               "esto esta este estos estas como cómo qué yo pero sin".split())
EN_WORDS = set("the of and to in you your is are this that i my for with it on how why what if do "
               "not from was will an at be by but so without".split())

def is_spanish(t):
    w = words(t)
    es, en = sum(x in ES_WORDS for x in w), sum(x in EN_WORDS for x in w)
    if es != en: return es > en
    return bool(re.search(r"[áéíóúñ¿¡]", t, re.I))

def words(t): return re.findall(r"(?:[^\W_]|['%$€.])+", t.lower())

def specificity(t):
    w = words(t)
    if not w: return 0
    nums = len(CONCRETE.findall(t))
    if is_spanish(t):
        vague, filler = len(VAGUE_ES.findall(t)), len(FILLER_ES.findall(t))
    else:
        vague = sum(1 for x in w if x in VAGUE)
        filler = sum(1 for x in w if x in FILLER)
    s = 34 + nums * 22 - vague * 16 - filler * 5
    # proper nouns that are not sentence-initial read as named things
    s += min(18, 6 * sum(1 for x in t.split()[1:] if x[:1].isupper()))
    return max(0, min(100, s))

def address(t):
    you = YOU_ES if is_spanish(t) else YOU
    n = len(you.findall(t))
    first = 30 if you.search(" ".join(t.split()[:6])) else 0
    return max(0, min(100, 26 + n * 20 + first))

def stakes(t):
    n = len((STAKE_ES if is_spanish(t) else STAKE).findall(t))
    return max(0, min(100, 22 + n * 26 + (14 if CONCRETE.search(t) else 0)))

def curiosity(t):
    es = is_spanish(t)
    n = len((CURIOSITY_ES if es else CURIOSITY).findall(t))
    q = 18 if t.strip().endswith("?") else 0
    # a hook that resolves itself has no gap left
    closed = -18 if (CLOSED_ES.search(t) if es else re.search(r"\b(because|so that|which means)\b", t, re.I)) else 0
    return max(0, min(100, 24 + n * 17 + q + closed))

def brevity(t):
    n = len(words(t))
    if n == 0: return 0
    # 9-24 words is the band a spoken hook lands in at ~150wpm inside 10 seconds
    if 9 <= n <= 24: return 100
    if n < 9:  return max(30, 100 - (9 - n) * 11)
    return max(10, 100 - (n - 24) * 7)

PROPS = [("SPECIFICITY", specificity), ("ADDRESS", address), ("STAKES", stakes),
         ("CURIOSITY", curiosity), ("BREVITY", brevity)]

def classify(t):
    best, hits = None, 0
    for f in FORMULAS:
        n = sum(1 for p in f["match"] if re.search(p, t, re.I))
        if n > hits: best, hits = f, n
    return (best["name"] if best else "Unclassified"), hits

def score(t):
    parts = {n: fn(t) for n, fn in PROPS}
    vals = list(parts.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))
    name, hits = classify(t)
    return parts, verdict, name, hits

def band(v): return "STRONG" if v >= 72 else "WORKABLE" if v >= 55 else "WEAK"

def report(t, parts, verdict, name, hits):
    print(f"\n  {t.strip()}")
    print(f"  {'-' * min(72, max(20, len(t.strip())))}")
    for k, v in parts.items():
        print(f"    {k:<12} {v:3d}  {'#' * (v // 5)}")
    print(f"    {'VERDICT':<12} {verdict:3d}  {band(verdict)}")
    print(f"    formula      {name}" + (f"  ({hits} pattern{'s' if hits != 1 else ''} matched)" if hits else "  (no formula matched - that is usually a summary, not a hook)"))
    low = min(parts, key=parts.get)
    print(f"    weakest      {low} - {(FIX_ES if is_spanish(t) else FIX)[low]}")

FIX = {
 "SPECIFICITY": "swap one adjective for a number, a name or a date",
 "ADDRESS": "say 'you' in the first six words",
 "STAKES": "name what it costs them to keep doing it the current way",
 "CURIOSITY": "cut the half of the sentence that answers itself",
 "BREVITY": "9 to 24 words. Read it out loud and stop where you run out of breath",
}

FIX_ES = {
 "SPECIFICITY": "cambia un adjetivo por una cifra, un nombre o una fecha",
 "ADDRESS": "háblale de tú en las seis primeras palabras",
 "STAKES": "di qué le cuesta seguir haciéndolo como hasta ahora",
 "CURIOSITY": "quita la mitad de la frase que se responde sola",
 "BREVITY": "de 9 a 24 palabras. Léelo en voz alta y corta donde te quedes sin aire",
}

def main():
    a = sys.argv[1:]
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    if "--hook" in a:
        lines = [a[a.index("--hook") + 1]]
    elif a and os.path.exists(a[0]):
        lines = [l for l in open(a[0], encoding="utf-8-sig").read().splitlines() if l.strip()]
    else:
        print(__doc__); sys.exit(1 if not a else 0)
    out = []
    for t in lines:
        t = unicodedata.normalize("NFC", t)  # accents typed as two characters still match
        parts, verdict, name, hits = score(t)
        out.append({"hook": t.strip(), "properties": parts, "verdict": verdict,
                    "band": band(verdict), "formula": name, "matched": hits})
    out.sort(key=lambda r: -r["verdict"])
    if as_json:
        print(json.dumps([{k: v for k, v in r.items() if k != "matched"} for r in out], indent=1)); return
    for r in out:
        report(r["hook"], r["properties"], r["verdict"], r["formula"], r["matched"])
    if len(out) > 1:
        print(f"\n  winner: {out[0]['hook'].strip()}  ({out[0]['verdict']}, {out[0]['band']})\n")

if __name__ == "__main__":
    main()
