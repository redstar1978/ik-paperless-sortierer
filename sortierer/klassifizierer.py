"""Kern des IK Sortierers: baut Prompt + JSON-Schema aus der Taxonomie und fragt OpenRouter.

Alles Haushalts-spezifische (Personen, Themen, Regeln, Gewerbe ...) steht in taxonomie.json,
die beim Einrichten per Interview erstellt wird (siehe CLAUDE.md).
"""
import json, re, os
from orlib import chat

HIER = os.path.dirname(os.path.abspath(__file__))
TAX_DATEI = os.environ.get("SORTIERER_TAXONOMIE", os.path.join(HIER, "taxonomie.json"))
TAX = json.load(open(TAX_DATEI, encoding="utf-8"))

GEMEINSAM = TAX.get("haushalt", {}).get("gemeinsam", "Familie")


def gewerbe_aktiv():
    return bool(TAX.get("gewerbe", {}).get("aktiv"))


def steuern_aktiv():
    return bool(TAX.get("steuern", {}).get("aktiv", True))


def schema():
    return {
        "type": "object",
        "properties": {
            "titel": {"type": "string"},
            "datum": {"type": "string", "description": "JJJJ-MM-TT"},
            "korrespondent": {"type": "string"},
            "dokumenttyp": {"type": "string", "enum": list(TAX["dokumenttypen"])},
            "themen": {"type": "array", "items": {"type": "string", "enum": list(TAX["themen"])}},
            "personen": {"type": "array", "items": {"type": "string", "enum": list(TAX["personen"])}},
            "versicherungsart": {"type": "string", "enum": [""] + list(TAX.get("versicherungsarten", {}))},
            "steuerrelevant": {"type": "boolean"},
            "steuerjahr": {"type": "integer"},
            "gewerbe": {"type": "boolean"},
            "gewerbe_art": {"type": "string", "enum": [""] + list(TAX.get("gewerbe", {}).get("arten", {}))},
        },
        "required": ["titel", "datum", "korrespondent", "dokumenttyp", "themen", "personen",
                     "versicherungsart", "steuerrelevant", "steuerjahr", "gewerbe", "gewerbe_art"],
        "additionalProperties": False,
    }


def _liste(d):
    return "\n".join(f"- {k}: {v}" for k, v in d.items())


def system_prompt(korrespondenten, lernregeln=""):
    h = TAX.get("haushalt", {})
    teile = [f"Du sortierst Dokumente im privaten Paperless-ngx-Archiv von: {h.get('name', 'einem Privathaushalt')}. {h.get('beschreibung', '')}".strip()]
    teile.append(f"PERSONEN (wen betrifft das Dokument? mehrere möglich):\n{_liste(TAX['personen'])}\nRegeln: {TAX.get('personen_regeln', '')}")
    teile.append(f"DOKUMENTTYP (genau einer):\n{_liste(TAX['dokumenttypen'])}\n{TAX.get('dokumenttyp_regeln', '')}".strip())
    teile.append(f"THEMEN (1 bis 3, das wichtigste zuerst; meist reichen 1-2):\n{_liste(TAX['themen'])}\n{TAX.get('themen_regeln', '')}".strip())
    if TAX.get("versicherungsarten"):
        teile.append("VERSICHERUNGSART (nur wenn das Dokument zu einem privaten Versicherungsvertrag gehört, sonst \"\"; "
                     f"gesetzliche Kranken-/Rentenversicherung zählen NICHT):\n{_liste(TAX['versicherungsarten'])}")
    else:
        teile.append('VERSICHERUNGSART: wird nicht genutzt, immer "".')
    if steuern_aktiv():
        teile.append(f"STEUERN: {TAX['steuern'].get('regeln', '')}\nsteuerjahr = 0 wenn nicht steuerrelevant."
                     + (" Gewerbe-Dokumente (gewerbe=true) immer steuerrelevant=false (sie werden separat abgelegt)." if gewerbe_aktiv() else ""))
    else:
        teile.append("STEUERN: wird nicht genutzt, steuerrelevant=false, steuerjahr=0.")
    if gewerbe_aktiv():
        g = TAX["gewerbe"]
        teile.append(f"GEWERBE: gewerbe=true nur, wenn das Dokument zu diesem Gewerbe gehört: {g.get('beschreibung', '')}\n"
                     f"Arten:\n{_liste(g.get('arten', {}))}\nPrivate Käufe sind KEIN Gewerbe. gewerbe_art=\"\" wenn gewerbe=false.")
    else:
        teile.append('GEWERBE: wird nicht genutzt, gewerbe=false, gewerbe_art="".')
    teile.append("KORRESPONDENT: der eigentliche Absender (Firma/Behörde/Person). Verwende EXAKT einen Namen aus der Liste, wenn er passt "
                 "(auch bei abweichender Schreibweise im Dokument). Nur wenn wirklich keiner passt: kurzen neuen Namen ohne Rechtsform. "
                 f"{TAX.get('korrespondent_regeln', '')}\nBekannte Korrespondenten:\n" + "\n".join(korrespondenten))
    teile.append(f"TITEL: {TAX.get('titel_regeln', 'kurzer, aussagekräftiger Titel (Absender + Inhalt + ggf. Nummer/Monat), Monat/Jahr bei wiederkehrenden Dokumenten.')}\n"
                 "DATUM: wichtigstes Dokumentdatum (Ausstellungsdatum) als JJJJ-MM-TT.")
    if TAX.get("zusatzregeln"):
        teile.append("WEITERE WÜNSCHE DES NUTZERS:\n" + "\n".join(f"- {r}" for r in TAX["zusatzregeln"]))
    if lernregeln:
        teile.append(lernregeln)
    teile.append("Antworte ausschließlich mit dem JSON-Objekt.")
    return "\n\n".join(teile)


def user_prompt(doc, beispiele=None, max_zeichen=7000):
    text = (doc.get("content") or "").strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) > max_zeichen:
        text = text[: max_zeichen - 1200] + "\n[...]\n" + text[-1000:]
    teile = []
    if beispiele:
        teile.append("So wurden ähnliche Dokumente (gleicher Absender) bereits korrekt sortiert:\n" +
                     "\n".join(json.dumps(b, ensure_ascii=False) for b in beispiele))
    teile.append(f"Dateiname: {doc.get('original_file_name', '')}\nBisheriger Titel: {doc.get('title', '')}\n"
                 f"Bisheriger Absender-Hinweis: {doc.get('alt_korrespondent') or '-'}\nErfassungsdatum: {str(doc.get('created', ''))[:10]}\n\n"
                 f"DOKUMENTTEXT:\n{text}")
    return "\n\n".join(teile)


def klassifiziere(modell, doc, korrespondenten, beispiele=None, lernregeln=""):
    sp = system_prompt(korrespondenten, lernregeln)
    if modell.startswith("anthropic/"):  # Prompt-Caching: die lange Systemanweisung wird nur einmal voll berechnet
        sp = [{"type": "text", "text": sp, "cache_control": {"type": "ephemeral"}}]
    msgs = [{"role": "system", "content": sp}, {"role": "user", "content": user_prompt(doc, beispiele)}]
    txt, usage = chat(modell, msgs, schema(), max_tokens=1500, timeout=180)
    txt = (txt or "").strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```\w*\n|\n```$", "", txt)
    return normalisiere(json.loads(txt)), usage


def normalisiere(e):
    e["themen"] = [t for t in dict.fromkeys(e.get("themen", [])) if t in TAX["themen"]][:3]
    e["personen"] = [p for p in dict.fromkeys(e.get("personen", [])) if p in TAX["personen"]]
    if not e["personen"]:
        e["personen"] = [GEMEINSAM] if GEMEINSAM in TAX["personen"] else list(TAX["personen"])[:1]
    vt = TAX.get("versicherung_thema")
    if e.get("versicherungsart") and vt and vt not in e["themen"]:
        e["themen"] = (e["themen"] + [vt])[:3]
    gt = TAX.get("gewerbe", {}).get("thema")
    if e.get("gewerbe") and gt and gt not in e["themen"]:
        e["themen"] = [gt] + e["themen"][:2]
    if not gewerbe_aktiv():
        e["gewerbe"] = False
    if not e.get("gewerbe"):
        e["gewerbe_art"] = ""
    if not steuern_aktiv() or not e.get("steuerrelevant"):
        e["steuerrelevant"], e["steuerjahr"] = False, 0
    return e
