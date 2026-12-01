"""Gemeinsame Helfer für die Werkzeuge der Erstsortierung. Liest ../sortierer/config.json und taxonomie.json."""
import json, os, sys, urllib.request

WZ = os.path.dirname(os.path.abspath(__file__))
SORTIERER = os.path.join(WZ, "..", "sortierer")
sys.path.insert(0, SORTIERER)
ARBEIT = os.path.join(WZ, "arbeit")          # Arbeitsdateien (enthalten private Daten, sind in .gitignore)
os.makedirs(ARBEIT, exist_ok=True)
CFG = json.load(open(os.environ.get("SORTIERER_CONFIG", os.path.join(SORTIERER, "config.json")), encoding="utf-8"))
os.environ.setdefault("OPENROUTER_KEY", CFG["openrouter_key"])


def pfad(name):
    return os.path.join(ARBEIT, name)


def api(p):
    url = p if p.startswith("http") else CFG["paperless_url"].rstrip("/") + "/api/" + p.lstrip("/")
    r = urllib.request.Request(url, headers={"Authorization": "Token " + CFG["paperless_token"], "Accept": "application/json; version=9"})
    return json.load(urllib.request.urlopen(r, timeout=180))


def alle(ep):
    out, u = [], ep + ("&" if "?" in ep else "?") + "page_size=100"
    while u:
        d = api(u); out += d["results"]; u = d["next"]
    return out


def laden(name):
    return json.load(open(pfad(name), encoding="utf-8"))


def speichern(name, daten):
    json.dump(daten, open(pfad(name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
