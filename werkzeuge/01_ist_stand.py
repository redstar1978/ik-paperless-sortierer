"""Schritt 1: Liest alle Dokumente + Stammdaten aus Paperless (nur lesend) und zeigt, wie unordentlich es ist."""
import collections, statistics
from gemeinsam import alle, speichern

meta = {k: {o["id"]: o for o in alle(k + "/")} for k in ["correspondents", "tags", "document_types", "storage_paths", "custom_fields"]}
docs = alle("documents/?fields=id,title,created,correspondent,document_type,tags,storage_path,owner,original_file_name,content,custom_fields")
speichern("ist-stand.json", {"meta": {k: {str(i): o for i, o in v.items()} for k, v in meta.items()}, "docs": docs})
print(f"Dokumente: {len(docs)}")
for art, feld in [("correspondents", "correspondent"), ("document_types", "document_type"), ("storage_paths", "storage_path")]:
    n = collections.Counter(d[feld] for d in docs)
    eins = sum(1 for i in meta[art] if n.get(i, 0) == 1); leer = sum(1 for i in meta[art] if n.get(i, 0) == 0)
    print(f"{art:16s} {len(meta[art]):5d}  davon mit 1 Dokument: {eins}, ungenutzt: {leer}")
n = collections.Counter(t for d in docs for t in d["tags"])
print(f"{'tags':16s} {len(meta['tags']):5d}  davon mit 1 Dokument: {sum(1 for i in meta['tags'] if n.get(i, 0) == 1)}")
print("\nHäufigste Tags:", ", ".join(f"{meta['tags'][i]['name']} ({c})" for i, c in n.most_common(25)))
k = collections.Counter(d["correspondent"] for d in docs)
print("\nHäufigste Korrespondenten:", ", ".join(f"{meta['correspondents'][i]['name']} ({c})" for i, c in k.most_common(25) if i))
print("\nSpeicherpfade:", ", ".join(f"{o['name']} ({o['path']})" for o in meta["storage_paths"].values()) or "-")
print("Zusatzfelder:", ", ".join(o["name"] for o in meta["custom_fields"].values()) or "-")
print("Textlänge Median:", statistics.median(len(d["content"] or "") for d in docs))
