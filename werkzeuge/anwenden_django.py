# Schritt 8: Setzt arbeit/plan.json in Paperless um. Läuft IM Paperless-Container per "manage.py shell".
#   docker cp arbeit/plan.json <container>:/tmp/plan.json
#   docker cp anwenden_django.py <container>:/tmp/anwenden.py
#   docker exec <container> bash -c "cd /usr/src/paperless/src && python3 manage.py shell < /tmp/anwenden.py"
# Danach: document_renamer (Dateien verschieben) und document_index reindex.
# VORHER BACKUP! (z.B. document_exporter und/oder Snapshot)
import json
from django.db import transaction
from django.db.models import Count
from documents.models import Document, Tag, DocumentType, Correspondent, StoragePath, CustomField, CustomFieldInstance

plan = json.load(open("/tmp/plan.json"))
NONE = 0  # keine automatische Zuordnung durch Paperless – das macht der Sortierer


def hole(model, name, **extra):
    o = model.objects.filter(name__iexact=name).first() or model(name=name)
    for k, v in extra.items():
        setattr(o, k, v)
    o.matching_algorithm, o.match = NONE, ""
    o.save()
    return o


with transaction.atomic():
    eltern = {p["name"]: hole(Tag, p["name"], color=p["farbe"], is_inbox_tag=False) for p in plan["tag_eltern"]}
    tags = {}
    for t in plan["tags"]:
        o = hole(Tag, t["name"], color=t["farbe"], is_inbox_tag=False)
        if t.get("eltern"):
            o.tn_parent = eltern[t["eltern"]]; o.save()
        tags[t["name"]] = o
    for n in plan["tags_behalten"]:
        tags[n] = Tag.objects.filter(name__iexact=n).first() or hole(Tag, n, color="#adb5bd")
    typen = {n: hole(DocumentType, n) for n in plan["dokumenttypen"]}
    pfade = {}
    for sp in plan["speicherpfade"]:
        o = StoragePath.objects.filter(name=sp["name"]).first() or StoragePath(name=sp["name"])
        o.path, o.matching_algorithm, o.match = sp["pfad"], NONE, ""
        o.save(); pfade[sp["name"]] = o
    cf_jahr, _ = CustomField.objects.get_or_create(name="Steuerjahr", defaults={"data_type": "integer"})
    korr = {}
    for n in sorted({d["korrespondent"] for d in plan["dokumente"] if d["korrespondent"]}):
        o = Correspondent.objects.filter(name=n).first() or Correspondent.objects.filter(name__iexact=n).first() or Correspondent(name=n)
        o.matching_algorithm, o.match = NONE, ""
        o.save(); korr[n] = o

    behalten_namen = {n.lower() for n in plan["tags_behalten"]}
    for d in plan["dokumente"]:
        doc = Document.objects.get(pk=d["id"])
        alt_behalten = [t for t in doc.tags.all() if t.name.lower() in behalten_namen]
        felder = dict(title=d["titel"][:128], correspondent=korr.get(d["korrespondent"]) if d["korrespondent"] else None,
                      document_type=typen[d["dokumenttyp"]], storage_path=pfade.get(d["speicherpfad"]))
        if d.get("datum"):
            felder["created"] = d["datum"]
        Document.objects.filter(pk=doc.pk).update(**felder)
        doc.tags.set([tags[n] for n in d["tags"] if n in tags] + alt_behalten)
        CustomFieldInstance.objects.filter(document=doc, field=cf_jahr).delete()
        if d.get("steuerjahr"):
            CustomFieldInstance.objects.create(document=doc, field=cf_jahr, value_int=d["steuerjahr"])

    neu = {t.pk for t in tags.values()} | {e.pk for e in eltern.values()}
    if plan.get("alte_tags_loeschen", True):
        weg = Tag.objects.exclude(pk__in=neu); print("Tags gelöscht:", weg.count()); weg.delete()
    weg = DocumentType.objects.exclude(pk__in=[t.pk for t in typen.values()]); print("Dokumenttypen gelöscht:", weg.count()); weg.delete()
    weg = Correspondent.objects.annotate(n=Count("documents")).filter(n=0); print("Korrespondenten gelöscht:", weg.count()); weg.delete()
    weg = StoragePath.objects.annotate(n=Count("documents")).filter(n=0).exclude(pk__in=[p.pk for p in pfade.values()])
    print("Speicherpfade gelöscht:", weg.count()); weg.delete()
print("Dokumente aktualisiert:", len(plan["dokumente"]))
print("Hinweis: Workflows und Mail-Regeln, die alte Tags/Typen vergeben haben, jetzt im Paperless prüfen.")
