"""Weboberfläche des IK Sortierers (Port 3000). Gestaltung: „Software von Ingo Köttker“."""
import json, html, base64, datetime, collections, threading, urllib.parse, urllib.request, os, re, ipaddress
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import sortierer as S_  # noqa
from sortierer import CFG, CFG_DATEI, DB, LOCK, K, LETZTER_LAUF, HIER

E = html.escape
STATIC = os.path.join(HIER, "static")
LOGO = open(os.path.join(STATIC, "sortierer-logo.svg")).read()
PLAKETTE = open(os.path.join(STATIC, "ik-plakette.svg")).read()

CSS = """
/* VOICE  Werkzeug, ruhig und präzise – IK-Hausstil
   IDEA   eine Registratur: Speicherpfade als Ordnerrücken im Regal, Dokumente als Karteikarten
   PICTURE das Aktenregal auf der Übersicht, Ordnerbreite = Anzahl Dokumente
   COLOUR Papier #FAFAF7, Tinte #111A24, Petrol #0E5E63 führt, Signal #F05A1A markiert
   TYPE   Archivo (schmal, fett) für Titel + IBM Plex Sans, Plex Mono für Zahlen
   LAYOUT dunkles Kopfband, darunter Kennzahlenzeile und das Regal über volle Breite; Telefon: alles untereinander */
@font-face{font-family:Archivo;src:url(/static/archivo-wdth.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-display:swap}
@font-face{font-family:"Plex Sans";src:url(/static/plex-sans-400.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Plex Sans";src:url(/static/plex-sans-500.woff2) format("woff2");font-weight:500;font-display:swap}
@font-face{font-family:"Plex Sans";src:url(/static/plex-sans-600.woff2) format("woff2");font-weight:600;font-display:swap}
@font-face{font-family:"Plex Mono";src:url(/static/plex-mono-400.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Plex Mono";src:url(/static/plex-mono-500.woff2) format("woff2");font-weight:500;font-display:swap}
:root{color-scheme:light dark;--bg:light-dark(#FAFAF7,#0D141C);--fl:light-dark(#F3F5F6,#16202B);--karte:light-dark(#FFFFFF,#16202B);--ink:light-dark(#111A24,#ECEFF2);--grau:light-dark(#56616D,#9AA6B2);--linie:light-dark(#CBD2D8,#2A3644);--petrol:light-dark(#0E5E63,#3FA7AD);--petrol-hell:light-dark(#DCEBEC,#163A3D);--signal:#F05A1A;--nacht:#111A24;--papier:#FAFAF7}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.55 "Plex Sans",system-ui,sans-serif;overflow-x:clip;min-height:100vh;display:flex;flex-direction:column}
a{color:var(--petrol)}
.kopf{background:var(--nacht);color:var(--papier);padding:0 max(5vw,16px)}
.kopf-in{max-width:1240px;margin:0 auto;display:flex;align-items:center;gap:28px;min-height:64px;flex-wrap:wrap}
.marke{display:flex;align-items:center;gap:11px;color:var(--papier);text-decoration:none}
.marke svg{width:34px;height:34px;flex:none}
.marke b{font:700 19px/1 Archivo,sans-serif;font-stretch:88%;letter-spacing:-.01em}
.marke small{display:block;font-size:12px;color:#9AA6B2;margin-top:3px}
nav{display:flex;gap:4px;flex-wrap:wrap;flex:1}
nav a{color:#C9D1D9;text-decoration:none;padding:8px 12px;border-radius:7px;font-weight:500;font-size:15px}
nav a:hover{background:#1E2A37;color:#fff}
nav a.an{background:var(--papier);color:var(--nacht)}
nav a.such{border:1px solid #3A4757}
@media(max-width:700px){.kopf-in{gap:10px;padding:10px 0}nav{order:3;flex:1 1 100%;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}nav a{white-space:nowrap;padding:7px 10px;flex:none}.zustand{margin-left:auto}.zahlen{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.zahlen div{border-right:0;margin-right:0;padding-right:10px;border-bottom:1px solid var(--linie)}.boden{height:200px}}
.zustand{font-size:13px;color:#9AA6B2;white-space:nowrap}
.zustand i{display:inline-block;width:8px;height:8px;border-radius:50%;background:#3FBF7F;margin-right:6px}
.zustand i.pause{background:var(--signal)}
main{flex:1;width:100%;max-width:1240px;margin:0 auto;padding:32px max(5vw,16px) 48px}
h1{font:750 clamp(30px,4.4vw,46px)/1.05 Archivo,sans-serif;font-stretch:85%;letter-spacing:-.02em;margin:0 0 6px}
h2{font:700 22px/1.2 Archivo,sans-serif;font-stretch:90%;margin:40px 0 14px}
.unter{color:var(--grau);margin:0 0 26px;max-width:70ch}
.zahlen{display:grid;grid-template-columns:repeat(auto-fit,minmax(10.5em,1fr));gap:0;border-top:2px solid var(--ink);border-bottom:1px solid var(--linie)}
.zahlen div{padding:16px 18px 16px 0;border-right:1px solid var(--linie);margin-right:18px}
.zahlen div:last-child{border-right:0}
.zahlen b{display:block;font:500 clamp(26px,3vw,34px)/1.1 "Plex Mono",monospace;letter-spacing:-.02em;white-space:nowrap}
.zahlen span{display:block;font-weight:500;margin-top:4px}
.zahlen small{display:block;color:var(--grau);font-size:13px;margin-top:2px}
.regal{margin-top:30px;background:var(--fl);border:1px solid var(--linie);border-radius:12px;padding:22px 22px 0}
.regal-kopf{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:16px}
.regal-kopf h2{margin:0}
.legende{display:flex;gap:16px;flex-wrap:wrap;font-size:14px;color:var(--grau)}
.legende i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.boden{display:flex;align-items:flex-end;gap:2px;height:230px;border-bottom:10px solid var(--ink);overflow-x:auto;padding-bottom:0}
.ordner{flex:var(--g) 1 0;min-width:20px;overflow:hidden;height:var(--h);border-radius:4px 4px 0 0;position:relative;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:space-between;padding:10px 0 12px;text-decoration:none;transition:transform .15s}
.ordner:hover{transform:translateY(-6px)}
.ordner em{writing-mode:vertical-rl;transform:rotate(180deg);font:600 13px/1 "Plex Sans",sans-serif;font-style:normal;white-space:nowrap;overflow:hidden;max-height:calc(var(--h) - 60px)}
.ordner u{text-decoration:none;font:500 11px/1 "Plex Mono",monospace;background:rgba(255,255,255,.92);color:#111A24;padding:2px 2px;border-radius:3px;max-width:100%}
.ordner::after{content:"";width:14px;height:14px;border-radius:50%;background:rgba(0,0,0,.28);position:absolute;bottom:38px}
.regal-fuss{display:flex;justify-content:space-between;font-size:13px;color:var(--grau);padding:10px 0 14px}
.zwei{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}
@media(max-width:820px){.zwei{grid-template-columns:minmax(0,1fr)}}
.reihe{display:grid;grid-template-columns:minmax(8em,13em) minmax(0,1fr) auto;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--linie);font-size:15px}
.reihe span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.reihe i{display:block;height:10px;border-radius:2px;background:var(--petrol)}
.reihe b{font:500 14px "Plex Mono",monospace;text-align:right;min-width:3.5em}
.tage{display:grid;grid-template-columns:repeat(30,minmax(0,1fr));gap:3px;align-items:end;height:130px;border-bottom:1px solid var(--ink)}
.tage div{background:var(--petrol);border-radius:2px 2px 0 0;min-height:2px}
.tage div.heute{background:var(--signal)}
.achse{display:flex;justify-content:space-between;font-size:13px;color:var(--grau);margin-top:6px}
.tafel{overflow-x:auto;border:1px solid var(--linie);border-radius:10px;background:var(--karte)}
table{width:100%;border-collapse:collapse;font-size:14.5px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--linie);vertical-align:top}
th{font-weight:600;color:var(--grau);background:var(--fl);font-size:13.5px;white-space:nowrap}
tr:last-child td{border-bottom:0}
.nr{font:500 14px "Plex Mono",monospace;white-space:nowrap}
.alt{display:block;color:var(--grau);text-decoration:line-through;font-size:13px;margin-top:2px}
.chip{display:inline-block;padding:1px 9px;border-radius:20px;background:var(--petrol-hell);color:var(--ink);margin:2px 3px 2px 0;font-size:13px;white-space:nowrap}
.chip.p{background:var(--nacht);color:var(--papier)}
.q-einig{color:#2F9E66;font-weight:600}.q-schied{color:var(--signal);font-weight:600}.q-erst{color:var(--grau)}
.klein{font-size:13px;color:var(--grau)}
.filter{display:flex;gap:10px;margin-bottom:16px;flex-wrap:wrap}
input,select,textarea{font:16px "Plex Sans",sans-serif;padding:10px 12px;border:1px solid var(--linie);border-radius:8px;background:var(--karte);color:var(--ink)}
input:focus,select:focus,textarea:focus{outline:2px solid var(--petrol);outline-offset:1px}
.knopf,button{font:600 15px "Plex Sans",sans-serif;padding:10px 18px;border:0;border-radius:8px;background:var(--nacht);color:var(--papier);cursor:pointer;min-height:44px}
:root .knopf:hover,button:hover{background:var(--petrol);color:#fff}
button.leise{background:transparent;color:var(--grau);border:1px solid var(--linie);min-height:34px;padding:5px 12px;font-size:13px}
.hinweis{border-left:3px solid var(--signal);padding:12px 16px;background:var(--fl);margin:0 0 20px;border-radius:0 8px 8px 0}
.feld{display:grid;grid-template-columns:minmax(0,15em) minmax(0,1fr);gap:16px;align-items:center;padding:14px 0;border-bottom:1px solid var(--linie)}
.feld label b{display:block}.feld label small{color:var(--grau);font-size:13px}
@media(max-width:640px){.feld{grid-template-columns:minmax(0,1fr)}.reihe{grid-template-columns:minmax(0,1fr) 5em auto}}
.prio{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px;margin:8px 0 6px}
.prio div{padding:14px;color:#fff;border-radius:6px;font-weight:600}
.prio small{display:block;font-weight:400;opacity:.85;font-size:13px}
@media(max-width:700px){.prio{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.lexikon{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}
@media(max-width:820px){.lexikon{grid-template-columns:minmax(0,1fr)}}
dl{margin:0}dt{font-weight:600;margin-top:10px}dd{margin:2px 0 0;color:var(--grau);font-size:14px}
/* KI-Suche */
.dialog{display:grid;grid-template-rows:minmax(0,1fr) auto;height:calc(100vh - 230px);min-height:460px;border:1px solid var(--linie);border-radius:14px;background:var(--karte);overflow:hidden}
.verlauf{overflow-y:auto;padding:22px}
.msg{max-width:780px;margin:0 0 18px}
.msg.du{margin-left:auto;background:var(--nacht);color:var(--papier);padding:11px 16px;border-radius:14px 14px 4px 14px;width:fit-content;max-width:min(640px,85%)}
.msg.ki{line-height:1.6}
.msg.ki p{margin:0 0 8px}
.msg.ki a.ref{font:500 13px "Plex Mono",monospace;background:var(--petrol-hell);padding:1px 6px;border-radius:4px;text-decoration:none;color:var(--ink)}
.karten{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;margin-top:12px}
.karteikarte{display:block;text-decoration:none;color:var(--ink);border:1px solid var(--linie);border-radius:8px;overflow:hidden;background:var(--bg);transition:transform .15s,border-color .15s}
.karteikarte:hover{transform:translateY(-3px);border-color:var(--petrol)}
.karteikarte img{display:block;width:100%;height:150px;object-fit:cover;object-position:top;background:var(--fl);border-bottom:1px solid var(--linie)}
.karteikarte div{padding:8px 10px;font-size:13px;line-height:1.35}
.karteikarte b{display:block;font-weight:600;font-size:13.5px;margin-bottom:3px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.eingabe{display:flex;gap:10px;padding:14px;border-top:1px solid var(--linie);background:var(--fl)}
.eingabe textarea{flex:1;resize:none;height:50px}
.vorschlaege{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.vorschlaege button{background:var(--karte);color:var(--ink);border:1px solid var(--linie);font-weight:500;font-size:14px;min-height:38px}
.vorschlaege button:hover{border-color:var(--petrol);background:var(--karte);color:var(--petrol)}
.denkt{color:var(--grau);font-size:14px}
.denkt i{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--signal);margin-right:4px;animation:p 1s infinite alternate}
@keyframes p{to{opacity:.2}}
@media(max-width:700px){.zahlen div{border-right:0!important}}
@media(prefers-reduced-motion:reduce){.denkt i,.ordner,.karteikarte{animation:none;transition:none}}
footer{border-top:1px solid var(--linie);padding:16px max(5vw,16px)}
.fuss-in{max-width:1240px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--grau)}
.fuss-in a.ik{color:var(--ink);line-height:0;display:inline-block;opacity:.85}
.fuss-in a.ik:hover{opacity:1}
"""

FARBE = {"Gewerbe": "#F05A1A", "Steuern": "#B8431A", "Versicherung": "#111A24", "Privat": "#0E5E63"}
HAUSHALT = K.TAX.get("haushalt", {}).get("name", "Mein Haushalt")


def _praefix(muster, platz):
    return (muster or "").split("{" + platz + "}")[0]


def pfad_gruppe(pfad):
    """Ordnet einen Speicherpfad-Namen einer der vier Farbgruppen zu (und liefert den Kurznamen)."""
    sp = K.TAX.get("speicherpfade", {})
    pfad = pfad or ""
    if pfad in K.TAX.get("gewerbe", {}).get("pfade", {}).values():
        return "Gewerbe", pfad.replace("Gewerbe ", "")
    for g, muster, platz in [("Steuern", sp.get("steuern"), "jahr"), ("Versicherung", sp.get("versicherung"), "art"), ("Privat", sp.get("privat"), "person")]:
        p = _praefix(muster, platz)
        if muster and p and pfad.startswith(p):
            return g, (pfad if g == "Steuern" else pfad[len(p):])
    return "Privat", pfad


def q(sql, *a):
    with LOCK:
        return DB.execute(sql, a).fetchall()


def seite(titel, aktiv, inhalt, skript=""):
    nav = "".join(f'<a href="{u}" class="{"an " if u == aktiv else ""}{"such" if u == "/suche" else ""}">{n}</a>' for u, n in
                  [("/", "Übersicht"), ("/suche", "KI-Suche"), ("/verlauf", "Verlauf"), ("/kosten", "Kosten"), ("/lernen", "Gelernt"), ("/ordnung", "Ordnung"), ("/einstellungen", "Einstellungen")])
    zust = '<i class="pause"></i>pausiert' if CFG.get("pausiert") else '<i></i>aktiv'
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(titel)} · IK Sortierer</title><link rel="icon" href="/static/sortierer-logo.svg"><style>{CSS}</style></head><body>
<header class="kopf"><div class="kopf-in"><a class="marke" href="/">{LOGO}<span><b>IK Sortierer</b><small>KI-Ablage für Paperless</small></span></a>
<nav>{nav}</nav><span class="zustand">{zust} · geprüft {E(LETZTER_LAUF['zeit'] or '–')}</span></div></header>
<main>{inhalt}</main>
<footer><div class="fuss-in"><span>{E(HAUSHALT)} · Paperless unter <a href="{E(plink())}" target="_blank">{E(plink().split('//')[-1])}</a></span>
<a class="ik" href="https://www.xn--kttker-wxa.de" target="_blank" rel="noopener" title="Software von Ingo Köttker" aria-label="Software von Ingo Köttker">{PLAKETTE}</a></div></footer>
{skript}</body></html>"""


# ---------------------------------------------------------------- Verknüpfungen lokal / online
ANFRAGE = threading.local()  # Host, über den die aktuelle Anfrage kam (je Thread)
LINK_MODI = {"auto": "Automatisch erkennen", "lokal": "Immer die lokale Adresse", "online": "Immer die Online-Adresse"}


def hostname(adresse):
    """Rechnername aus einer Adresse oder einem Host-Kopf, kleingeschrieben und in Punycode (müller.de → xn--mller-kva.de)."""
    a = (adresse or "").strip()
    if not a: return ""
    h = urllib.parse.urlsplit(a if "//" in a else "//" + a).hostname or ""
    try:
        return h.encode("idna").decode().lower()
    except Exception:
        return h.lower()


def ist_privat(h):
    """True für Adressen im Heimnetz: private IPs, localhost und Namen ohne Punkt oder mit .local/.lan/.fritz.box …"""
    if not h: return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return "." not in h or h.endswith((".local", ".lan", ".home", ".home.arpa", ".internal", ".intranet", ".fritz.box", ".localdomain"))


def aufruf_host():
    return getattr(ANFRAGE, "host", "")


def ist_online():
    """Wurde die Oberfläche über das Internet aufgerufen? Dann sollen die Paperless-Verknüpfungen auch online zeigen."""
    modus = CFG.get("link_modus", "auto")
    if modus in ("lokal", "online"): return modus == "online"
    h = aufruf_host()
    eigen = hostname(CFG.get("sortierer_online", ""))
    return bool(h) and ((eigen and h == eigen) or not ist_privat(h))


def link_lokal():
    return (CFG.get("paperless_link_lokal") or CFG.get("paperless_link") or CFG["paperless_url"]).rstrip("/")


def plink():
    online = (CFG.get("paperless_link_online") or "").rstrip("/")
    return online if online and ist_online() else link_lokal()


def dok_link(i):
    return f'<a class="nr" href="{E(plink())}/documents/{i}/details" target="_blank">#{i}</a>'


def reihen(z, n=12, farbe=None):
    if not z: return '<p class="klein">Noch keine Daten.</p>'
    m = max(z.values())
    return "".join(f'<div class="reihe"><span title="{E(str(k))}">{E(str(k))}</span><i style="width:{max(1.5, 100 * v / m):.1f}%{";background:" + farbe if farbe else ""}"></i><b>{v}</b></div>'
                   for k, v in z.most_common(n))


def gruppe(pfad):
    return pfad_gruppe(pfad)[0]


def regal(pfade):
    if not pfade: return ""
    reihenfolge = sorted(((k, v) for k, v in pfade.items() if k), key=lambda kv: (list(FARBE).index(gruppe(kv[0])), kv[0]))
    gesamt = sum(pfade.values()); m = max(pfade.values())
    ordner = []
    for name, n in reihenfolge:
        g = gruppe(name)
        breite = max(30, min(150, 26 + 124 * (n / m) ** 0.5))
        hoehe = 150 + (n / m) ** 0.35 * 75
        kurz = pfad_gruppe(name)[1]
        sid = S_.S.pfade.get(name, {}).get("id") if hasattr(S_.S, "pfade") else None
        href = f'{plink()}/documents?storage_path__id__in={sid}' if sid else "#"
        ordner.append(f'<a class="ordner" href="{E(href)}" target="_blank" title="{E(name)}: {n} Dokumente" style="--h:{hoehe:.0f}px;--g:{breite / 10:.2f};background:{FARBE[g]}"><em>{E(kurz)}</em><u>{n}</u></a>')
    leg = "".join(f'<span><i style="background:{c}"></i>{g}</span>' for g, c in FARBE.items())
    return f"""<section class="regal"><div class="regal-kopf"><h2>Das Aktenregal</h2><div class="legende">{leg}</div></div>
<div class="boden">{''.join(ordner)}</div><div class="regal-fuss"><span>Jeder Ordner ist ein Speicherpfad, die Breite zeigt die Menge. Klick öffnet ihn in Paperless.</span><span>{gesamt} Dokumente</span></div></section>"""


def uebersicht():
    S_.S.laden()
    rows = q("select id, zeit, modell, gesetzt, kosten from entscheidung")
    heute = datetime.date.today().isoformat()
    neu = [r for r in rows if r[2] != "erstsortierung"]
    kosten = sum(r[4] or 0 for r in rows)
    monat = sum(r[4] or 0 for r in rows if r[1][:7] == heute[:7])
    quellen = collections.Counter(r[2] for r in neu)
    g = [json.loads(r[3]) for r in rows]
    typen = collections.Counter(x.get("dokumenttyp") for x in g)
    pfade = collections.Counter(x.get("speicherpfad") for x in g)
    personen = collections.Counter(t for x in g for t in x.get("tags", []) if t in K.TAX["personen"])
    themen = collections.Counter(t for x in g for t in x.get("tags", []) if t in K.TAX["themen"])
    korr = collections.Counter(x.get("korrespondent") for x in g if x.get("korrespondent"))
    tage = collections.Counter(r[1][:10] for r in neu)
    t30 = [(datetime.date.today() - datetime.timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    mx = max([tage[t] for t in t30] + [1])
    tagb = "".join(f'<div class="{"heute" if t == heute else ""}" title="{t[8:10]}.{t[5:7]}.: {tage[t]}" style="height:{max(1.5, 100 * tage[t] / mx):.0f}%"></div>' for t in t30)
    n_korr = q("select count(*) from korrektur")[0][0]
    einig, schied = quellen.get("einig", 0), quellen.get("schiedsrichter", 0)
    zahlen = [
        (f"{len(rows):,}".replace(",", "."), "Dokumente sortiert", f"{len(rows) - len(neu):,} bei der Erstsortierung".replace(",", ".")),
        (str(len(neu)), "neu automatisch", f"heute {tage[heute]}"),
        (f"{kosten:.2f} $".replace(".", ","), "KI-Kosten gesamt", f"diesen Monat {monat:.2f} $".replace(".", ",")),
        (f"{100 * einig / max(1, einig + schied):.0f} %" if neu else "–", "Modelle einig", f"{schied}× Schiedsrichter"),
        (str(n_korr), "Korrekturen gelernt", "aus deinen Änderungen"),
    ]
    z = "".join(f"<div><b>{a}</b><span>{b}</span><small>{c}</small></div>" for a, b, c in zahlen)
    return seite("Übersicht", "/", f"""
<h1>{f"{len(rows):,}".replace(",", ".")} Dokumente, sauber abgelegt</h1>
<p class="unter">Jedes neue Dokument in Paperless wird von zwei KI-Modellen gelesen und in die feste Ordnung einsortiert. Sind sie sich uneinig, entscheidet ein stärkeres Modell.</p>
<div class="zahlen">{z}</div>
{regal(pfade)}
<div class="zwei"><div><h2>Neue Dokumente, letzte 30 Tage</h2><div class="tage">{tagb}</div><div class="achse"><span>{t30[0][8:10]}.{t30[0][5:7]}.</span><span>heute</span></div></div>
<div><h2>Wen betrifft es?</h2>{reihen(personen, 6, "var(--nacht)")}</div></div>
<div class="zwei"><div><h2>Themen</h2>{reihen(themen, 17)}</div><div><h2>Dokumenttypen</h2>{reihen(typen, 17)}</div></div>
<h2>Häufigste Absender</h2><div class="zwei"><div>{reihen(collections.Counter(dict(korr.most_common(10))), 10)}</div><div>{reihen(collections.Counter(dict(korr.most_common(20)[10:])), 10)}</div></div>""")


def verlauf(params):
    such = params.get("q", [""])[0].strip().lower()
    quelle = params.get("quelle", [""])[0]
    rows = q("select id, zeit, modell, gesetzt, kosten, vorher, ergebnis from entscheidung order by zeit desc, id desc")
    out = []
    for i, zeit, mod, ges, kosten, vorher, erg in rows:
        if quelle and mod != quelle: continue
        g = json.loads(ges); v = json.loads(vorher) if vorher else {}
        if such and such not in json.dumps(g, ensure_ascii=False).lower() and such != str(i): continue
        def feld(f):
            a, b = v.get(f), g.get(f)
            if f == "tags":
                neu = "".join(f'<span class="chip{" p" if t in K.TAX["personen"] else ""}">{E(t)}</span>' for t in (b or []) if t != "ai-processed")
                return neu
            alt = f'<span class="alt">{E(str(a))}</span>' if a and str(a) != str(b) else ""
            return E(str(b or "–")) + alt
        e = json.loads(erg) if erg else {}
        extra = " · ".join(x for x in [f"Steuerjahr {e['steuerjahr']}" if e.get("steuerjahr") else "",
                                        f"Gewerbe {e.get('gewerbe_art') or ''}".strip() if e.get("gewerbe") else ""] if x)
        qk = {"einig": ("q-einig", "einig"), "schiedsrichter": ("q-schied", "Schiedsrichter"), "erstsortierung": ("q-erst", "Erstsortierung")}.get(mod, ("", mod))
        out.append(f"<tr><td>{dok_link(i)}<span class='klein' style='display:block'>{zeit[8:10]}.{zeit[5:7]}. {zeit[11:16]}</span></td><td>{feld('titel')}</td>"
                   f"<td>{feld('korrespondent')}</td><td>{feld('dokumenttyp')}</td><td>{feld('tags')}</td><td>{feld('speicherpfad')}<span class='klein' style='display:block'>{E(extra)}</span></td>"
                   f"<td><span class='{qk[0]}'>{qk[1]}</span><span class='klein' style='display:block'>{(kosten or 0) * 100:.2f} ct</span></td></tr>")
        if len(out) >= 200: break
    fehler = q("select zeit, id, meldung from fehler order by zeit desc limit 15")
    fh = "".join(f"<tr><td class='nr'>{E(z[:16].replace('T', ' '))}</td><td>{dok_link(i)}</td><td>{E(m)}</td></tr>" for z, i, m in fehler)
    opts = "".join(f'<option value="{a}" {"selected" if quelle == a else ""}>{b}</option>' for a, b in
                   [("", "Alle Entscheidungen"), ("einig", "Modelle einig"), ("schiedsrichter", "Schiedsrichter"), ("erstsortierung", "Erstsortierung")])
    return seite("Verlauf", "/verlauf", f"""
<h1>Was der Sortierer getan hat</h1>
<p class="unter">Neuester Eintrag oben. Grau durchgestrichen steht, was vorher eingetragen war. Die Nummer öffnet das Dokument in Paperless.</p>
<form class="filter"><input name="q" value="{E(such)}" placeholder="Titel, Absender, Tag oder Dokument-Nr." style="flex:1;min-width:14em"><select name="quelle">{opts}</select><button>Filtern</button></form>
<div class="tafel"><table><tr><th>Dok.</th><th>Titel</th><th>Absender</th><th>Typ</th><th>Tags</th><th>Speicherpfad</th><th>Entscheidung</th></tr>{''.join(out) or '<tr><td colspan=7>Nichts gefunden.</td></tr>'}</table></div>
<div class="zwei"><div><h2>Dokument neu sortieren</h2><form method="post" action="/neu" class="filter"><input name="id" inputmode="numeric" placeholder="Dokument-Nr." style="width:10em"><button>Neu sortieren</button></form>
<p class="klein">Lässt die KI ein Dokument noch einmal komplett beurteilen und überschreibt Titel, Absender, Typ, Tags und Speicherpfad.</p></div>
<div><h2>Fehler</h2><div class="tafel"><table><tr><th>Zeit</th><th>Dok.</th><th>Meldung</th></tr>{fh or '<tr><td colspan=3>Keine Fehler.</td></tr>'}</table></div></div></div>""")


def lernen():
    rows = q("select id, feld, ki, nutzer, korrespondent, zeit from korrektur order by zeit desc")
    def wert(x):
        try: x = json.loads(x)
        except Exception: pass
        return ", ".join(x) if isinstance(x, list) else str(x)
    t = "".join(f"<tr><td>{dok_link(i)}</td><td class='nr'>{E(z[8:10])}.{E(z[5:7])}.</td><td>{E(k or '–')}</td><td>{E(f)}</td><td><span class='alt' style='margin:0'>{E(wert(a))}</span></td>"
                f"<td><b>{E(wert(b))}</b></td><td><form method='post' action='/vergessen'><input type='hidden' name='id' value='{i}'><input type='hidden' name='feld' value='{E(f)}'><button class='leise'>Vergessen</button></form></td></tr>"
                for i, f, a, b, k, z in rows)
    return seite("Gelernt", "/lernen", f"""
<h1>Was der Sortierer von dir gelernt hat</h1>
<p class="unter">Du korrigierst einfach in Paperless. Der Sortierer merkt sich jede Änderung und richtet sich bei künftigen Dokumenten danach.</p>
<div class="zwei" style="margin-bottom:28px"><div class="hinweis" style="margin:0"><b>Vorlagen vom selben Absender</b><br>Bei jedem neuen Dokument bekommt die KI die letzten bereits sortierten Dokumente desselben Absenders als Muster. Was du dort änderst, wird automatisch übernommen.</div>
<div class="hinweis" style="margin:0"><b>Korrekturen als Regeln</b><br>Stündlich vergleicht der Sortierer seine Entscheidungen mit dem heutigen Stand in Paperless. Jede Abweichung landet hier und geht als Regel in jede KI-Anfrage ein (die letzten 40).</div></div>
<form method="post" action="/sammeln" style="margin-bottom:16px"><button>Korrekturen jetzt einsammeln</button></form>
<div class="tafel"><table><tr><th>Dok.</th><th>Am</th><th>Absender</th><th>Feld</th><th>KI hatte</th><th>Du hast gesetzt</th><th></th></tr>{t or '<tr><td colspan=7>Noch keine Korrekturen. Entweder war bisher alles richtig, oder es ist noch nichts Neues eingegangen.</td></tr>'}</table></div>""")


def ordnung():
    T = K.TAX
    def dl(d): return "<dl>" + "".join(f"<dt>{E(k)}</dt><dd>{E(v) if v != k else ''}</dd>" for k, v in d.items()) + "</dl>"
    prio = "".join(f'<div style="background:{c}">{n}<small>{s}</small></div>' for n, s, c in [
        ("1 · Gewerbe", "Ausgabe, Einnahme, Dokumente", FARBE["Gewerbe"]), ("2 · Steuern JJJJ", "für die Erklärung des Jahres", FARBE["Steuern"]),
        ("3 · Versicherung", "je Versicherungsart", FARBE["Versicherung"]), ("4 · Privat", "je Person, sonst " + K.GEMEINSAM, FARBE["Privat"])]
        if {"Gewerbe": "gewerbe", "Steuern": "steuern", "Versicherung": "versicherung", "Privat": "privat"}[n.split(" · ")[1].split()[0]]
        in K.TAX.get("speicherpfade", {}).get("reihenfolge", []))
    return seite("Ordnung", "/ordnung", f"""
<h1>Die feste Ordnung</h1>
<p class="unter">Nur diese Einträge darf die KI vergeben. Neue Themen oder Personen legst du in Paperless als Tag unter „Thema“ bzw. „Person“ an, der Sortierer übernimmt sie von selbst.</p>
<h2 style="margin-top:0">Welcher Speicherpfad gewinnt?</h2><div class="prio">{prio}</div>
<p class="klein">Steht „{E(T.get('steuern', {}).get('marker', 'tag:steuern'))}2026“ auf einem eingescannten Zettel, gilt das Dokument als steuerrelevant für 2026. Diese Tags bleiben immer erhalten: {E(", ".join(CFG["tags_behalten"]))}.</p>
<div class="lexikon"><div><h2>Personen</h2>{dl(T['personen'])}<h2>Versicherungsarten</h2>{dl(T.get('versicherungsarten', {}))}</div><div><h2>Themen</h2>{dl(T['themen'])}</div></div>
<div class="lexikon"><div><h2>Dokumenttypen</h2>{dl(T['dokumenttypen'])}</div><div><h2>Was ist steuerrelevant?</h2><p>{E(T.get('steuern', {}).get('regeln', 'Steuer-Ablage ist ausgeschaltet.'))}</p></div></div>""")


def einstellungen(meldung=""):
    felder = [("Modell 1", "günstig, sortiert jedes Dokument", "modell1", CFG["modelle"][0]),
              ("Modell 2", "zweite, unabhängige Meinung", "modell2", CFG["modelle"][1]),
              ("Schiedsrichter", "stärkeres Modell, nur bei Uneinigkeit", "schiedsrichter", CFG["schiedsrichter"]),
              ("Modell für die KI-Suche", "beantwortet Fragen im Dialog", "such_modell", CFG.get("such_modell", "anthropic/claude-haiku-5.5")),
              ("Prüfintervall in Sekunden", "wie oft nach neuen Dokumenten gesehen wird", "intervall", CFG.get("intervall", 60)),
              ("Tags, die nie entfernt werden", "kommagetrennt", "tags_behalten", ", ".join(CFG["tags_behalten"]))]
    f = "".join(f'<div class="feld"><label for="{k}"><b>{n}</b><small>{h}</small></label><input id="{k}" name="{k}" value="{E(str(v))}"></div>' for n, h, k, v in felder)
    lf = [("Paperless im Heimnetz", "z.B. http://192.168.178.10:8000 – leer = Verbindungsadresse", "paperless_link_lokal", CFG.get("paperless_link_lokal") or CFG.get("paperless_link", ""), "http://…"),
          ("Paperless online", "z.B. https://paperless.example.de – leer = immer lokal", "paperless_link_online", CFG.get("paperless_link_online", ""), "https://…"),
          ("Diese Oberfläche online", "Adresse, unter der der IK Sortierer aus dem Internet erreichbar ist (hilft bei der Erkennung)", "sortierer_online", CFG.get("sortierer_online", ""), "https://…")]
    link_felder = "".join(f'<div class="feld"><label for="{k}"><b>{n}</b><small>{h}</small></label><input id="{k}" name="{k}" value="{E(str(v))}" placeholder="{ph}" inputmode="url"></div>' for n, h, k, v, ph in lf)
    modus = CFG.get("link_modus", "auto")
    link_felder += ('<div class="feld"><label for="link_modus"><b>Welche Adresse verwenden?</b><small>automatisch: nach der Adresse, über die du diese Seite aufrufst</small></label><select id="link_modus" name="link_modus">'
                    + "".join(f'<option value="{k}"{" selected" if k == modus else ""}>{v}</option>' for k, v in LINK_MODI.items()) + "</select></div>")
    return seite("Einstellungen", "/einstellungen", f"""
<h1>Einstellungen</h1><p class="unter">Änderungen gelten sofort, ein Neustart ist nicht nötig. Modellnamen wie auf openrouter.ai/models.</p>
{f'<div class="hinweis">{E(meldung)}</div>' if meldung else ''}
<form method="post" action="/einstellungen">{f}
<div class="feld"><label for="pausiert"><b>Sortierer pausieren</b><small>neue Dokumente bleiben unsortiert, bis du wieder einschaltest</small></label><input type="checkbox" id="pausiert" name="pausiert" {"checked" if CFG.get("pausiert") else ""} style="width:22px;height:22px"></div>
<h2>Verknüpfungen zu Paperless</h2>
<p class="klein">Klicks auf Dokument-Nummern, Ordner und Suchtreffer öffnen Paperless. Wird diese Oberfläche im Heimnetz aufgerufen,
zeigen sie auf die lokale Adresse, kommt der Aufruf über das Internet, auf die Online-Adresse.</p>
{link_felder}
<p><button>Speichern</button></p></form>
<div class="hinweis">Diese Seite wurde gerade über <b class="nr">{E(aufruf_host() or "unbekannt")}</b> aufgerufen ({"online" if ist_online() else "lokal"}).
Verknüpfungen zeigen deshalb auf <a href="{E(plink())}" target="_blank" class="nr">{E(plink())}</a>.</div>
<h2>Verbindung</h2><div class="feld"><label><b>Paperless</b></label><span class="nr">{E(CFG['paperless_url'])}</span></div>
<div class="feld"><label><b>KI-Anbieter</b></label><span>OpenRouter</span></div>
<div class="feld"><label><b>Zuletzt gesehene Dokument-Nr.</b></label><span class="nr">#{E(str(S_.status('letzte_id')))}</span></div>""")



# ---------------------------------------------------------------- Kostenstatistik
ZWECK = {  # Name: (Farbe, Erklärung, einmalig?)
    "Sortierung": ("#0E5E63", "Zwei günstige Modelle lesen jedes neue Dokument.", False),
    "Schiedsrichter": ("#F05A1A", "Starkes Modell, nur wenn sich die beiden uneinig sind.", False),
    "KI-Suche": ("#5B7083", "Deine Fragen in der KI-Suche dieser Oberfläche.", False),
    "Paperless-Chat & Suchindex": ("#7FB8BC", "Chat und Such-Index in Paperless selbst (aus dem OpenRouter-Konto ermittelt).", False),
    "Erstsortierung": ("#9AA6B2", "Einmaliges Aufräumen des ganzen Archivs.", True),
    "Modelltest": ("#C9D1D9", "Einmaliger Vergleich der Modelle vor dem Start.", True),
    "Absender-Abgleich": ("#C9D1D9", "Einmaliges Zusammenführen doppelter Absender.", True),
}
CSS_KOSTEN = """
.zeitwahl{display:flex;gap:4px;flex-wrap:wrap;background:var(--fl);border:1px solid var(--linie);border-radius:10px;padding:4px;width:fit-content}
.zeitwahl a{padding:8px 14px;border-radius:7px;text-decoration:none;color:var(--grau);font-weight:600;font-size:14px}
.zeitwahl a.an{background:var(--nacht);color:var(--papier)}
.kopfzeile{display:flex;justify-content:space-between;align-items:end;gap:16px;flex-wrap:wrap;margin:28px 0 12px}
.saeulen-rahmen{overflow-x:auto;border:1px solid var(--linie);border-radius:12px;background:var(--karte);padding:18px 18px 8px}
.saeulen{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(18px,1fr);gap:4px;align-items:end;height:220px;min-width:520px;border-bottom:1px solid var(--ink);position:relative}
.saeule{display:flex;flex-direction:column-reverse;height:100%;justify-content:flex-start;position:relative}
.saeule i{display:block;width:100%;min-height:0}
.saeule i:last-child{border-radius:3px 3px 0 0}
.saeule b{position:absolute;left:50%;transform:translateX(-50%);font:500 11px "Plex Mono",monospace;color:var(--grau);white-space:nowrap}
.saeulen-achse{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(18px,1fr);gap:4px;min-width:520px;font-size:12px;color:var(--grau);padding-top:6px}
.saeulen-achse span{text-align:center;white-space:nowrap;overflow:hidden}
.legende2{display:flex;gap:14px;flex-wrap:wrap;font-size:13.5px;color:var(--grau);margin-top:12px}
.legende2 i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.zweck{display:grid;grid-template-columns:14px minmax(0,1fr) minmax(60px,180px) auto;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--linie)}
.zweck .punkt{width:12px;height:12px;border-radius:3px}
.zweck small{display:block;color:var(--grau);font-size:13px}
.zweck .balken2{height:8px;border-radius:2px;background:var(--fl);overflow:hidden}.zweck .balken2 i{display:block;height:100%}
.zweck b{font:500 15px "Plex Mono",monospace;text-align:right;white-space:nowrap}
.einmalig{display:flex;gap:18px;align-items:center;flex-wrap:wrap;background:var(--fl);border:1px solid var(--linie);border-radius:12px;padding:16px 20px;margin-top:14px}
.einmalig b{font:500 26px "Plex Mono",monospace}
td.zahl,th.zahl{text-align:right;font-family:"Plex Mono",monospace;white-space:nowrap}
"""


def geld(x):
    x = x or 0
    if x == 0: return "0 ct"
    if x < 0.01: return f"{x * 100:.2f} ct".replace(".", ",")
    if x < 1: return f"{x * 100:.1f} ct".replace(".", ",").replace(",0 ct", " ct")
    return f"{x:.2f} $".replace(".", ",")


def modellname(m):
    if not m or m.startswith("("): return m or "–"
    anbieter, _, name = m.partition("/")
    return name.replace("-", " ").replace("claude", "Claude").replace("gpt", "GPT").replace("qwen", "Qwen").title().replace("Gpt", "GPT") + f" <span class='klein'>({E(anbieter)})</span>"


def kosten_daten():
    rows = [dict(zeit=z, modell=m, zweck=w, dok=d, tin=a or 0, tout=b or 0, kosten=k or 0)
            for z, m, w, d, a, b, k in q("select zeit, modell, zweck, dok_id, tokens_ein, tokens_aus, kosten from kosten")]
    # Paperless-Chat & Index: Verbrauch des OpenRouter-Schlüssels je UTC-Tag minus eigene Buchungen
    konto = q("select zeit, nutzung, nutzung_tag from konto order by zeit")
    tag_ende, vorher = {}, None
    for z, n, nt in konto:
        tag_ende[z[:10]] = (n, nt)
    eigene = collections.Counter()
    for r in rows:
        try:
            utc = datetime.datetime.fromisoformat(r["zeit"]).astimezone(datetime.timezone.utc).date().isoformat()
        except ValueError:
            utc = r["zeit"][:10]
        eigene[utc] += r["kosten"]
    for tag in sorted(tag_ende):
        n, nt = tag_ende[tag]
        verbrauch = (n - vorher) if (vorher is not None and n is not None) else (nt or 0)
        vorher = n
        rest = (verbrauch or 0) - eigene[tag]
        if rest > 0.0005:
            rows.append(dict(zeit=tag + "T12:00:00", modell="(Paperless)", zweck="Paperless-Chat & Suchindex", dok=None, tin=0, tout=0, kosten=rest))
    return rows


_DOK_RATE = {"zeit": 0, "wert": 30.0}


def dok_rate():
    """Neue Dokumente pro Monat (Schnitt der letzten 90 Tage), stündlich zwischengespeichert."""
    import time as _t
    if _t.time() - _DOK_RATE["zeit"] > 3600:
        try:
            seit = (datetime.date.today() - datetime.timedelta(days=90)).isoformat()
            _DOK_RATE["wert"] = max(1.0, S_.api(f"documents/?page_size=1&fields=id&added__date__gt={seit}")["count"] / 3)
        except Exception:
            pass
        _DOK_RATE["zeit"] = _t.time()
    return _DOK_RATE["wert"]


def kosten_seite(p):
    z = p.get("z", ["tag"])[0]
    mit_erst = p.get("erst", ["0"])[0] == "1"
    rows = kosten_daten()
    heute = datetime.date.today()
    def datum(r): return datetime.date.fromisoformat(r["zeit"][:10])
    laufend = [r for r in rows if not ZWECK.get(r["zweck"], ("", "", False))[2]]
    einmal = [r for r in rows if ZWECK.get(r["zweck"], ("", "", False))[2]]
    summe = lambda rs: sum(r["kosten"] for r in rs)
    montag = heute - datetime.timedelta(days=heute.weekday())
    kz = [("Heute", summe(r for r in laufend if datum(r) == heute)),
          ("Diese Woche", summe(r for r in laufend if datum(r) >= montag)),
          ("Dieser Monat", summe(r for r in laufend if datum(r) >= heute.replace(day=1))),
          ("Dieses Jahr", summe(r for r in laufend if datum(r) >= heute.replace(month=1, day=1))),
          ("Laufend gesamt", summe(laufend))]
    # Prognose aus den letzten 30 Tagen
    seit30 = heute - datetime.timedelta(days=29)
    l30 = [r for r in laufend if datum(r) >= seit30]
    tage_aktiv = (heute - min((datum(r) for r in laufend), default=heute)).days + 1
    guthaben = q("select guthaben from konto where guthaben is not null order by zeit desc limit 1")
    guthaben = guthaben[0][0] if guthaben else None
    neu_doks = len({r["dok"] for r in l30 if r["zweck"] in ("Sortierung", "Schiedsrichter") and r["dok"]})
    pro_dok = summe(r for r in l30 if r["zweck"] in ("Sortierung", "Schiedsrichter")) / neu_doks if neu_doks else None
    if tage_aktiv >= 14:
        monat_prognose = summe(l30) / min(30, tage_aktiv) * 30
        prognose_text = "aus dem Verbrauch der letzten 30 Tage"
    else:  # zu wenig Daten: aus der Zahl neuer Dokumente der letzten 90 Tage schätzen
        doks_monat = dok_rate()
        monat_prognose = doks_monat * (pro_dok or 0.003) + 0.10
        prognose_text = f"geschätzt aus ca. {doks_monat:.0f} neuen Dokumenten pro Monat plus einigen Suchfragen – genauer nach 14 Tagen Betrieb"
    # Zeitachse
    if z == "woche":
        n = 12; start = montag - datetime.timedelta(weeks=n - 1)
        schluessel = lambda d: (d - datetime.timedelta(days=d.weekday()))
        eimer = [start + datetime.timedelta(weeks=i) for i in range(n)]
        beschr = lambda d: f"KW {d.isocalendar()[1]}"; titel_z = "letzte 12 Wochen"
    elif z == "monat":
        eimer = []; d = heute.replace(day=1)
        for _ in range(12):
            eimer.insert(0, d); d = (d - datetime.timedelta(days=1)).replace(day=1)
        schluessel = lambda d: d.replace(day=1); start = eimer[0]
        mon = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
        beschr = lambda d: f"{mon[d.month - 1]} {str(d.year)[2:]}"; titel_z = "letzte 12 Monate"
    elif z == "jahr":
        jahre = sorted({datum(r).year for r in rows} | {heute.year})
        eimer = [datetime.date(j, 1, 1) for j in range(jahre[0], heute.year + 1)]
        schluessel = lambda d: d.replace(month=1, day=1); start = eimer[0]
        beschr = lambda d: str(d.year); titel_z = "alle Jahre"
    else:
        z = "tag"; n = 30; start = heute - datetime.timedelta(days=n - 1)
        eimer = [start + datetime.timedelta(days=i) for i in range(n)]
        schluessel = lambda d: d; beschr = lambda d: f"{d.day}.{d.month}."; titel_z = "letzte 30 Tage"
    basis = rows if mit_erst else laufend
    im_zeitraum = [r for r in basis if datum(r) >= start]
    werte = {e: collections.Counter() for e in eimer}
    for r in im_zeitraum:
        k = schluessel(datum(r))
        if k in werte: werte[k][r["zweck"]] += r["kosten"]
    mx = max([sum(c.values()) for c in werte.values()] + [1e-9])
    zwecke = [w for w in ZWECK if any(c[w] for c in werte.values())]
    saeulen = []
    for e in eimer:
        c = werte[e]; tot = sum(c.values())
        teile = "".join(f'<i title="{E(w)}: {geld(c[w])}" style="height:{100 * c[w] / mx:.2f}%;background:{ZWECK[w][0]}"></i>' for w in zwecke if c[w])
        wert = f'<b style="bottom:calc({100 * tot / mx:.1f}% + 3px)">{geld(tot)}</b>' if tot and (len(eimer) <= 14 or tot >= mx * .6) else ""
        saeulen.append(f'<div class="saeule" title="{beschr(e)}: {geld(tot)}">{teile}{wert}</div>')
    jede = max(1, len(eimer) // 10)
    achse = "".join(f"<span>{beschr(e) if i % jede == 0 or i == len(eimer) - 1 else ''}</span>" for i, e in enumerate(eimer))
    leg = "".join(f'<span><i style="background:{ZWECK[w][0]}"></i>{E(w)}</span>' for w in zwecke) or '<span>Noch keine Kosten in diesem Zeitraum.</span>'
    # Wofür?
    nach_zweck = collections.defaultdict(lambda: [0.0, 0])
    for r in im_zeitraum: nach_zweck[r["zweck"]][0] += r["kosten"]; nach_zweck[r["zweck"]][1] += 1
    gz = sum(v[0] for v in nach_zweck.values()) or 1e-9
    zw_html = "".join(f'<div class="zweck"><span class="punkt" style="background:{ZWECK.get(w, ("#999",))[0]}"></span><span><b style="font:600 15px Plex Sans,sans-serif;text-align:left">{E(w)}</b>'
                      f'<small>{E(ZWECK.get(w, ("", ""))[1])} · {n} {"Tag(e)" if w.startswith("Paperless") else "Anfragen"}</small></span>'
                      f'<span class="balken2"><i style="width:{100 * k / gz:.1f}%;background:{ZWECK.get(w, ("#999",))[0]}"></i></span><b>{geld(k)}</b></div>'
                      for w, (k, n) in sorted(nach_zweck.items(), key=lambda kv: -kv[1][0])) or '<p class="klein">Noch keine Kosten in diesem Zeitraum.</p>'
    # Welches Modell?
    nm = collections.defaultdict(lambda: [0, 0, 0, 0.0])
    for r in im_zeitraum:
        x = nm[r["modell"]]; x[0] += 1; x[1] += r["tin"]; x[2] += r["tout"]; x[3] += r["kosten"]
    gm = sum(v[3] for v in nm.values()) or 1e-9
    tok = lambda t: f"{t / 1e6:.2f} Mio".replace(".", ",") if t >= 1e5 else f"{t:,}".replace(",", ".")
    mod_html = "".join(f"<tr><td>{modellname(m)}</td><td class='zahl'>{a if not m.startswith('(') else '–'}</td><td class='zahl'>{tok(ti) if ti else '–'}</td><td class='zahl'>{tok(to) if to else '–'}</td>"
                       f"<td class='zahl'>{geld(k / a) if a and not m.startswith('(') else '–'}</td><td class='zahl'><b>{geld(k)}</b></td><td style='min-width:90px'><div class='balken2' style='height:8px;border-radius:2px;background:var(--fl)'><i style='display:block;height:8px;border-radius:2px;width:{100 * k / gm:.1f}%;background:var(--petrol)'></i></div></td></tr>"
                       for m, (a, ti, to, k) in sorted(nm.items(), key=lambda kv: -kv[1][3]))
    # teuerste Vorgänge
    teuer = sorted((r for r in im_zeitraum if r["dok"] or r["zweck"] == "KI-Suche"), key=lambda r: -r["kosten"])[:8]
    teuer_html = "".join(f"<tr><td class='nr'>{r['zeit'][8:10]}.{r['zeit'][5:7]}. {r['zeit'][11:16]}</td><td>{E(r['zweck'])}</td><td>{modellname(r['modell'])}</td><td>{dok_link(r['dok']) if r['dok'] else '–'}</td><td class='zahl'><b>{geld(r['kosten'])}</b></td></tr>" for r in teuer)
    # einmalig
    em = collections.Counter()
    for r in einmal: em[r["modell"]] += r["kosten"]
    einmal_html = ""
    if einmal:
        teile = " · ".join(f"{modellname(m)} {geld(k)}" for m, k in em.most_common())
        einmal_html = (f'<div class="einmalig"><b>{geld(summe(einmal))}</b><span><strong>Einmalige Kosten</strong> der Erstsortierung am {E(min(r["zeit"] for r in einmal)[8:10])}.{E(min(r["zeit"] for r in einmal)[5:7])}.'
                       f'<br><span class="klein">{teile}</span></span><a href="?z={z}&erst={0 if mit_erst else 1}" style="margin-left:auto">{"Im Diagramm ausblenden" if mit_erst else "Im Diagramm anzeigen"}</a></div>')
    zw = "".join(f'<a class="{"an" if z == k else ""}" href="?z={k}&erst={1 if mit_erst else 0}">{n}</a>' for k, n in [("tag", "Tage"), ("woche", "Wochen"), ("monat", "Monate"), ("jahr", "Jahre")])
    kzh = "".join(f"<div><b>{geld(v)}</b><span>{n}</span><small>{'ohne einmalige Erstsortierung' if n == 'Laufend gesamt' else ''}</small></div>" for n, v in kz)
    gut = (f"<div><b>{geld(guthaben)}</b><span>Guthaben übrig</span><small>{('reicht noch ca. ' + (f'{guthaben / monat_prognose:.0f} Monate' if guthaben / monat_prognose < 120 else 'viele Jahre')) if monat_prognose > 0.001 else 'bei OpenRouter'}</small></div>" if guthaben is not None else "")
    titel = f"Letzte 30 Tage: {geld(summe(l30))}" + (f", ca. {geld(pro_dok)} pro Dokument" if pro_dok else "")
    return seite("Kosten", "/kosten", f"""<style>{CSS_KOSTEN}</style>
<h1>{E(titel)}</h1>
<p class="unter">Zu erwarten sind etwa <b>{geld(monat_prognose)} im Monat</b> ({E(prognose_text)}). Alle Beträge sind die tatsächlichen OpenRouter-Kosten der einzelnen Anfragen.</p>
<div class="zahlen">{kzh}{gut}</div>
{einmal_html}
<div class="kopfzeile"><h2 style="margin:0">Kosten im Verlauf <span class="klein" style="font:400 14px Plex Sans,sans-serif">{titel_z}{', inkl. Erstsortierung' if mit_erst else ''}</span></h2><nav class="zeitwahl">{zw}</nav></div>
<div class="saeulen-rahmen"><div class="saeulen">{''.join(saeulen)}</div><div class="saeulen-achse">{achse}</div><div class="legende2">{leg}</div></div>
<h2>Wofür ist es entstanden? <span class="klein" style="font:400 14px Plex Sans,sans-serif">{titel_z}</span></h2>{zw_html}
<div><h2>Welches Modell hat was gekostet? <span class="klein" style="font:400 14px Plex Sans,sans-serif">{titel_z}</span></h2><div class="tafel"><table><tr><th>Modell</th><th class="zahl">Anfragen</th><th class="zahl">Tokens ein</th><th class="zahl">aus</th><th class="zahl">Ø je Anfrage</th><th class="zahl">Kosten</th><th></th></tr>{mod_html or '<tr><td colspan=7>Noch keine Kosten.</td></tr>'}</table></div>
<p class="klein">Tokens sind Textstücke (etwa ¾ Wort). „ein“ = gelesener Dokumenttext, „aus“ = Antwort der KI. Bei älteren Einträgen wurden noch keine Tokens erfasst.</p></div>
<h2>Teuerste Vorgänge <span class="klein" style="font:400 14px Plex Sans,sans-serif">{titel_z}</span></h2><div class="tafel"><table><tr><th>Zeit</th><th>Wofür</th><th>Modell</th><th>Dok.</th><th class="zahl">Kosten</th></tr>{teuer_html or '<tr><td colspan=5>Noch nichts.</td></tr>'}</table></div>
<p class="klein" style="margin-top:18px">Tipp: Bei OpenRouter kannst du für deinen Schlüssel ein Ausgabenlimit setzen (openrouter.ai → Settings → Keys). Der Kontostand wird stündlich abgefragt.</p>""")

# ---------------------------------------------------------------- KI-Suche
SUCH_SKRIPT = """<script>{
const V=document.getElementById('verlauf'),F=document.getElementById('frage'),Fo=document.getElementById('form');let hist=[];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const PL=V.dataset.pl;
function md(t){return esc(t).replace(/\\*\\*(.+?)\\*\\*/g,'<b>$1</b>').replace(/\\[#(\\d+)\\]/g,(m,i)=>'<a class="ref" target="_blank" href="'+PL+'/documents/'+i+'/details">#'+i+'</a>').split(/\\n{2,}/).map(p=>'<p>'+p.replace(/\\n/g,'<br>')+'</p>').join('')}
function karte(d){return '<a class="karteikarte" target="_blank" href="'+PL+'/documents/'+d.id+'/details"><img loading="lazy" alt="" src="/vorschau/'+d.id+'"><div><b>'+esc(d.titel)+'</b>'+esc(d.datum||'')+' · '+esc(d.absender||'–')+'</div></a>'}
function add(cls,html){const d=document.createElement('div');d.className='msg '+cls;d.innerHTML=html;V.appendChild(d);V.scrollTop=V.scrollHeight;return d}
async function frage(t){if(!t.trim())return;document.getElementById('leer')?.remove();add('du',esc(t));hist.push({role:'user',content:t});F.value='';
 const w=add('ki','<span class="denkt"><i></i><i></i><i></i> sucht in den Dokumenten …</span>');
 try{const r=await fetch('/api/suche',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({verlauf:hist})});const j=await r.json();
  if(j.fehler)throw new Error(j.fehler);hist.push({role:'assistant',content:j.antwort});
  w.innerHTML=md(j.antwort)+(j.dokumente.length?'<div class="karten">'+j.dokumente.map(karte).join('')+'</div>':'');V.scrollTop=V.scrollHeight}
 catch(e){w.innerHTML='<p>Das hat nicht geklappt: '+esc(e.message)+'</p>'}}
Fo.addEventListener('submit',e=>{e.preventDefault();frage(F.value)});
F.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();frage(F.value)}});
document.querySelectorAll('.vorschlaege button').forEach(b=>b.addEventListener('click',()=>frage(b.textContent)));
document.getElementById('neu').addEventListener('click',()=>{hist=[];V.innerHTML='';location.reload()});
}</script>"""


def suche_seite():
    vs = K.TAX.get("such_beispiele") or ["Welche Versicherungen haben wir gerade?", "Wo ist die letzte Lohnsteuerbescheinigung?",
          "Was hat der Schornsteinfeger zuletzt berechnet?",
          "Welche Dokumente brauche ich für die Steuer 2025?", "Gibt es offene Mahnungen aus diesem Jahr?"]
    v = "".join(f"<button type='button'>{E(x)}</button>" for x in vs)
    return seite("KI-Suche", "/suche", f"""
<div style="display:flex;justify-content:space-between;align-items:end;gap:16px;flex-wrap:wrap;margin-bottom:16px"><div><h1>Frag deine Ablage</h1>
<p class="unter" style="margin:0">Stell eine Frage in eigenen Worten. Die KI durchsucht Paperless, liest die passenden Dokumente und zeigt sie dir.</p></div><button type="button" class="leise" id="neu">Neues Gespräch</button></div>
<div class="dialog"><div class="verlauf" id="verlauf" data-pl="{E(plink())}"><div id="leer"><p class="klein">Zum Beispiel:</p><div class="vorschlaege">{v}</div></div></div>
<form class="eingabe" id="form"><textarea id="frage" placeholder="Was suchst du? (Enter zum Senden)" aria-label="Frage"></textarea><button>Fragen</button></form></div>""", SUCH_SKRIPT)


WERKZEUGE = [
    {"type": "function", "function": {"name": "dokumente_suchen", "description": "Sucht Dokumente in Paperless. Volltext plus optionale Filter. Liefert bis zu 15 Treffer mit Titel, Datum, Absender, Typ, Tags, Speicherpfad und Textauszug.",
     "parameters": {"type": "object", "properties": {
        "suchbegriffe": {"type": "string", "description": "Volltext-Suchbegriffe (deutsch, wenige Stichworte; leer lassen, wenn nur gefiltert wird)"},
        "absender": {"type": "string", "description": "Teil des Absendernamens, z.B. 'HUK' oder 'Finanzamt'"},
        "dokumenttyp": {"type": "string", "enum": list(K.TAX["dokumenttypen"])},
        "tags": {"type": "array", "items": {"type": "string"}, "description": "Personen- oder Themen-Tags, die alle zutreffen müssen"},
        "speicherpfad": {"type": "string", "description": "exakter Name eines Speicherpfads aus der Liste im Systemprompt"},
        "datum_von": {"type": "string", "description": "JJJJ-MM-TT"}, "datum_bis": {"type": "string", "description": "JJJJ-MM-TT"},
        "sortierung": {"type": "string", "enum": ["relevanz", "neueste", "älteste"]}}, "required": []}}},
    {"type": "function", "function": {"name": "dokument_lesen", "description": "Liest den Text eines Dokuments (die ersten ca. 6000 Zeichen), um Details wie Beträge, Fristen oder Nummern zu beantworten.",
     "parameters": {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}}},
]


def _id_von(tab, name):
    if not name: return None
    n = name.lower()
    for k, v in tab.items():
        if k.lower() == n: return v["id"]
    for k, v in tab.items():
        if n in k.lower(): return v["id"]
    return None


def werkzeug(name, a, gesehen):
    S = S_.S
    if name == "dokument_lesen":
        d = S_.api(f"documents/{int(a['id'])}/")
        gesehen[d["id"]] = d
        return {"id": d["id"], "titel": d["title"], "datum": d["created"], "absender": S.korr_name.get(d["correspondent"]),
                "text": (d.get("content") or "")[:6000]}
    p = {"page_size": 15, "fields": "id,title,created,correspondent,document_type,tags,storage_path,__search_hit__"}
    if a.get("suchbegriffe"): p["query"] = a["suchbegriffe"]
    if a.get("absender"):
        ids = [str(v["id"]) for k, v in S.korr.items() if a["absender"].lower() in k.lower()][:30]
        p["correspondent__id__in"] = ",".join(ids) or "0"
    if a.get("dokumenttyp"):
        i = _id_von(S.typen, a["dokumenttyp"]); p["document_type__id"] = i or 0
    if a.get("tags"):
        ids = [str(_id_von(S.tags, t)) for t in a["tags"] if _id_von(S.tags, t)]
        if ids: p["tags__id__all"] = ",".join(ids)
    if a.get("speicherpfad"):
        i = _id_von(S.pfade, a["speicherpfad"]); p["storage_path__id"] = i or 0
    if a.get("datum_von"): p["created__date__gte"] = a["datum_von"]
    if a.get("datum_bis"): p["created__date__lte"] = a["datum_bis"]
    if a.get("sortierung") == "neueste" or (not a.get("suchbegriffe") and a.get("sortierung") != "älteste"): p["ordering"] = "-created"
    if a.get("sortierung") == "älteste": p["ordering"] = "created"
    r = S_.api("documents/?" + urllib.parse.urlencode(p))
    out = []
    for d in r["results"]:
        gesehen[d["id"]] = d
        hit = (d.get("__search_hit__") or {}).get("highlights") or ""
        out.append({"id": d["id"], "titel": d["title"], "datum": d["created"], "absender": S.korr_name.get(d["correspondent"]),
                    "typ": S.typ_name.get(d["document_type"]), "tags": [S.tag_name.get(t) for t in d["tags"] if S.tag_name.get(t) != "ai-processed"],
                    "speicherpfad": S.pfad_name.get(d["storage_path"]), "auszug": re.sub(r"<[^>]+>", "", hit)[:300]})
    return {"anzahl_gesamt": r["count"], "treffer": out}


def ki_suche(verlauf):
    S_.S.laden()
    heute = datetime.date.today().strftime("%d.%m.%Y")
    system = f"""Du bist die Dokumentensuche im privaten Paperless-Archiv von {HAUSHALT} (Personen: {", ".join(K.TAX["personen"])}). Heute ist der {heute}.
Nutze die Werkzeuge, bis du die Frage sicher beantworten kannst (mehrere Suchen mit anderen Begriffen/Filtern sind ausdrücklich erwünscht; Volltextsuche ist wörtlich, also Synonyme probieren). Für Beträge, Fristen, Nummern das Dokument lesen.
Personen-Tags: {", ".join(K.TAX["personen"])}. Themen-Tags: {", ".join(K.TAX["themen"])}.
Speicherpfade: {", ".join(sorted(S_.S.pfade))}.
Antworte kurz, freundlich und konkret auf Deutsch. Nenne jedes Dokument, auf das du dich beziehst, als [#ID] (z.B. [#1234]). Fett mit **…** für das Wichtigste. Wenn nichts gefunden wird, sag das ehrlich und schlage eine andere Suche vor. Erfinde nie Dokumente oder Inhalte."""
    msgs = [{"role": "system", "content": system}] + [{"role": m["role"], "content": str(m["content"])[:4000]} for m in verlauf[-12:]]
    gesehen = {}
    modell = CFG.get("such_modell", "anthropic/claude-haiku-5.5")
    kosten = 0.0
    for _ in range(8):
        body = {"model": modell, "messages": msgs, "tools": WERKZEUGE, "temperature": 0.2, "max_tokens": 1500, "usage": {"include": True}}
        req = urllib.request.Request(CFG.get("ki_endpunkt", "https://openrouter.ai/api/v1").rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + CFG["openrouter_key"], "Content-Type": "application/json", "X-Title": "IK Sortierer Suche"})
        d = json.load(urllib.request.urlopen(req, timeout=180))
        kosten += (d.get("usage") or {}).get("cost") or 0
        S_.kosten_buchen(modell, "KI-Suche", d.get("usage"))
        m = d["choices"][0]["message"]
        if not m.get("tool_calls"):
            antwort = m.get("content") or "Dazu habe ich nichts gefunden."
            ids = [int(x) for x in dict.fromkeys(re.findall(r"\[#(\d+)\]", antwort))]
            doks = []
            for i in ids[:12]:
                x = gesehen.get(i) or S_.api(f"documents/{i}/?fields=id,title,created,correspondent")
                doks.append({"id": i, "titel": x.get("title"), "datum": "{2}.{1}.{0}".format(*str(x.get("created", ""))[:10].split("-")) if x.get("created") else "",
                             "absender": S_.S.korr_name.get(x.get("correspondent"))})
            with LOCK:
                DB.execute("insert into suche values(?,?,?,?)", (datetime.datetime.now().isoformat(timespec="seconds"), verlauf[-1]["content"][:500], len(ids), kosten)); DB.commit()
            return {"antwort": antwort, "dokumente": doks}
        msgs.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": m["tool_calls"]})
        for tc in m["tool_calls"]:
            try:
                erg = werkzeug(tc["function"]["name"], json.loads(tc["function"]["arguments"] or "{}"), gesehen)
            except Exception as e:
                erg = {"fehler": str(e)[:300]}
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(erg, ensure_ascii=False)})
    return {"antwort": "Die Suche war zu umfangreich. Bitte stell die Frage etwas genauer.", "dokumente": []}


with LOCK:
    DB.execute("create table if not exists suche(zeit text, frage text, treffer integer, kosten real)"); DB.commit()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def auth(self):
        soll = "Basic " + base64.b64encode(f"{CFG['web_benutzer']}:{CFG['web_passwort']}".encode()).decode()
        if self.headers.get("Authorization") == soll: return True
        self.send_response(401); self.send_header("WWW-Authenticate", 'Basic realm="IK Sortierer", charset="UTF-8"'); self.end_headers(); return False

    def senden(self, b, typ, code=200, cache=False):
        self.send_response(code); self.send_header("Content-Type", typ); self.send_header("Content-Length", str(len(b)))
        if cache: self.send_header("Cache-Control", "max-age=86400")
        self.end_headers(); self.wfile.write(b)

    def antwort(self, txt, code=200): self.senden(txt.encode(), "text/html; charset=utf-8", code)

    def weiter(self, ziel):
        self.send_response(303); self.send_header("Location", ziel); self.end_headers()

    def host_merken(self):
        h = self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or ""
        ANFRAGE.host = hostname(h.split(",")[0])

    def do_GET(self):
        self.host_merken()
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith("/static/"):
            n = os.path.basename(u.path)
            f = os.path.join(STATIC, n)
            if os.path.isfile(f):
                typ = {"svg": "image/svg+xml", "woff2": "font/woff2", "png": "image/png"}.get(n.rsplit(".", 1)[-1], "application/octet-stream")
                return self.senden(open(f, "rb").read(), typ, cache=True)
            return self.senden(b"", "text/plain", 404)
        if not self.auth(): return
        p = urllib.parse.parse_qs(u.query)
        try:
            if u.path.startswith("/vorschau/") and u.path[10:].isdigit():
                req = urllib.request.Request(CFG["paperless_url"].rstrip("/") + f"/api/documents/{int(u.path[10:])}/thumb/", headers={"Authorization": "Token " + CFG["paperless_token"]})
                with urllib.request.urlopen(req, timeout=60) as r:
                    return self.senden(r.read(), r.headers.get("Content-Type", "image/webp"), cache=True)
            if u.path == "/verlauf": return self.antwort(verlauf(p))
            if u.path == "/kosten": return self.antwort(kosten_seite(p))
            r = {"/": uebersicht, "/suche": suche_seite, "/lernen": lernen, "/ordnung": ordnung, "/einstellungen": einstellungen}.get(u.path)
            if r: return self.antwort(r())
            self.antwort(seite("Nicht gefunden", "", "<h1>Seite nicht gefunden</h1>"), 404)
        except Exception as e:
            self.antwort(seite("Fehler", "", f"<h1>Da ist etwas schiefgegangen</h1><pre>{E(repr(e))}</pre>"), 500)

    def do_POST(self):
        self.host_merken()
        if not self.auth(): return
        n = int(self.headers.get("Content-Length", 0)); roh = self.rfile.read(n).decode()
        if self.path == "/api/suche":
            try:
                erg = ki_suche(json.loads(roh)["verlauf"])
            except Exception as e:
                erg = {"fehler": str(e)[:300]}
            return self.senden(json.dumps(erg, ensure_ascii=False).encode(), "application/json")
        f = {k: v[0] for k, v in urllib.parse.parse_qs(roh).items()}
        if self.path == "/einstellungen":
            CFG["modelle"] = [f.get("modell1", CFG["modelle"][0]).strip(), f.get("modell2", CFG["modelle"][1]).strip()]
            CFG["schiedsrichter"] = f.get("schiedsrichter", CFG["schiedsrichter"]).strip()
            CFG["such_modell"] = f.get("such_modell", CFG.get("such_modell", "")).strip() or "anthropic/claude-haiku-5.5"
            CFG["intervall"] = max(15, int(f.get("intervall", 60) or 60))
            CFG["tags_behalten"] = [t.strip() for t in f.get("tags_behalten", "").split(",") if t.strip()]
            CFG["pausiert"] = "pausiert" in f
            alle = {k: v[0] for k, v in urllib.parse.parse_qs(roh, keep_blank_values=True).items()}  # leere Felder = Adresse löschen
            for k, schema in (("paperless_link_lokal", "http://"), ("paperless_link_online", "https://"), ("sortierer_online", "https://")):
                if k in alle:
                    v = alle[k].strip().rstrip("/")
                    CFG[k] = (v if "://" in v else schema + v) if v else ""
            if f.get("link_modus") in LINK_MODI: CFG["link_modus"] = f["link_modus"]
            if CFG.get("paperless_link_lokal"): CFG.pop("paperless_link", None)
            with open(CFG_DATEI, "w") as fh: json.dump(CFG, fh, ensure_ascii=False, indent=2)
            return self.antwort(einstellungen("Gespeichert. Gilt ab sofort."))
        if self.path == "/neu" and f.get("id", "").isdigit():
            threading.Thread(target=S_.verarbeite, args=(int(f["id"]),), daemon=True).start()
            return self.weiter("/verlauf")
        if self.path == "/sammeln":
            threading.Thread(target=S_.korrekturen_sammeln, daemon=True).start(); return self.weiter("/lernen")
        if self.path == "/vergessen":
            with LOCK:
                DB.execute("delete from korrektur where id=? and feld=?", (int(f["id"]), f["feld"])); DB.commit()
            return self.weiter("/lernen")
        self.weiter("/")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64


def starte():
    Server(("0.0.0.0", CFG.get("web_port", 3000)), H).serve_forever()
