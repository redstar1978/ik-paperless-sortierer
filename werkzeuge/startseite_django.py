# Schritt 9: Baut eine aufgeräumte Paperless-Startseite (Dashboard + Seitenleiste). Läuft IM Paperless-Container.
# Erwartet /tmp/startseite.json, z.B.:
# {"app_titel": "Familie Muster", "nutzer": ["max", "erika"],
#  "ansichten": [
#    {"name": "Neu eingegangen", "art": "neu", "dashboard": true},
#    {"name": "Steuern 2025", "art": "speicherpfad", "wert": "Steuern 2025", "dashboard": true, "seitenleiste": true},
#    {"name": "Versicherungen", "art": "tag", "wert": "Versicherung", "dashboard": true, "seitenleiste": true},
#    {"name": "Max", "art": "tag", "wert": "Max", "seitenleiste": true},
#    {"name": "Gewerbe", "art": "speicherpfade", "wert": ["Gewerbe Ausgabe", "Gewerbe Einnahme"], "dashboard": true}]}
# ACHTUNG: löscht die bisherigen gespeicherten Ansichten der genannten Nutzer.
import json
from documents.models import SavedView, SavedViewFilterRule, Tag, StoragePath, DocumentType, UiSettings
from paperless.models import ApplicationConfiguration
from django.contrib.auth.models import User

c = json.load(open("/tmp/startseite.json"))
if c.get("app_titel"):
    cfg = ApplicationConfiguration.objects.first(); cfg.app_title = c["app_titel"]; cfg.save()
FELDER = ["title", "correspondent", "documenttype", "created", "tag"]


def regeln(a):
    art, w = a["art"], a.get("wert")
    if art == "neu": return []
    if art == "tag": return [(6, str(Tag.objects.get(name=w).pk))]
    if art == "speicherpfad": return [(25, str(StoragePath.objects.get(name=w).pk))]
    if art == "speicherpfade": return [(30, ",".join(str(StoragePath.objects.get(name=x).pk) for x in w))]
    if art == "dokumenttyp": return [(4, str(DocumentType.objects.get(name=w).pk))]
    raise ValueError(art)


for uname in c["nutzer"]:
    u = User.objects.get(username=uname)
    SavedView.objects.filter(owner=u).delete()
    dash, side = [], []
    for a in c["ansichten"]:
        v = SavedView.objects.create(owner=u, name=a["name"], sort_field="added" if a["art"] == "neu" else a.get("sortierung", "created"),
                                     sort_reverse=True, page_size=a.get("anzahl", 10), display_mode=a.get("anzeige", "smallCards" if a["art"] == "neu" else "table"),
                                     display_fields=FELDER)
        for rt, val in regeln(a):
            SavedViewFilterRule.objects.create(saved_view=v, rule_type=rt, value=val)
        if a.get("dashboard"): dash.append(v.pk)
        if a.get("seitenleiste"): side.append(v.pk)
    ui, _ = UiSettings.objects.get_or_create(user=u, defaults={"settings": {}})
    st = ui.settings or {}
    st.setdefault("saved_views", {}).update({"dashboard_views_visible_ids": dash, "dashboard_views_sort_order": dash,
                                             "sidebar_views_visible_ids": side, "sidebar_views_sort_order": side})
    ui.settings = st; ui.save()
    print(uname, "Dashboard", dash, "Seitenleiste", side)
