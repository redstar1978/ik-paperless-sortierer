#!/usr/bin/env python3
"""Demo-Modus: startet die Weboberfläche mit ERFUNDENEN Daten (Familie Muster) – ohne Paperless und ohne KI-Schlüssel.
Damit wurden die Screenshots im README erstellt.   Aufruf: python3 demo/demo.py  ->  http://localhost:3999 (demo/demo)"""
import datetime, json, os, random, sys, tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
SORT = os.path.join(HIER, "..", "sortierer")
tmp = tempfile.mkdtemp(prefix="ik-demo-")
cfg = {"paperless_url": "http://paperless.demo:8000", "paperless_link_lokal": "http://paperless.demo:8000", "paperless_link_online": "", "sortierer_online": "", "link_modus": "auto", "paperless_token": "demo",
       "openrouter_key": "demo", "modelle": ["anthropic/claude-haiku-5.5", "openai/gpt-6-luna"], "schiedsrichter": "anthropic/claude-sonnet-5.5",
       "such_modell": "anthropic/claude-haiku-5.5", "intervall": 60, "ki_tag": "ai-processed", "tags_behalten": ["ai-processed"],
       "pausiert": False, "web_port": int(os.environ.get("DEMO_PORT", 3999)), "web_benutzer": "demo", "web_passwort": "demo"}
json.dump(cfg, open(os.path.join(tmp, "config.json"), "w"))
os.environ.update(SORTIERER_CONFIG=os.path.join(tmp, "config.json"), SORTIERER_DB=os.path.join(tmp, "demo.db"),
                  SORTIERER_TAXONOMIE=os.path.join(SORT, "taxonomie.example.json"))
sys.path.insert(0, SORT)
import sortierer as S  # noqa: E402
sys.modules["sortierer"] = S
TAX = S.K.TAX
rnd = random.Random(42)

ABSENDER = {  # alles frei erfunden
    "Beispiel Maschinenbau": ("Lohn- / Gehaltsabrechnung", ["Arbeit & Gehalt"], "Max", "Entgeltabrechnung {m}"),
    "Stadtverwaltung Musterstadt": ("Lohn- / Gehaltsabrechnung", ["Arbeit & Gehalt"], "Erika", "Gehaltsmitteilung {m}"),
    "Stadtwerke Musterstadt": ("Rechnung", ["Energie & Nebenkosten"], "Familie", "Stromabrechnung {m}"),
    "NetzTel": ("Rechnung", ["Internet & Telefon"], "Familie", "Internet-Rechnung {m}"),
    "Musterbank": ("Kontoauszug", ["Bank & Finanzen"], "Max", "Kontoauszug {m}"),
    "Online-Kaufhaus": ("Rechnung", ["Einkauf & Garantie"], "Erika", "Bestellung Küchenmaschine"),
    "Paketdienst Schnell": ("Lieferschein / Versand", ["Gewerbe"], "Max", "Versandetikett Holzspielzeug"),
    "Holzhandel Eiche": ("Rechnung", ["Gewerbe"], "Max", "Rechnung Buchenholz Leisten"),
    "Max Muster": ("Rechnung", ["Gewerbe"], "Max", "Rechnung Holzeisenbahn an Kunde"),
    "Finanzamt Musterstadt": ("Bescheid", ["Steuern"], "Familie", "Einkommensteuerbescheid {j}"),
    "Krankenkasse Nord": ("Bescheinigung / Nachweis", ["Gesundheit"], "Erika", "Mitgliedsbescheinigung {j}"),
    "Dr. med. Sommer": ("Arztbrief / Befund", ["Gesundheit"], "Tim", "Befund Kinderarzt U9"),
    "Kita Sonnenschein": ("Rechnung", ["Schule & Kita", "Steuern"], "Lena", "Kita-Beitrag {m}"),
    "Grundschule am Park": ("Schreiben / Information", ["Schule & Kita"], "Tim", "Elternbrief Klassenfahrt"),
    "Hansa Kfz-Versicherung": ("Rechnung", ["Versicherung", "Auto & Mobilität"], "Max", "Kfz-Versicherung Beitragsrechnung {j}"),
    "Nordlicht Versicherung": ("Versicherungsschein", ["Versicherung"], "Familie", "Hausrat Versicherungsschein {j}"),
    "Elektro Becker": ("Rechnung", ["Haus & Bau", "Steuern"], "Familie", "Rechnung Wallbox-Installation"),
    "Autohaus Weber": ("Rechnung", ["Auto & Mobilität"], "Erika", "Inspektion und Reifenwechsel"),
    "Rentenkasse Nord": ("Bescheinigung / Nachweis", ["Rente & Vorsorge"], "Max", "Renteninformation {j}"),
    "Campingpark Seeblick": ("Bestellung / Auftragsbestätigung", ["Freizeit & Urlaub"], "Familie", "Buchungsbestätigung Sommerurlaub {j}"),
    "Streamio": ("Rechnung", ["Abos & Digitales"], "Max", "Abo-Rechnung {m}"),
    "Inkasso Beispiel": ("Mahnung / Inkasso", ["Recht & Forderungen"], "Max", "Zahlungserinnerung Az. 0815"),
}
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
ALTE_TAGS = ["Rechnung", "Info", "Email", "Posteingang", "wichtig", "Zahlung", "Kunde", "Lastschrift", "Kundennummer", "Beleg"]


def pfad_fuer(typ, themen, person, absender, jahr):
    if "Gewerbe" in themen:
        return {"Max Muster": "Gewerbe Einnahme"}.get(absender, "Gewerbe Ausgabe"), 0
    if "Steuern" in themen or typ == "Bescheid" and absender.startswith("Finanzamt"):
        return f"Steuern {jahr}", jahr
    if "Versicherung" in themen:
        return "Versicherung: " + ("Kfz" if "Kfz" in absender else "Hausrat"), 0
    return f"Privat: {person}", 0


heute = datetime.date.today()
ERST = heute - datetime.timedelta(days=155)
eintraege, nr = [], 1000
kliste = []
for i in range(1480):
    a = rnd.choices(list(ABSENDER), weights=[14, 12, 8, 7, 6, 9, 4, 3, 4, 2, 2, 2, 2, 2, 3, 1, 1, 2, 1, 1, 3, 2])[0]
    typ, themen, person, titel = ABSENDER[a]
    d = heute - datetime.timedelta(days=rnd.randint(40, 2900))
    neu = i >= 1300
    if neu:
        d = heute - datetime.timedelta(days=rnd.randint(0, 150))
    nr += 1
    t = titel.format(m=f"{MONATE[d.month - 1]} {d.year}", j=d.year - (1 if "Steuer" in titel else 0))
    sp, sj = pfad_fuer(typ, themen, person, a, d.year - 1 if typ == "Bescheid" else d.year)
    ges = {"korrespondent": a, "dokumenttyp": typ, "tags": sorted([person] + themen), "speicherpfad": sp, "titel": t, "datum": d.isoformat()}
    vor = {"titel": f"scan_{d:%Y%m%d}_{nr}.pdf" if rnd.random() < .4 else t.split()[0], "korrespondent": a + rnd.choice([" GmbH", " AG", "", " Kundenservice"]),
           "datum": d.isoformat(), "dokumenttyp": rnd.choice(["Info", "Rechnung", "Dokument", "Schreiben", typ]),
           "tags": rnd.sample(ALTE_TAGS, 3), "speicherpfad": None}
    zeit = (datetime.datetime.combine(d, datetime.time(rnd.randint(7, 21), rnd.randint(0, 59))) if neu else
            datetime.datetime.combine(ERST, datetime.time(18, 0)))
    quelle = "erstsortierung" if not neu else ("schiedsrichter" if rnd.random() < .12 else "einig")
    kosten = rnd.uniform(.0006, .0012) if quelle != "schiedsrichter" else rnd.uniform(.006, .011)
    zs = zeit.isoformat(timespec="seconds")
    if quelle == "erstsortierung":
        kliste += [(zs, "anthropic/claude-haiku-5.5", "Erstsortierung", nr, 4200, 160, rnd.uniform(.0005, .0009)),
                   (zs, "openai/gpt-6-luna", "Erstsortierung", nr, 4200, 150, rnd.uniform(.0002, .0005))]
        if rnd.random() < .25: kliste.append((zs, "anthropic/claude-sonnet-5.5", "Erstsortierung", nr, 4200, 170, rnd.uniform(.006, .011)))
    else:
        kliste += [(zs, "anthropic/claude-haiku-5.5", "Sortierung", nr, 900, 160, rnd.uniform(.0004, .0008)),
                   (zs, "openai/gpt-6-luna", "Sortierung", nr, 4100, 150, rnd.uniform(.0002, .0004))]
        if quelle == "schiedsrichter": kliste.append((zs, "anthropic/claude-sonnet-5.5", "Schiedsrichter", nr, 4300, 180, rnd.uniform(.006, .011)))
    eintraege.append((nr, zeit.isoformat(timespec="seconds"), quelle, json.dumps({"steuerjahr": sj, "gewerbe": "Gewerbe" in themen, "gewerbe_art": ("Einnahme" if a == "Max Muster" else "Ausgabe") if "Gewerbe" in themen else ""}),
                      json.dumps(ges, ensure_ascii=False), kosten, json.dumps(vor, ensure_ascii=False)))
S.DB.executemany("insert or replace into entscheidung values(?,?,?,?,?,?,?)", eintraege)
for i in range(70):   # Fragen an die KI-Suche
    t = datetime.datetime.combine(heute - datetime.timedelta(days=rnd.randint(0, 150)), datetime.time(rnd.randint(8, 22), rnd.randint(0, 59)))
    kliste.append((t.isoformat(timespec="seconds"), "anthropic/claude-haiku-5.5", "KI-Suche", None, 6000, 300, rnd.uniform(.002, .009)))
kliste += [((ERST - datetime.timedelta(hours=3)).isoformat() + "T15:00:00", "anthropic/claude-sonnet-5.5", "Absender-Abgleich", None, 9000, 30000, .31)]
kliste += [(ERST.isoformat() + "T14:00:00", m, "Modelltest", 0, 4000, 150, k) for m, k in [("anthropic/claude-sonnet-5.5", .9), ("anthropic/claude-haiku-5.5", .07), ("openai/gpt-6-luna", .02), ("google/gemini-3.1-flash-lite", .09)]]
S.DB.executemany("insert into kosten values(?,?,?,?,?,?,?)", kliste)
stand = sum(k[-1] for k in kliste if k[0][:10] < (heute - datetime.timedelta(days=150)).isoformat())
for tag in range(150, -1, -1):   # Kontostand: eigene Kosten + etwas Paperless-Chat
    d = heute - datetime.timedelta(days=tag)
    eigene = sum(k[-1] for k in kliste if k[0][:10] == d.isoformat())
    stand += eigene + (rnd.uniform(.001, .02) if rnd.random() < .4 else 0)
    S.DB.execute("insert or replace into konto values(?,?,?,?)", (d.isoformat() + "T23:30:00+00:00", stand, 0, 18.40))
for did, feld, ki, nutzer, k in [(2391, "dokumenttyp", "Schreiben / Information", "Bescheid", "Finanzamt Musterstadt"),
                                 (2388, "tags", ["Familie", "Freizeit & Urlaub"], ["Lena", "Freizeit & Urlaub"], "Campingpark Seeblick"),
                                 (2370, "speicherpfad", "Privat: Max", "Gewerbe Ausgabe", "Holzhandel Eiche")]:
    S.DB.execute("insert or replace into korrektur values(?,?,?,?,?,?)", (did, feld, json.dumps(ki, ensure_ascii=False), json.dumps(nutzer, ensure_ascii=False), k,
                                                                         (datetime.datetime.now() - datetime.timedelta(days=2)).isoformat()))
S.DB.execute("insert or replace into status values('letzte_id', ?)", (str(nr),)); S.DB.commit()

# Paperless-Stammdaten simulieren
pfade = sorted({json.loads(e[4])["speicherpfad"] for e in eintraege})
STAMM = {"tags": list(TAX["personen"]) + list(TAX["themen"]) + ["ai-processed"], "document_types": list(TAX["dokumenttypen"]),
         "correspondents": list(ABSENDER), "storage_paths": pfade, "custom_fields": ["Steuerjahr"]}


def fake_api(p, methode="GET", daten=None):
    ep = p.split("?")[0].strip("/").split("/")[-1] if "documents" not in p else "documents"
    if ep in STAMM:
        return {"count": len(STAMM[ep]), "next": None, "results": [{"id": i + 1, "name": n, "document_count": 5} for i, n in enumerate(STAMM[ep])]}
    return {"count": 0, "next": None, "results": []}


S.api = fake_api
S.LETZTER_LAUF["zeit"] = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
import web  # noqa: E402

DEMO_ANTWORT = {"antwort": "Ich habe **zwei Lohnsteuerbescheinigungen für 2025** gefunden:\n\n"
                           "Erikas Bescheinigung von der Stadtverwaltung Musterstadt [#2402] liegt im Speicherpfad „Steuern 2025“. "
                           "Zusätzlich gibt es die Bescheinigung über das Elterngeld [#2398], die du für die Erklärung ebenfalls brauchst.",
                "dokumente": [{"id": 2402, "titel": "Lohnsteuerbescheinigung 2025", "datum": "28.01.2026", "absender": "Stadtverwaltung Musterstadt"},
                              {"id": 2398, "titel": "Bescheinigung Elterngeld 2025", "datum": "02.02.2026", "absender": "Elterngeldstelle Musterkreis"}]}
web.ki_suche = lambda verlauf: DEMO_ANTWORT
_get = web.H.do_GET


def do_get(self):
    if self.path.startswith("/vorschau/"):  # erfundene Vorschaubilder
        n = int(self.path.rsplit("/", 1)[-1]) % 7
        zeilen = "".join(f'<rect x="22" y="{70 + k * 16}" width="{150 - (k * 37 + n * 13) % 70}" height="6" rx="3" fill="#C9D1D9"/>' for k in range(9))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 260"><rect width="200" height="260" fill="#fff"/>'
               f'<rect x="22" y="24" width="70" height="14" rx="3" fill="#0E5E63"/><rect x="130" y="24" width="48" height="8" rx="3" fill="#E6E9EC"/>{zeilen}'
               f'<rect x="22" y="230" width="60" height="8" rx="3" fill="#F05A1A"/></svg>')
        return self.senden(svg.encode(), "image/svg+xml")
    return _get(self)


web.H.do_GET = do_get
print(f"Demo läuft auf http://localhost:{cfg['web_port']}  (Benutzer demo / Passwort demo)")
web.starte()
