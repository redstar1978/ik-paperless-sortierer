"""Schritt 3: Bereitet die Dokumente für die KI vor (arbeit/docs.json) und schreibt die kanonische Absenderliste."""
from gemeinsam import laden, speichern

d = laden("ist-stand.json"); m = laden("korr-mapping.json")
C, T, DT, SP = (d["meta"][k] for k in ["correspondents", "tags", "document_types", "storage_paths"])
speichern("korrespondenten.json", sorted(set(v for v in m.values() if v)))
docs = []
for x in d["docs"]:
    alt = C[str(x["correspondent"])]["name"] if x["correspondent"] else None
    docs.append(dict(id=x["id"], title=x["title"], created=x["created"], original_file_name=x["original_file_name"], content=x["content"],
                     alt_korrespondent=m.get(alt) if alt else None, alt_korr_roh=alt,
                     alt_tags=[T[str(t)]["name"] for t in x["tags"]], alt_typ=DT[str(x["document_type"])]["name"] if x["document_type"] else None,
                     alt_pfad=SP[str(x["storage_path"])]["name"] if x["storage_path"] else None))
speichern("docs.json", docs)
print(len(docs), "Dokumente vorbereitet,", len(set(m.values()) - {""}), "Korrespondenten")
