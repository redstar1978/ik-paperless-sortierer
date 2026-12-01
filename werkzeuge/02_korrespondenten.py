"""Schritt 2: Lässt ein starkes Modell die Korrespondenten zu kanonischen Namen zusammenführen.
Aufruf: python3 02_korrespondenten.py [modell]   (Standard: Schiedsrichter-Modell aus config.json)
Ergebnis: arbeit/korr-mapping.json  ->  bitte mit dem Nutzer durchsehen!"""
import collections, json, sys
from gemeinsam import CFG, laden, speichern
from klassifizierer import TAX
from orlib import chat

modell = sys.argv[1] if len(sys.argv) > 1 else CFG["schiedsrichter"]
d = laden("ist-stand.json")
cnt = collections.Counter(x["correspondent"] for x in d["docs"])
rows = sorted(((cnt.get(int(k), 0), v["name"]) for k, v in d["meta"]["correspondents"].items()), reverse=True)
liste = "\n".join(f"{n}\t{name}" for n, name in rows)
h = TAX.get("haushalt", {})
personen = "; ".join(f"{k}: {v}" for k, v in TAX["personen"].items())
prompt = f"""Du räumst die Korrespondenten (Absender) eines privaten Paperless-ngx-Archivs auf: {h.get('name', '')}. {h.get('beschreibung', '')}
Personen im Haushalt: {personen}
Unten steht die Liste "Anzahl Dokumente <TAB> Name". Ordne JEDEN Namen einem kanonischen Namen zu.
Regeln:
- Gleiche Organisation = ein kanonischer Name (Schreibvarianten, Rechtsformen, OCR-Fehler, Abteilungen, E-Mail-Adressen zusammenführen).
- Kanonischer Name: kurz, gut erkennbar, ohne Rechtsform (GmbH, AG, KG). Behörden mit Ort behalten (Finanzamt A ≠ Finanzamt B).
- Unterschiedliche Firmen NICHT zusammenführen. E-Mail-Adressen/Domains -> Organisationsname.
- Haushaltsmitglieder einheitlich mit Vor- und Nachname, auch Geburtsnamen/Abkürzungen zusammenführen.
- Unbrauchbare Namen (Wortfetzen, "Unbekannt", OCR-Müll, Dokumentbezeichnungen ohne erkennbaren Absender) -> "".
{chr(10).join('- ' + r for r in TAX.get('korrespondent_zusammenfuehren', []))}
Liste:
{liste}"""
schema = {"type": "object", "properties": {"zuordnung": {"type": "array", "items": {"type": "object", "properties": {"alt": {"type": "string"}, "neu": {"type": "string"}}, "required": ["alt", "neu"], "additionalProperties": False}}}, "required": ["zuordnung"], "additionalProperties": False}
txt, u = chat(modell, [{"role": "user", "content": prompt}], schema, max_tokens=64000, timeout=1200)
m = {x["alt"]: x["neu"].strip() for x in json.loads(txt)["zuordnung"]}
for _, name in rows:
    m.setdefault(name, name)          # vergessene Namen bleiben wie sie sind
speichern("korr-mapping.json", m)
speichern("kosten-absender.json", {"modell": modell, "usage": u})
g = collections.defaultdict(list)
for a, n in m.items(): g[n].append(a)
print(f"{len(rows)} Namen -> {len(set(m.values()) - {''})} kanonische, {len(g[''])} unbrauchbar. Kosten ${u.get('cost', 0):.2f}")
for n, al in sorted(g.items(), key=lambda x: -len(x[1]))[:40]:
    print(f"{len(al):3d} {n!r:40s} <- {al[:6]}")
