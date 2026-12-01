"""Schritt 5: Sortiert ALLE Dokumente mit einem Modell (nur lesen + KI, ändert in Paperless noch nichts).
Aufruf: python3 05_sortieren.py MODELL [--nur-strittig]  (THREADS=12 per Umgebungsvariable)
Ablauf wie im Dienst: erst die beiden günstigen Modelle aus config.json, dann der Schiedsrichter mit --nur-strittig.
Unterbrechen ist ok – beim nächsten Aufruf geht es dort weiter."""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from gemeinsam import laden, pfad
from klassifizierer import klassifiziere

modell = sys.argv[1]
aus = pfad(f"sortiert-{modell.replace('/', '_')}.jsonl")
docs = laden("docs.json"); kan = laden("korrespondenten.json")
if "--nur-strittig" in sys.argv:
    ids = set(laden("strittig.json")); docs = [d for d in docs if d["id"] in ids]
fertig = set()
if os.path.exists(aus):
    zeilen = [json.loads(l) for l in open(aus, encoding="utf-8")]
    zeilen = [z for z in zeilen if "fehler" not in z["e"]]          # Fehler werden wiederholt
    open(aus, "w", encoding="utf-8").write("".join(json.dumps(z, ensure_ascii=False) + "\n" for z in zeilen))
    fertig = {z["id"] for z in zeilen}
todo = [d for d in docs if d["id"] not in fertig]
lock = threading.Lock(); stand = {"n": 0, "kosten": 0.0}
f = open(aus, "a", encoding="utf-8")


def lauf(d):
    e, u = {"fehler": "?"}, {}
    for _ in range(2):
        try:
            e, u = klassifiziere(modell, d, kan); break
        except Exception as ex:  # noqa: BLE001
            e = {"fehler": str(ex)[:200]}
    with lock:
        f.write(json.dumps({"id": d["id"], "e": e, "cost": u.get("cost") or 0}, ensure_ascii=False) + "\n"); f.flush()
        stand["n"] += 1; stand["kosten"] += u.get("cost") or 0
        if stand["n"] % 100 == 0:
            print(f"{modell}: {stand['n']}/{len(todo)}  ${stand['kosten']:.2f}", flush=True)


with ThreadPoolExecutor(int(os.environ.get("THREADS", "12"))) as ex:
    list(ex.map(lauf, todo))
print(f"{modell}: fertig, {stand['n']} Dokumente, ${stand['kosten']:.2f}. Fehler: "
      f"{sum(1 for l in open(aus, encoding='utf-8') if chr(34) + 'fehler' + chr(34) in l)} (bei Fehlern einfach erneut aufrufen, z.B. mit THREADS=4)")
