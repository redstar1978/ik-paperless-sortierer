"""Schritt 10: Überträgt die Erstsortierung in die Statistik des Dienstes (sortierer/sortierer.db),
damit die Weboberfläche von Anfang an zeigt, was passiert ist. Setzt außerdem die letzte Dokument-ID,
damit der Dienst nur NEUE Dokumente sortiert."""
import datetime, json, os, sqlite3
from gemeinsam import CFG, SORTIERER, api, laden, pfad

plan = laden("plan.json"); docs = {d["id"]: d for d in laden("docs.json")}
kosten = {}
for f in os.listdir(pfad("")):
    if f.startswith("sortiert-"):
        for l in open(pfad(f), encoding="utf-8"):
            x = json.loads(l); kosten[x["id"]] = kosten.get(x["id"], 0) + (x.get("cost") or 0)
db = sqlite3.connect(os.environ.get("SORTIERER_DB", os.path.join(SORTIERER, "sortierer.db")))
db.executescript("""create table if not exists status(k text primary key, v text);
create table if not exists entscheidung(id integer primary key, zeit text, modell text, ergebnis text, gesetzt text, kosten real default 0, vorher text);
create table if not exists korrektur(id integer, feld text, ki text, nutzer text, korrespondent text, zeit text, primary key(id, feld));
create table if not exists fehler(zeit text, id integer, meldung text);""")
jetzt = datetime.datetime.now().isoformat(timespec="seconds"); ki_tag = CFG.get("ki_tag", "ai-processed")
for d in plan["dokumente"]:
    o = docs[d["id"]]
    ges = {"korrespondent": d["korrespondent"], "dokumenttyp": d["dokumenttyp"], "tags": sorted(t for t in d["tags"] if t != ki_tag),
           "speicherpfad": d["speicherpfad"], "titel": d["titel"], "datum": d["datum"] or str(o["created"])[:10]}
    vor = {"titel": o["title"], "korrespondent": o["alt_korr_roh"], "datum": str(o["created"])[:10], "dokumenttyp": o["alt_typ"],
           "tags": o["alt_tags"], "speicherpfad": o["alt_pfad"]}
    db.execute("insert or replace into entscheidung values(?,?,?,?,?,?,?)", (d["id"], jetzt, "erstsortierung",
               json.dumps({"steuerjahr": d["steuerjahr"] or 0}, ensure_ascii=False), json.dumps(ges, ensure_ascii=False), kosten.get(d["id"], 0),
               json.dumps(vor, ensure_ascii=False)))
letzte = api("documents/?ordering=-id&page_size=1&fields=id")["results"][0]["id"]
db.execute("insert or replace into status values('letzte_id', ?)", (str(letzte),)); db.commit()
print(f"{len(plan['dokumente'])} Einträge übernommen, letzte Dokument-ID {letzte}, Kosten gesamt ${sum(kosten.values()):.2f}")
