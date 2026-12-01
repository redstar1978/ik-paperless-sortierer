#!/usr/bin/env python3
"""IK Sortierer: sortiert neue Dokumente in Paperless-ngx per OpenRouter-KI in eine feste, selbst definierte Ordnung.

Ablauf je neuem Dokument:
  1. Zwei günstige Modelle klassifizieren unabhängig (z.B. Claude Haiku + GPT Luna).
  2. Sind sie sich bei den wichtigen Feldern uneinig -> starkes Modell (z.B. Claude Sonnet) entscheidet.
  3. Ergebnis wird per API gesetzt (Titel, Datum, Korrespondent, Typ, Tags, Speicherpfad, Steuerjahr).
Lernen:
  - Beispiele: bereits sortierte Dokumente desselben Absenders werden als Vorlage mitgeschickt
    (enthält automatisch alle Korrekturen, die im Paperless von Hand gemacht wurden).
  - Korrekturen: stündlich wird verglichen, was die KI gesetzt hat und was heute im Paperless steht.
    Abweichungen werden gespeichert und als "Lernregeln" in jeden Prompt aufgenommen.
"""
import json, os, re, sqlite3, sys, time, logging, datetime, threading, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
CFG_DATEI = os.environ.get("SORTIERER_CONFIG", os.path.join(HIER, "config.json"))
CFG = json.load(open(CFG_DATEI, encoding="utf-8"))
KI_TAG = CFG.get("ki_tag", "ai-processed")
LOCK = threading.RLock()
LETZTER_LAUF = {"zeit": None, "fehler": None}
os.environ["OPENROUTER_KEY"] = CFG["openrouter_key"]
import klassifizierer as K  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("sortierer")
DB = sqlite3.connect(os.environ.get("SORTIERER_DB", os.path.join(HIER, "sortierer.db")), check_same_thread=False)
DB.executescript("""
create table if not exists status(k text primary key, v text);
create table if not exists entscheidung(id integer primary key, zeit text, modell text, ergebnis text, gesetzt text, kosten real default 0, vorher text);
create table if not exists fehler(zeit text, id integer, meldung text);
create table if not exists korrektur(id integer, feld text, ki text, nutzer text, korrespondent text, zeit text, primary key(id, feld));
create table if not exists kosten(zeit text, modell text, zweck text, dok_id integer, tokens_ein integer, tokens_aus integer, kosten real);
create index if not exists kosten_zeit on kosten(zeit);
create table if not exists konto(zeit text primary key, nutzung real, nutzung_tag real, guthaben real);
""")
ELTERN_TAGS = {"Person", "Thema"}   # Paperless hängt Eltern-Tags automatisch an – sind keine Korrektur des Nutzers


def kosten_buchen(modell, zweck, usage, dok_id=None, zeit=None):
    """Bucht die Kosten eines KI-Aufrufs in die Kostenstatistik."""
    usage = usage or {}
    with LOCK:
        DB.execute("insert into kosten values(?,?,?,?,?,?,?)", (zeit or datetime.datetime.now().isoformat(timespec="seconds"), modell, zweck, dok_id,
                   usage.get("prompt_tokens") or 0, usage.get("completion_tokens") or 0, usage.get("cost") or 0))
        DB.commit()


def konto_merken():
    """Merkt sich den Verbrauch des OpenRouter-Schlüssels (für Kosten, die nicht über den Sortierer laufen, z.B. Paperless-Chat)."""
    basis = CFG.get("ki_endpunkt", "https://openrouter.ai/api/v1").rstrip("/")
    if "openrouter.ai" not in basis:
        return
    def hole(p):
        r = urllib.request.Request(basis + p, headers={"Authorization": "Bearer " + CFG["openrouter_key"]})
        return json.load(urllib.request.urlopen(r, timeout=30))["data"]
    try:
        k = hole("/key")
        try:
            c = hole("/credits"); guthaben = c["total_credits"] - c["total_usage"]
        except Exception:
            guthaben = None
        with LOCK:
            DB.execute("insert or replace into konto values(?,?,?,?)", (datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                       k.get("usage"), k.get("usage_daily"), guthaben))
            DB.commit()
    except Exception as e:
        log.warning("Kontostand nicht abrufbar: %s", e)

# ---------------------------------------------------------------- Paperless-API
def api(pfad, methode="GET", daten=None):
    url = pfad if pfad.startswith("http") else CFG["paperless_url"].rstrip("/") + "/api/" + pfad.lstrip("/")
    body = json.dumps(daten).encode() if daten is not None else None
    req = urllib.request.Request(url, data=body, method=methode, headers={
        "Authorization": "Token " + CFG["paperless_token"], "Accept": "application/json; version=9",
        "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        t = r.read()
        return json.loads(t) if t else None


def alle(ep):
    out, url = [], ep + ("&" if "?" in ep else "?") + "page_size=250"
    while url:
        d = api(url); out += d["results"]; url = d["next"]
    return out


class Stammdaten:
    """Aktuelle Tags/Typen/Korrespondenten/Pfade aus Paperless (alle 10 min neu)."""
    def __init__(self): self.zeit = 0

    def laden(self, zwingend=False):
        if not zwingend and time.time() - self.zeit < 600:
            return
        self.tags = {t["name"]: t for t in alle("tags/")}
        self.typen = {t["name"]: t for t in alle("document_types/")}
        self.korr = {t["name"]: t for t in alle("correspondents/")}
        self.pfade = {t["name"]: t for t in alle("storage_paths/")}
        self.felder = {t["name"]: t for t in alle("custom_fields/")}
        self.tag_name = {t["id"]: n for n, t in self.tags.items()}
        self.typ_name = {t["id"]: n for n, t in self.typen.items()}
        self.korr_name = {t["id"]: n for n, t in self.korr.items()}
        self.pfad_name = {t["id"]: n for n, t in self.pfade.items()}
        # Taxonomie dynamisch: Kinder von "Thema" und "Person" (so kann man in Paperless neue anlegen)
        def kinder(eltern):
            p = self.tags.get(eltern)
            return [n for n, t in self.tags.items() if p and t.get("parent") == p["id"]]
        for n in kinder("Thema"):
            K.TAX["themen"].setdefault(n, n)
        for n in kinder("Person"):
            K.TAX["personen"].setdefault(n, n)
        for n in self.typen:
            K.TAX["dokumenttypen"].setdefault(n, n)
        self.zeit = time.time()


S = Stammdaten()

# ---------------------------------------------------------------- Lernen
def lernregeln():
    rows = DB.execute("select feld, ki, nutzer, korrespondent from korrektur order by zeit desc limit 40").fetchall()
    if not rows:
        return ""
    z = ["\nKORREKTUREN DES NUTZERS (unbedingt beachten, gelten für ähnliche Dokumente):"]
    for feld, ki, nutzer, korr in rows:
        z.append(f"- Absender {korr or '?'}: {feld} war \"{ki}\", richtig ist \"{nutzer}\"")
    return "\n".join(z)


def beispiele(doc):
    """Bis zu 5 bereits sortierte Dokumente der im Text erkannten Absender."""
    text = ((doc.get("content") or "")[:6000] + " " + (doc.get("original_file_name") or "")).lower()
    treffer = []
    for name, k in S.korr.items():
        if len(name) >= 4 and k.get("document_count", 0) > 0 and re.search(r"\b" + re.escape(name.lower()) + r"\b", text):
            treffer.append(k)
    treffer.sort(key=lambda k: -len(k["name"]))
    out = []
    for k in treffer[:2]:
        for d in api(f"documents/?correspondent__id={k['id']}&ordering=-added&page_size=4&fields=id,title,document_type,tags,storage_path")["results"]:
            if d["id"] == doc["id"]:
                continue
            out.append({"absender": k["name"], "titel": d["title"], "typ": S.typ_name.get(d["document_type"]),
                        "tags": [S.tag_name.get(t) for t in d["tags"] if S.tag_name.get(t) not in ELTERN_TAGS], "speicherpfad": S.pfad_name.get(d["storage_path"])})
    return out[:5]

# ---------------------------------------------------------------- Entscheidung
WICHTIG = ["korrespondent", "dokumenttyp", "personen", "versicherungsart", "steuerjahr", "gewerbe_art"]


def entscheide(doc):
    korr = sorted(S.korr)
    bsp, regeln = beispiele(doc), lernregeln()
    with ThreadPoolExecutor(2) as ex:
        fut = [(m, ex.submit(K.klassifiziere, m, doc, korr, bsp, regeln)) for m in CFG["modelle"]]
        erg, kosten = [], 0.0
        for m, f in fut:
            try:
                e_, u_ = f.result(); erg.append(e_); kosten += u_.get("cost") or 0
                kosten_buchen(m, "Sortierung", u_, doc["id"])
            except Exception as e: log.warning("Modell-Fehler: %s", e)
    def gleich(a, b):
        return all((sorted(a[k]) == sorted(b[k])) if isinstance(a[k], list) else (str(a[k]).lower() == str(b[k]).lower()) for k in WICHTIG)
    if len(erg) == 2 and gleich(*erg):
        e = erg[0]; e["themen"] = list(dict.fromkeys(erg[0]["themen"] + erg[1]["themen"]))[:3]; quelle = "einig"
    else:
        try:
            e, u_ = K.klassifiziere(CFG["schiedsrichter"], doc, korr, bsp, regeln); quelle = "schiedsrichter"; kosten += u_.get("cost") or 0
            kosten_buchen(CFG["schiedsrichter"], "Schiedsrichter", u_, doc["id"])
        except Exception as ex:
            if not erg: raise
            log.warning("Schiedsrichter-Fehler %s", ex); e = erg[0]; quelle = "fallback"
    return K.normalisiere(e), quelle, kosten


def speicherpfad(e):
    """Wählt den Speicherpfad nach der Reihenfolge in taxonomie.json -> speicherpfade.reihenfolge."""
    sp = K.TAX.get("speicherpfade", {})
    for regel in sp.get("reihenfolge", ["gewerbe", "steuern", "versicherung", "privat"]):
        if regel == "gewerbe" and e.get("gewerbe") and e.get("gewerbe_art"):
            return K.TAX["gewerbe"].get("pfade", {}).get(e["gewerbe_art"])
        if regel == "steuern" and e.get("steuerrelevant") and e.get("steuerjahr") and sp.get("steuern"):
            return sp["steuern"].format(jahr=e["steuerjahr"])
        if regel == "versicherung" and e.get("versicherungsart") and sp.get("versicherung"):
            return sp["versicherung"].format(art=e["versicherungsart"])
        if regel == "privat" and sp.get("privat"):
            p = [x for x in e["personen"] if x != K.GEMEINSAM]
            return sp["privat"].format(person=p[0] if len(p) == 1 else K.GEMEINSAM)
    return None


def stelle_sicher(art, name, **extra):
    tab = {"tags": S.tags, "document_types": S.typen, "correspondents": S.korr, "storage_paths": S.pfade}[art]
    if name in tab:
        return tab[name]["id"]
    daten = {"name": name, "matching_algorithm": 0, **extra}
    o = api(art + "/", "POST", daten)
    log.info("Neu angelegt (%s): %s", art, name)
    tab[name] = o
    return o["id"]


def plausibles_datum(alt, neu, text):
    try:
        d = datetime.date.fromisoformat(neu)
    except Exception:
        return None
    if not (1990 <= d.year <= datetime.date.today().year + 1):
        return None
    try:
        a = datetime.date.fromisoformat(str(alt)[:10])
    except Exception:
        a = None
    if a and a == d:
        return None
    if a is None or not (1990 <= a.year <= datetime.date.today().year + 1):
        return neu
    formen = [d.strftime("%d.%m.%Y"), d.strftime("%d.%m.%y"), d.isoformat(), f"{d.day}.{d.month}.{d.year}",
              d.strftime("%d/%m/%Y")]
    return neu if any(f in (text or "") for f in formen) else None


def anwenden(doc, e, quelle, kosten=0.0):
    S.laden()
    text = doc.get("content") or ""
    marker = K.TAX.get("steuern", {}).get("marker", "tag:steuern")
    m = re.search(re.escape(marker) + r"\s?(\d{4})", text, re.I) if K.steuern_aktiv() else None
    if m:
        e["steuerrelevant"], e["steuerjahr"] = True, int(m.group(1))
    pfad = speicherpfad(e)
    sp = K.TAX.get("speicherpfade", {})
    if pfad and e.get("steuerjahr") and sp.get("steuern") and pfad == sp["steuern"].format(jahr=e["steuerjahr"]) and pfad not in S.pfade:
        stelle_sicher("storage_paths", pfad, path=sp.get("steuern_vorlage", "Steuern/{jahr}/{{{{ correspondent }}}} - {{{{ title }}}}").format(jahr=e["steuerjahr"]))
    behalten = [t for t in doc["tags"] if S.tag_name.get(t) in CFG["tags_behalten"]]
    tags = [stelle_sicher("tags", n) for n in e["personen"] + e["themen"] + ([KI_TAG] if KI_TAG else [])] + behalten
    patch = {
        "title": e["titel"][:128],
        "correspondent": stelle_sicher("correspondents", e["korrespondent"]) if e["korrespondent"] else None,
        "document_type": stelle_sicher("document_types", e["dokumenttyp"]),
        "tags": sorted(set(tags)),
        "storage_path": S.pfade[pfad]["id"] if pfad in S.pfade else None,
    }
    neu_datum = plausibles_datum(doc.get("created"), e.get("datum"), text)
    if neu_datum:
        patch["created"] = neu_datum
    jf = S.felder.get("Steuerjahr")
    if jf:
        cf = [c for c in doc.get("custom_fields", []) if c["field"] != jf["id"]]
        if e.get("steuerjahr"):
            cf.append({"field": jf["id"], "value": e["steuerjahr"]})
        patch["custom_fields"] = cf
    api(f"documents/{doc['id']}/", "PATCH", patch)
    gesetzt = {"korrespondent": e["korrespondent"], "dokumenttyp": e["dokumenttyp"], "tags": sorted(e["personen"] + e["themen"]),
               "speicherpfad": pfad, "titel": patch["title"]}
    vorher = {"titel": doc.get("title"), "korrespondent": doc.get("alt_korrespondent"), "datum": str(doc.get("created"))[:10],
              "dokumenttyp": S.typ_name.get(doc.get("document_type")), "tags": [S.tag_name.get(t) for t in doc.get("tags", [])],
              "speicherpfad": S.pfad_name.get(doc.get("storage_path"))}
    gesetzt["datum"] = patch.get("created") or vorher["datum"]
    with LOCK:
        DB.execute("insert or replace into entscheidung values(?,?,?,?,?,?,?)",
                   (doc["id"], datetime.datetime.now().isoformat(timespec="seconds"), quelle, json.dumps(e, ensure_ascii=False),
                    json.dumps(gesetzt, ensure_ascii=False), kosten, json.dumps(vorher, ensure_ascii=False)))
        DB.commit()
    log.info("#%s sortiert (%s): %s | %s | %s | %s", doc["id"], quelle, patch["title"], e["korrespondent"], e["dokumenttyp"], pfad)


def verarbeite(doc_id):
    S.laden()
    doc = api(f"documents/{doc_id}/")
    doc["alt_korrespondent"] = S.korr_name.get(doc.get("correspondent"))
    e, quelle, kosten = entscheide(doc)
    anwenden(doc, e, quelle, kosten)

# ---------------------------------------------------------------- Korrekturen einsammeln
def korrekturen_sammeln():
    """Vergleicht die KI-Entscheidungen der letzten 90 Tage mit dem heutigen Stand in Paperless.
    Holt die Dokumente gebündelt (100 pro Anfrage) und sperrt die Datenbank nur kurz – die Weboberfläche bleibt erreichbar."""
    S.laden(zwingend=True)
    seit = (datetime.datetime.now() - datetime.timedelta(days=90)).isoformat()
    with LOCK:
        eintraege = dict(DB.execute("select id, gesetzt from entscheidung where zeit > ?", (seit,)).fetchall())
    ids = sorted(eintraege)
    jetzt_alle = {}
    for i in range(0, len(ids), 100):
        teil = ",".join(map(str, ids[i:i + 100]))
        try:
            for d in api(f"documents/?id__in={teil}&page_size=100&fields=id,correspondent,document_type,tags,storage_path")["results"]:
                jetzt_alle[d["id"]] = d
        except Exception as e:
            log.warning("Korrekturen: Abruf fehlgeschlagen: %s", e)
    ignorieren = set(CFG["tags_behalten"]) | ELTERN_TAGS
    neu = []
    for did, gesetzt in eintraege.items():
        d = jetzt_alle.get(did)
        if not d:
            continue
        g = json.loads(gesetzt)
        jetzt = {"korrespondent": S.korr_name.get(d["correspondent"]), "dokumenttyp": S.typ_name.get(d["document_type"]),
                 "speicherpfad": S.pfad_name.get(d["storage_path"]),
                 "tags": sorted(n for n in (S.tag_name.get(t) for t in d["tags"]) if n and n not in ignorieren)}
        for feld in ["korrespondent", "dokumenttyp", "speicherpfad", "tags"]:
            a, b = g.get(feld), jetzt[feld]
            if feld == "tags":
                a = sorted(x for x in (a or []) if x not in ignorieren)
            elif (str(a or "").strip().lower() == str(b or "").strip().lower()):
                continue
            if a == b:
                continue
            neu.append((did, feld, json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False), jetzt["korrespondent"]))
    with LOCK:
        for did, feld, a, b, korr in neu:
            if DB.execute("select 1 from korrektur where id=? and feld=? and nutzer=?", (did, feld, b)).fetchone():
                continue
            DB.execute("insert or replace into korrektur values(?,?,?,?,?,?)", (did, feld, a, b, korr, datetime.datetime.now().isoformat()))
            log.info("Korrektur gelernt #%s %s: %s -> %s", did, feld, a, b)
        DB.commit()


# ---------------------------------------------------------------- Hauptschleife
def status(k, v=None):
    with LOCK:
        return _status(k, v)


def _status(k, v=None):
    if v is None:
        r = DB.execute("select v from status where k=?", (k,)).fetchone(); return r[0] if r else None
    DB.execute("insert or replace into status values(?,?)", (k, str(v))); DB.commit()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "einmal":
        for i in sys.argv[2:]:
            verarbeite(int(i))
        return
    if len(sys.argv) > 1 and sys.argv[1] == "lernen":
        korrekturen_sammeln(); return
    letzte = int(status("letzte_id") or 0)
    if not letzte:
        letzte = api("documents/?ordering=-id&page_size=1&fields=id")["results"][0]["id"]
        status("letzte_id", letzte)
    log.info("Sortierer gestartet, letzte bekannte Dokument-ID %s", letzte)
    sys.modules['sortierer'] = sys.modules[__name__]
    import web
    threading.Thread(target=web.starte, daemon=True).start()
    naechstes_lernen = time.time() + 300
    naechstes_konto = 0
    while True:
        if time.time() > naechstes_konto:
            threading.Thread(target=konto_merken, daemon=True).start(); naechstes_konto = time.time() + 3600
        try:
            LETZTER_LAUF["zeit"] = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
            if CFG.get("pausiert"):
                time.sleep(CFG.get("intervall", 60)); continue
            letzte = int(status("letzte_id") or letzte)
            neu = sorted((d for d in api("documents/?ordering=-id&page_size=50&fields=id")["results"] if d["id"] > letzte), key=lambda d: d["id"])
            for d in neu:
                try:
                    verarbeite(d["id"])
                except Exception as e:
                    log.error("Fehler bei #%s: %s", d["id"], e)
                    with LOCK:
                        DB.execute("insert into fehler values(?,?,?)", (datetime.datetime.now().isoformat(timespec="seconds"), d["id"], str(e)[:500])); DB.commit()
                letzte = max(letzte, d["id"]); status("letzte_id", letzte)
            if time.time() > naechstes_lernen:
                naechstes_lernen = time.time() + 3600
                threading.Thread(target=korrekturen_sammeln, daemon=True).start()
        except Exception as e:
            log.error("Schleifenfehler: %s", e)
        time.sleep(CFG.get("intervall", 60))


if __name__ == "__main__":
    main()
