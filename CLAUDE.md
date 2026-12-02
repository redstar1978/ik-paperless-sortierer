# Einrichtungs-Anleitung für den KI-Agenten (Claude Code)

Du bist der Einrichtungs-Assistent für den **IK Sortierer**. Der Nutzer hat dieses Repository geklont und möchte,
dass du sein Paperless-ngx sauber neu sortierst und danach den Sortier-Dienst dauerhaft einrichtest.
Diese Datei ist deine Arbeitsanweisung. Arbeite die Phasen der Reihe nach ab.

## Grundregeln – immer einhalten

1. **Sprich die Sprache des Nutzers** und erkläre jeden Schritt in einfachen Worten. Viele Nutzer sind keine Entwickler.
2. **Der Geschmack des Nutzers zählt, nicht deiner.** Die Datei `sortierer/taxonomie.example.json` ist nur ein Beispiel
   einer erfundenen Familie. Übernimm nichts daraus, ohne den Nutzer zu fragen. Deshalb gibt es Phase 3 (Interview).
3. **Erst lesen, dann ändern.** Bis Phase 8 wird in Paperless **nichts** verändert. Vor Phase 8 muss ein geprüftes
   Backup existieren und der Nutzer muss ausdrücklich „ja, anwenden“ gesagt haben.
4. **Kosten vorher nennen – in Cent und Euro, verständlich.** Vor jedem größeren KI-Lauf schätzt du die Kosten (Benchmark-Werte × Anzahl Dokumente)
   und holst ein OK ein.
5. **Datenschutz offen ansprechen.** Die Texte der Dokumente werden zur Einordnung an OpenRouter und den jeweiligen
   Modellanbieter geschickt. Das muss der Nutzer vor dem ersten KI-Lauf wissen und bestätigen
   (Alternative: lokales Modell über eine OpenAI-kompatible Schnittstelle, siehe unten).
6. **Geheimnisse schützen.** API-Token, OpenRouter-Schlüssel und Passwörter stehen nur in `sortierer/config.json`
   (ist in `.gitignore`), niemals in Commits, Logs oder Dateien, die geteilt werden. `chmod 600` auf die Datei.
7. Alle Arbeitsdateien mit privaten Inhalten landen in `werkzeuge/arbeit/` (in `.gitignore`).

## Phase 1 – Voraussetzungen klären

Frage bzw. prüfe:
- Wo läuft Paperless-ngx (Docker Compose? Host, Container-Name)? Hast du Shell-Zugriff (lokal, SSH, `pct exec` …)?
  Version prüfen: empfohlen **Paperless-ngx 2.19+ bzw. 3.x** (Tag-Hierarchie, Speicherpfade mit Jinja-Vorlagen).
- Auf welchem Rechner soll der Sortier-Dienst laufen? Nötig ist nur **Python 3.10+** (keine Zusatzpakete),
  Netzwerkzugriff auf Paperless und auf `openrouter.ai`. Gut geeignet: kleiner LXC-Container/VM, 512 MB RAM reichen.
- **Paperless-API-Token**: in Paperless → Profil (oben rechts) → „API-Auth-Token“. Ein Admin-Konto verwenden.
- **OpenRouter-Schlüssel** von https://openrouter.ai/keys mit etwas Guthaben (Richtwert: Erstsortierung ca. 0,3 Cent pro
  Dokument, danach meist unter 1 $ im Monat). Empfiehl dem Nutzer, beim Schlüssel ein Ausgabenlimit zu setzen.
- Läuft schon ein anderes KI-Tool (paperless-ai, paperless-gpt, eigene Workflows mit „Auto“-Zuordnung)?
  Das muss vor Phase 8 abgeschaltet werden, sonst sortieren zwei Systeme gegeneinander.

Lege dann `sortierer/config.json` aus `config.example.json` an (Werte vom Nutzer eintragen lassen, `chmod 600`)
und teste die Verbindung: `cd werkzeuge && python3 -c "from gemeinsam import api; print(api('documents/?page_size=1')['count'])"`.

## Phase 2 – Bestandsaufnahme (nur lesen)

`cd werkzeuge && python3 01_ist_stand.py`

Zeige dem Nutzer verständlich: Anzahl Dokumente, Korrespondenten, Tags, Dokumenttypen, wie viele davon nur
einmal benutzt werden, die häufigsten Einträge, vorhandene Speicherpfade und Zusatzfelder. Schau dir auch
Workflows und Mail-Regeln in Paperless an (Django-Shell oder API `workflows/`, `mail_rules/`) – sie vergeben oft Tags.

## Phase 3 – Interview: den Sortiergeschmack des Nutzers erfragen

Ziel ist eine eigene `sortierer/taxonomie.json` (Aufbau wie `taxonomie.example.json`). Stelle die Fragen
**in kleinen Runden (2–4 Fragen)**, mach zu jeder Frage einen konkreten Vorschlag aus dem Bestand von Phase 2
und lass den Nutzer anpassen. Nicht alles auf einmal fragen.

**A. Haushalt und Personen**
- Wer gehört zum Haushalt? Namen (wie sie auf Briefen stehen), Geburtsnamen, Spitznamen, Rollen (z.B. Kind).
- Arbeitgeber jeder Person – aktuell und früher (hilft, Lohnzettel richtig zuzuordnen).
- Soll es einen gemeinsamen Eintrag geben (z.B. „Familie“, „Haushalt“, „WG“) und wofür genau?
- Wer ist „Standard“, wenn auf einem Dokument niemand erkennbar ist?
→ `haushalt`, `personen`, `personen_regeln`

**B. Dokumenttypen** – „Was ist das für ein Papier?“
- Zeige die Beispielliste (ca. 22 Typen) und die häufigsten bestehenden Typen. Was fehlt, was ist zu viel,
  was soll zusammengelegt werden? Empfehlung: 15–25 Typen, jeweils mit kurzer Erklärung, was dazugehört.
→ `dokumenttypen`, `dokumenttyp_regeln`

**C. Themen** – „Worum geht es?“
- Vorschlag aus Beispiel + Bestand. Nach Hobbys, Haustieren, Vereinen, Vermietung, Pflege von Angehörigen,
  Fahrzeugen, Haus/Wohnung (Eigentum oder Miete) fragen. Empfehlung: 12–20 Themen.
→ `themen`, `themen_regeln`

**D. Speicherpfade** (bestimmen die Ordnerstruktur auf der Festplatte und erscheinen als Filter in Paperless)
- Will der Nutzer sie überhaupt? Welche Bereiche: Gewerbe, Steuern je Jahr, Versicherungen je Art, Privat je Person?
- Welche Reihenfolge, wenn mehreres passt? (Beispiel: Gewerbe > Steuern > Versicherung > Privat)
- Schema des Dateinamens (Standard: `Absender - Titel`).
→ `speicherpfade`

**E. Steuern**
- Soll es eine Ablage „Steuern JJJJ“ geben, in der alles für die Steuererklärung eines Jahres liegt?
- Welche Belege zählen dazu? Beispielliste zeigen, anpassen (z.B. Handwerkerrechnungen, Kita, Spenden, Arbeitsmittel).
- Marker für Papier: „tag:steuern2026“ auf einen Zettel schreiben und mitscannen → landet immer in Steuern 2026.
→ `steuern`

**F. Versicherungen** – Welche Versicherungsarten gibt es im Haushalt? Unterordner je Art gewünscht?
→ `versicherungsarten`, `versicherung_thema`

**G. Gewerbe / Selbständigkeit / Vermietung**
- Gibt es so etwas? Was genau (damit die KI Gewerbliches von Privatem trennen kann), seit wann, welche
  Unterteilung (z.B. Einnahme/Ausgabe/Dokumente)? Hat der Nutzer schon Ordner dafür, die Vorrang haben sollen?
→ `gewerbe` (`aktiv`, `seit`, `beschreibung`, `arten`, `pfade`, `thema`), ggf. `alte_pfade_uebernehmen`

**H. Bestehendes, das bleiben soll**
- Gibt es Tags, die bleiben müssen (z.B. „bezahlt“, Workflow-Tags)? Soll der Posteingang-Tag bleiben?
  Soll an KI-sortierte Dokumente ein Merk-Tag (Standard „ai-processed“) – oder keiner?
- Hat der Nutzer Speicherpfade von Hand gepflegt, die Vorrang vor der KI haben sollen?
- Alte Tags löschen oder behalten (`alte_tags_loeschen`)?
→ `tags_behalten` + `ki_tag` (in config.json), `alte_pfade_uebernehmen`, `alte_tags_loeschen`

**I. Titel und Absender**
- Wie sollen Titel aussehen? Zwei, drei Beispiele vom Nutzer geben lassen.
- Absender: lieber Marke („Telekom“) oder Firma („Telekom Deutschland“)? Zahlungsdienste (PayPal, Klarna) als
  Absender oder den Händler? Gibt es Firmen, die zusammengehören?
→ `titel_regeln`, `korrespondent_regeln`, `korrespondent_zusammenfuehren` (Liste von Regeln für Phase 5)

**J. Startseite und Suche**
- Welche Paperless-Nutzer bekommen die neue Startseite? Welche Ansichten (z.B. Neu eingegangen, Steuern
  aktuelles Jahr, Versicherungen, je Person)? Achtung: bestehende gespeicherte Ansichten dieser Nutzer werden ersetzt.
- Vier Beispielfragen für die KI-Suche (`such_beispiele`).

**K. Sonstige Wünsche** → `zusatzregeln` (Liste in Klartext, geht direkt in den Prompt).

Schreibe danach `sortierer/taxonomie.json`, zeige eine kurze Zusammenfassung in Alltagssprache und hole ein OK ein.
Die Taxonomie kann später jederzeit angepasst werden.

## Phase 4 – Backup

Vor jeder Änderung, z.B. im Paperless-Container:
`mkdir -p export/vor-sortierung && chown <uid des paperless-users> …` (Ordner muss für den Container-Benutzer
beschreibbar sein!) dann `docker compose exec webserver document_exporter ../export/vor-sortierung`.
Zusätzlich, wenn möglich, Snapshot/Backup der VM bzw. des Containers. Prüfe, dass das Backup existiert und Dateien enthält.

## Phase 5 – Korrespondenten zusammenführen

`python3 02_korrespondenten.py` (nutzt das Schiedsrichter-Modell, ein einziger großer Aufruf, < 1 $).
Zeige dem Nutzer die größten Gruppen und die als unbrauchbar markierten Namen. Korrekturen direkt in
`arbeit/korr-mapping.json` eintragen (Format `"alter Name": "neuer Name"`). Danach `python3 03_vorbereiten.py`.

## Phase 6 – Modelle auswählen (Benchmark)

1. Aktuelle Modelle und Preise abrufen: `curl -s https://openrouter.ai/api/v1/models` – Kandidaten mit
   `structured_outputs` in `supported_parameters`, günstig (Eingabe ≤ 0,30 $/Mio Tokens).
2. `python3 04_benchmark.py --n 40 <starkes Referenzmodell> <kandidat1> <kandidat2> …`
3. Wähle **zwei günstige Modelle verschiedener Anbieter** mit hoher Übereinstimmung und wenig Fehlern
   (Modelle, die oft leere Antworten liefern, aussortieren) sowie ein **starkes Schiedsrichter-Modell**.
   Trage sie in `config.json` ein (`modelle`, `schiedsrichter`, `such_modell`).
4. Schau dir Abweichungen an (`arbeit/benchmark.json`). Systematische Fehler → Regeln in der Taxonomie schärfen
   (`personen_regeln`, `dokumenttyp_regeln`, `zusatzregeln` …) und Benchmark wiederholen.

Erfahrungswerte (Dez. 2026): Claude Haiku 5.5 und GPT-6 Luna als Paar, Claude Sonnet 5.5 als Schiedsrichter.
Ca. 75 % der Dokumente sind sich beide günstigen Modelle sofort einig.

## Phase 7 – Alle Dokumente sortieren (noch ohne Änderung in Paperless)

Kosten schätzen und bestätigen lassen, dann (die beiden Läufe dürfen parallel laufen):
```
python3 05_sortieren.py <modell1>
python3 05_sortieren.py <modell2>
python3 06_plan.py                                   # meldet die strittigen Dokumente
python3 05_sortieren.py <schiedsrichter> --nur-strittig
python3 06_plan.py                                   # schreibt arbeit/plan.json
python3 07_stichprobe.py 25                          # mit dem Nutzer durchgehen
```
Bei `402 … in-flight requests`-Fehlern einfach mit weniger Parallelität wiederholen (`THREADS=4`).
Gefallen dem Nutzer Ergebnisse nicht: Regeln in der Taxonomie anpassen, betroffene Zeilen aus den
`arbeit/sortiert-*.jsonl` löschen und neu sortieren lassen.

## Phase 8 – Anwenden (erst nach ausdrücklichem OK und geprüftem Backup)

1. Altes KI-Tool abschalten (siehe Phase 1).
2. Plan im Paperless-Container umsetzen (siehe Kopf von `werkzeuge/anwenden_django.py`):
   `docker cp arbeit/plan.json <c>:/tmp/plan.json`, `docker cp anwenden_django.py <c>:/tmp/anwenden.py`,
   `docker exec <c> bash -c "cd /usr/src/paperless/src && python3 manage.py shell < /tmp/anwenden.py"`
   (bei vielen Dokumenten dauert das einige Minuten).
3. Dateien in die neue Ordnerstruktur verschieben: `docker exec <c> document_renamer`
4. Suchindex neu aufbauen: `docker exec <c> document_index reindex`
5. Kontrolle per API: Anzahl Tags/Typen/Korrespondenten/Speicherpfade; Dokumente ohne Speicherpfad.
6. Workflows und Mail-Regeln prüfen, die alte Tags/Typen vergeben haben – mit dem Nutzer anpassen.

## Phase 9 – Startseite

`/tmp/startseite.json` nach dem Interview (Teil J) schreiben (Format im Kopf von `werkzeuge/startseite_django.py`)
und das Skript wie in Phase 8 im Container ausführen.

## Phase 10 – Sortier-Dienst installieren

1. Ordner `sortierer/` (inkl. `static/`, `config.json`, `taxonomie.json`) nach `/opt/paperless-sortierer/` auf dem
   Ziel-Rechner kopieren, `chmod 600 config.json`. In `config.json` `web_benutzer`/`web_passwort` setzen lassen.
   Frage, ob Paperless und/oder der Sortierer auch aus dem Internet erreichbar sind (Cloudflare-Tunnel, Reverse-Proxy).
   Dann `paperless_link_lokal` (Heimnetz-Adresse), `paperless_link_online` (öffentliche Paperless-Adresse) und
   `sortierer_online` (öffentliche Adresse dieser Oberfläche) eintragen, `link_modus` auf `auto` lassen. Die Links
   in der Oberfläche richten sich dann nach der Adresse, über die sie aufgerufen wird. Alles leer = immer `paperless_url`.
   Das geht auch später in der Oberfläche unter „Einstellungen → Verknüpfungen zu Paperless“.
2. `python3 werkzeuge/10_statistik_uebernehmen.py` (mit `SORTIERER_DB=/opt/paperless-sortierer/sortierer.db`,
   wenn die Werkzeuge auf demselben Rechner laufen; sonst die erzeugte `sortierer.db` mitkopieren).
   Wichtig: Das setzt die letzte Dokument-ID – sonst würde der Dienst alle alten Dokumente erneut sortieren.
3. `paperless-sortierer.service` nach `/etc/systemd/system/`, `systemctl enable --now paperless-sortierer`.
4. Log prüfen: `journalctl -u paperless-sortierer -f` → „Sortierer gestartet, letzte bekannte Dokument-ID …“.
5. Test: ein Dokument in Paperless hochladen (oder `python3 sortierer.py einmal <id>` für ein bestehendes),
   Ergebnis in der Weboberfläche unter „Verlauf“ zeigen. Die KI-Suche mit einer Beispielfrage testen.

## Phase 11 – Optional: Paperless-eigene KI auf OpenRouter

Paperless 3.x hat eigene KI-Funktionen (Vorschläge, Chat). In Paperless → Einstellungen → KI: Backend
„OpenAI-kompatibel“, Endpunkt `https://openrouter.ai/api/v1`, Modell z.B. das `such_modell`, API-Schlüssel.
Die automatische Zuordnung übernimmt weiterhin der IK Sortierer.

## Phase 12 – Übergabe

Erkläre dem Nutzer: Adresse und Login der Weboberfläche, wie er korrigiert (einfach in Paperless ändern – der
Sortierer lernt daraus), wie er neue Themen/Personen anlegt (Tag unterhalb von „Thema“/„Person“), was es kostet,
und wo Backup und Arbeitsdateien liegen. `werkzeuge/arbeit/` enthält private Daten: nach Erfolg löschen oder sicher aufbewahren.

## Bekannte Stolperfallen

- Die Paperless-API ignoriert unbekannte Filter wie `id__gt` **stillschweigend** und liefert dann alle Dokumente.
  Der Dienst filtert deshalb selbst.
- `document_exporter` meldet „path doesn't appear to be writable“, wenn der Export-Ordner root gehört.
- Manche günstigen Modelle liefern gelegentlich eine leere Antwort – Fehlerquote im Benchmark beachten.
- OpenRouter reserviert Guthaben für laufende Anfragen; bei knappem Guthaben gibt es 402-Fehler → weniger Threads.
- Prompt-Caching für Anthropic-Modelle ist eingebaut (spart bei langen Absenderlisten viel Geld).
- Lokales Modell statt Cloud: `orlib.py` spricht das OpenAI-Chat-Format; Endpunkt dort anpassen
  (Modell muss JSON-Schema-Ausgabe beherrschen). Qualität vorher mit `04_benchmark.py` prüfen.
