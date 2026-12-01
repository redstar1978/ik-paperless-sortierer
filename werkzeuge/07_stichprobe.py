"""Schritt 7: Zeigt eine Stichprobe ALT gegen NEU – mit dem Nutzer durchgehen, bevor etwas angewendet wird.
Aufruf: python3 07_stichprobe.py [anzahl] [suchwort]"""
import random, sys
from gemeinsam import laden

plan = laden("plan.json"); docs = {d["id"]: d for d in laden("docs.json")}
n = int(sys.argv[1]) if len(sys.argv) > 1 else 20; such = sys.argv[2].lower() if len(sys.argv) > 2 else ""
liste = [d for d in plan["dokumente"] if not such or such in str(d).lower()]
random.seed(); 
for d in random.sample(liste, min(n, len(liste))):
    o = docs[d["id"]]
    print(f"#{d['id']} ALT: {o['title'][:60]} | {o['alt_korr_roh']} | {o['alt_typ']} | {', '.join(o['alt_tags'][:5])}")
    print(f"      NEU: {d['titel'][:60]} | {d['korrespondent']} | {d['dokumenttyp']} | {', '.join(d['tags'])} | {d['speicherpfad']} {d['datum'] or ''}\n")
