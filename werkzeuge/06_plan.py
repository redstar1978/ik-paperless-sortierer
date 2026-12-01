"""Schritt 6: Führt die Ergebnisse zusammen und baut den Umsetzungsplan (arbeit/plan.json).
- Sind sich die beiden Modelle aus config.json bei den wichtigen Feldern einig -> übernehmen.
- Sonst muss der Schiedsrichter ran: Liste landet in arbeit/strittig.json -> 05_sortieren.py SCHIEDSRICHTER --nur-strittig
Aufruf: python3 06_plan.py        (erst wenn 0 strittig übrig sind, wird plan.json geschrieben)"""
import collections, datetime, json, os, re, sys
from gemeinsam import CFG, laden, speichern, pfad
from klassifizierer import TAX, GEMEINSAM, normalisiere, steuern_aktiv

docs = {d["id"]: d for d in laden("docs.json")}


def lade(modell):
    f = pfad(f"sortiert-{modell.replace('/', '_')}.jsonl"); r = {}
    if os.path.exists(f):
        for l in open(f, encoding="utf-8"):
            x = json.loads(l)
            if "fehler" not in x["e"]:
                r[x["id"]] = normalisiere(x["e"])
    return r


A, B, S = lade(CFG["modelle"][0]), lade(CFG["modelle"][1]), lade(CFG["schiedsrichter"])
WICHTIG = ["korrespondent", "dokumenttyp", "personen", "versicherungsart", "steuerjahr", "gewerbe_art"]
gleich = lambda a, b: all((sorted(a[k]) == sorted(b[k])) if isinstance(a[k], list) else str(a[k]).lower() == str(b[k]).lower() for k in WICHTIG)
final, strittig, quelle = {}, [], collections.Counter()
for i in docs:
    if i in S: final[i] = S[i]; quelle["schiedsrichter"] += 1
    elif i in A and i in B and gleich(A[i], B[i]):
        e = dict(A[i]); e["themen"] = list(dict.fromkeys(A[i]["themen"] + B[i]["themen"]))[:3]; final[i] = e; quelle["einig"] += 1
    else: strittig.append(i)
speichern("strittig.json", strittig)
print("Quelle:", dict(quelle), "| strittig:", len(strittig))
if strittig:
    sys.exit(f"-> zuerst: python3 05_sortieren.py {CFG['schiedsrichter']} --nur-strittig")

heute = datetime.date.today()


def plausibles_datum(alt, neu, text):
    try: d = datetime.date.fromisoformat(neu)
    except Exception: return None
    if not (1990 <= d.year <= heute.year + 1): return None
    try: a = datetime.date.fromisoformat(str(alt)[:10])
    except Exception: a = None
    if a == d: return None
    if a is None or not (1990 <= a.year <= heute.year + 1): return neu
    formen = [d.strftime("%d.%m.%Y"), d.strftime("%d.%m.%y"), d.isoformat(), f"{d.day}.{d.month}.{d.year}"]
    return neu if any(f in (text or "") for f in formen) else None


SP = TAX.get("speicherpfade", {}); G = TAX.get("gewerbe", {})
ALT = TAX.get("alte_pfade_uebernehmen", {})       # z.B. {"Mein Gewerbe-Ordner": {"gewerbe": true, "gewerbe_art": "Ausgabe"}}
marker = TAX.get("steuern", {}).get("marker", "tag:steuern")
ki_tag = CFG.get("ki_tag", "ai-processed")


def speicherpfad(e):
    for regel in SP.get("reihenfolge", []):
        if regel == "gewerbe" and e.get("gewerbe") and e.get("gewerbe_art"): return G["pfade"][e["gewerbe_art"]]
        if regel == "steuern" and e.get("steuerrelevant") and SP.get("steuern"): return SP["steuern"].format(jahr=e["steuerjahr"])
        if regel == "versicherung" and e.get("versicherungsart") and SP.get("versicherung"): return SP["versicherung"].format(art=e["versicherungsart"])
        if regel == "privat" and SP.get("privat"):
            p = [x for x in e["personen"] if x != GEMEINSAM]
            return SP["privat"].format(person=p[0] if len(p) == 1 else GEMEINSAM)
    return None


dok, benutzt = [], collections.Counter()
for i, e in final.items():
    d = docs[i]
    if d["alt_pfad"] in ALT: e.update(ALT[d["alt_pfad"]])           # Handsortierung des Nutzers hat Vorrang
    elif e["gewerbe"] and G.get("seit") and str(e.get("datum") or d["created"])[:7] < G["seit"]:
        e["gewerbe"], e["gewerbe_art"] = False, ""
    m = re.search(re.escape(marker) + r"\s?(\d{4})", d["content"] or "", re.I) if steuern_aktiv() else None
    if m: e["steuerrelevant"], e["steuerjahr"] = True, int(m.group(1))
    e = normalisiere(e)
    if e["gewerbe"]: e["steuerrelevant"], e["steuerjahr"] = False, 0
    elif G.get("thema") in e["themen"]: e["themen"].remove(G["thema"])
    if e["steuerrelevant"] and not (1990 <= e["steuerjahr"] <= heute.year + 1): e["steuerrelevant"], e["steuerjahr"] = False, 0
    if len(e["personen"]) > 1 and GEMEINSAM in e["personen"]: e["personen"].remove(GEMEINSAM)
    sp = speicherpfad(e); benutzt[sp] += 1
    dok.append({"id": i, "titel": (e["titel"] or d["title"]).strip(), "datum": plausibles_datum(d["created"], e.get("datum"), d["content"]),
                "korrespondent": e["korrespondent"].strip(), "dokumenttyp": e["dokumenttyp"],
                "tags": e["personen"] + e["themen"] + ([ki_tag] if ki_tag else []), "speicherpfad": sp, "steuerjahr": e["steuerjahr"] or None})

FP = ["#1f6fd1", "#d6336c", "#2f9e44", "#f08c00", "#7048e8", "#0c8599", "#e8590c", "#5c940d"]
FT = ["#495057", "#0b7285", "#5f3dc4", "#c92a2a", "#2b8a3e", "#e67700", "#1864ab", "#a61e4d", "#087f5b", "#862e9c", "#d9480f", "#364fc7", "#5c940d", "#c2255c", "#0c8599", "#e8590c", "#343a40"]
tags = [{"name": n, "farbe": FP[k % len(FP)], "eltern": "Person"} for k, n in enumerate(TAX["personen"])]
tags += [{"name": n, "farbe": FT[k % len(FT)], "eltern": "Thema"} for k, n in enumerate(TAX["themen"])]
V = SP.get("dateiname", "{{ correspondent }} - {{ title }}")
pfade = []
if G.get("aktiv"):
    pfade += [{"name": n, "pfad": f"Gewerbe/{art}/{{{{ created_year }}}}/" + V} for art, n in G["pfade"].items()]
if steuern_aktiv() and SP.get("steuern"):
    jahre = sorted({e["steuerjahr"] for e in dok if e["steuerjahr"]} | {heute.year - 1, heute.year})
    pfade += [{"name": SP["steuern"].format(jahr=j), "pfad": SP.get("steuern_vorlage", "Steuern/{jahr}/{{{{ correspondent }}}} - {{{{ title }}}}").format(jahr=j)} for j in jahre]
if SP.get("versicherung"):
    pfade += [{"name": SP["versicherung"].format(art=v), "pfad": f"Versicherung/{v}/{{{{ correspondent }}}}/{{{{ created_year }}}} - {{{{ title }}}}"} for v in TAX.get("versicherungsarten", {})]
if SP.get("privat"):
    pfade += [{"name": SP["privat"].format(person=p), "pfad": f"Privat/{p}/{{{{ created_year }}}}/" + V} for p in TAX["personen"]]
plan = {"tag_eltern": [{"name": "Person", "farbe": "#868e96"}, {"name": "Thema", "farbe": "#868e96"}], "tags": tags,
        "tags_behalten": CFG["tags_behalten"], "dokumenttypen": list(TAX["dokumenttypen"]), "speicherpfade": pfade,
        "alte_tags_loeschen": TAX.get("alte_tags_loeschen", True), "dokumente": sorted(dok, key=lambda x: x["id"])}
speichern("plan.json", plan)
print(f"plan.json: {len(dok)} Dokumente, {len({d['korrespondent'] for d in dok})} Korrespondenten, {sum(1 for d in dok if d['datum'])} Daten korrigiert")
for k, v in sorted(benutzt.items(), key=lambda kv: str(kv[0])): print(f"  {v:5d} {k}")
print(collections.Counter(t for d in dok for t in d["tags"]).most_common())
print(collections.Counter(d["dokumenttyp"] for d in dok).most_common())
