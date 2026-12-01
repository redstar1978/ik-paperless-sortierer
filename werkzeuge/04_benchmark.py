"""Schritt 4: Vergleicht Modelle an einer Stichprobe echter Dokumente.
Das ERSTE Modell ist die Referenz (am besten ein starkes, z.B. anthropic/claude-sonnet-5.5).
Aufruf: python3 04_benchmark.py [--n 40] referenz modell2 modell3 ...
Aktuelle Preise: https://openrouter.ai/models  (Kandidaten mit "structured outputs" wählen)"""
import argparse, json, random, time
from concurrent.futures import ThreadPoolExecutor
from gemeinsam import laden, speichern
from klassifizierer import klassifiziere

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=40); ap.add_argument("modelle", nargs="+"); a = ap.parse_args()
docs = [d for d in laden("docs.json") if len(d["content"] or "") > 200]; kan = laden("korrespondenten.json")
random.seed(7); stichprobe = random.sample(docs, min(a.n, len(docs)))


def lauf(arg):
    m, d = arg; t = time.time()
    try:
        e, u = klassifiziere(m, d, kan); return m, d["id"], e, u.get("cost") or 0, time.time() - t
    except Exception as ex:  # noqa: BLE001
        return m, d["id"], {"fehler": str(ex)[:200]}, 0, time.time() - t


erg = {}
with ThreadPoolExecutor(12) as ex:
    for m, i, e, c, dt in ex.map(lauf, [(m, d) for m in a.modelle for d in stichprobe]):
        erg.setdefault(m, {})[i] = {"e": e, "cost": c, "zeit": dt}
import os
speichern("benchmark-" + str(len([f for f in os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arbeit")) if f.startswith("benchmark")])) + ".json", erg)
speichern("benchmark.json", erg)
ref = erg[a.modelle[0]]
j = lambda x, y: len(set(x) & set(y)) / max(1, len(set(x) | set(y)))
print(f"Referenz: {a.modelle[0]}  (Übereinstimmung in %, Kosten pro Dokument)")
for m in a.modelle:
    r = erg[m]; ok = [i for i in r if "fehler" not in r[i]["e"] and "fehler" not in ref[i]["e"]]
    kosten = sum(v["cost"] for v in r.values()) / len(r); zeit = sum(v["zeit"] for v in r.values()) / len(r)
    if m == a.modelle[0] or not ok:
        print(f"{m:40s} Fehler {len(r) - len(ok)}  ${kosten:.5f}/Dok  {zeit:.1f}s"); continue
    s = lambda f: 100 * sum(f(r[i]["e"], ref[i]["e"]) for i in ok) / len(ok)
    print(f"{m:40s} typ={s(lambda x, y: x['dokumenttyp'] == y['dokumenttyp']):.0f} korr={s(lambda x, y: x['korrespondent'].lower() == y['korrespondent'].lower()):.0f} "
          f"themen={s(lambda x, y: j(x['themen'], y['themen'])):.0f} personen={s(lambda x, y: j(x['personen'], y['personen'])):.0f} "
          f"steuer={s(lambda x, y: (x['steuerrelevant'], x['steuerjahr']) == (y['steuerrelevant'], y['steuerjahr'])):.0f} "
          f"Fehler {len(r) - len(ok)}  ${kosten:.5f}/Dok  {zeit:.1f}s")
