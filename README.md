<p align="center"><img src="sortierer/static/sortierer-logo.svg" width="72" alt="IK Sortierer Logo"></p>

# IK Sortierer – KI-Ablage für Paperless-ngx

**Bringt Ordnung in ein zugemülltes Paperless-ngx und hält sie dauerhaft.**
Ein KI-Agent (z.B. Claude Code) interviewt dich zu deinem Sortiergeschmack, sortiert alle vorhandenen Dokumente
einmal sauber neu und richtet danach einen kleinen Dienst ein, der jedes neue Dokument automatisch einordnet –
mit Weboberfläche, Statistiken und einer KI-Suche im Dialog.

> *English summary: An AI-agent-guided cleanup and auto-sorting service for Paperless-ngx. The agent interviews you about
> your preferred structure, re-sorts your whole archive via OpenRouter models, then installs a small service with a web UI
> and a conversational document search. Docs and UI are in German.*

![Übersicht](docs/screenshots/uebersicht.png)

## Warum?

KI-Tools wie paperless-ai legen gerne für fast jedes Dokument einen neuen Tag, Typ oder Absender an.
Nach ein paar tausend Dokumenten hat man dann **über 1.000 Korrespondenten, 3.000 Tags und 500 Dokumenttypen** –
und keine Ordnung mehr. Genau aus so einer Lage ist dieses Projekt entstanden:

| | vorher | nachher |
|---|---:|---:|
| Korrespondenten | 1.122 | 781 |
| Tags | 2.985 | 26 |
| Dokumenttypen | 485 | 22 |

Und das Ganze ist günstig: **im laufenden Betrieb meist unter 1 $ im Monat** (siehe [Was kostet das?](#was-kostet-das)).

## Was er kann

- **Feste Ordnung statt Wildwuchs.** Die KI darf nur Personen, Themen, Dokumenttypen und Versicherungsarten aus
  *deiner* Liste vergeben. Neue Themen legst du selbst in Paperless an (Tag unter „Thema“) – der Sortierer übernimmt sie.
- **Zwei Modelle + Schiedsrichter.** Jedes Dokument wird von zwei günstigen Modellen unterschiedlicher Anbieter
  eingeordnet. Sind sie sich uneinig, entscheidet ein stärkeres Modell. Kosten: im Schnitt **unter 1 Cent pro Dokument**.
- **Lernt von deinen Korrekturen.** Ändere einfach in Paperless etwas – der Sortierer merkt sich die Abweichung und
  nimmt sie als Regel mit. Außerdem bekommt die KI zu jedem Dokument die letzten Dokumente desselben Absenders als Vorlage.
- **Speicherpfade mit Vorrang-Regeln**, z.B. Gewerbe → Steuern je Jahr → Versicherung je Art → Privat je Person.
  Was für die Steuererklärung 2025 gebraucht wird, liegt in „Steuern 2025“.
- **Korrigiert Altlasten:** zusammengeführte Absender, bessere Titel, offensichtlich falsche Datumsangaben.
- **Weboberfläche** mit Aktenregal, Statistiken, Verlauf (vorher/nachher je Dokument), gelernten Korrekturen,
  der kompletten Ordnung und Einstellungen.
- **Kostenstatistik:** Was hat es heute, diese Woche, diesen Monat, dieses Jahr gekostet – aufgeteilt nach Modell und
  Grund (Sortierung, Schiedsrichter, KI-Suche, Paperless-Chat, einmalige Erstsortierung), mit Prognose und Guthaben-Reichweite.
- **Verknüpfungen passend zum Aufruf:** Öffnest du die Oberfläche im Heimnetz, führen alle Links zur lokalen
  Paperless-Adresse, kommst du über das Internet (z.B. per Cloudflare-Tunnel), zur Online-Adresse. Einstellbar unter
  „Einstellungen → Verknüpfungen zu Paperless“ (automatisch, immer lokal oder immer online).
- **KI-Suche im Dialog:** „Wo ist die Lohnsteuerbescheinigung 2025?“ – die KI durchsucht Paperless, liest die
  passenden Dokumente und zeigt sie als Karten an.
- Nur Python-Standardbibliothek, keine Abhängigkeiten. Läuft in jedem kleinen Container.

<table>
<tr><td><img src="docs/screenshots/ki-suche.png" alt="KI-Suche"></td><td><img src="docs/screenshots/verlauf.png" alt="Verlauf"></td></tr>
<tr><td align="center">KI-Suche im Dialog</td><td align="center">Verlauf: was wurde mit welchem Dokument gemacht</td></tr>
<tr><td><img src="docs/screenshots/kosten.png" alt="Kosten"></td><td><img src="docs/screenshots/gelernt.png" alt="Gelernt"></td></tr>
<tr><td align="center">Kostenstatistik nach Zeitraum, Modell und Grund</td><td align="center">Gelernte Korrekturen</td></tr>
</table>

<p align="center"><img src="docs/screenshots/handy.png" width="300" alt="Ansicht auf dem Handy"></p>

*Alle Screenshots stammen aus dem Demo-Modus mit einer frei erfundenen „Familie Muster“.*

## Installation – mit einem KI-Agenten (empfohlen)

Die Einrichtung ist bewusst so gebaut, dass ein KI-Agent sie mit dir zusammen erledigt. Der Agent fragt dich
nach deinen Wünschen, macht ein Backup, testet Modelle, zeigt dir Stichproben – und ändert erst etwas, wenn du zustimmst.

1. **Was du brauchst**
   - ein laufendes **Paperless-ngx** (empfohlen 2.19+ oder 3.x) mit Admin-Zugang und Shell-Zugriff auf den Server
   - einen Rechner/Container mit **Python 3.10+** für den Dienst (512 MB RAM reichen)
   - einen **OpenRouter-Schlüssel** mit etwas Guthaben (https://openrouter.ai/keys) – **5 $ reichen für den Anfang** (siehe Kosten unten)
   - [**Claude Code**](https://claude.com/claude-code) (oder einen anderen Coding-Agenten, siehe `AGENTS.md`)

2. **Repository holen und Agent starten**
   ```bash
   git clone https://github.com/redstar1978/ik-paperless-sortierer.git
   cd ik-paperless-sortierer
   claude
   ```

3. **Dem Agenten sagen:**
   > Richte den IK Sortierer für mein Paperless ein. Halte dich an die CLAUDE.md und interview mich zuerst zu meinem Sortiergeschmack.

Der Agent folgt dann der [`CLAUDE.md`](CLAUDE.md):

| Phase | Was passiert | Ändert Paperless? |
|---|---|---|
| 1–2 | Voraussetzungen, Verbindung testen, Bestandsaufnahme | nein |
| 3 | **Interview:** Personen, Dokumenttypen, Themen, Speicherpfade, Steuern, Versicherungen, Gewerbe, Titel-Stil … | nein |
| 4 | Backup | nein |
| 5–7 | Absender zusammenführen, Modelle testen, alle Dokumente sortieren, Stichprobe mit dir durchgehen | nein |
| 8–9 | Umsetzen in Paperless, Dateien verschieben, neue Startseite | **ja, nach deinem OK** |
| 10–12 | Dienst + Weboberfläche installieren, testen, Übergabe | – |

Das Interview ist der wichtigste Teil: Die Beispiel-Ordnung in `sortierer/taxonomie.example.json` gehört einer
erfundenen Familie und ist nur ein Startpunkt. Der Agent baut mit dir deine eigene `taxonomie.json`.

## Was kostet das?

Kurz: **wenig.** Die Software ist kostenlos, bezahlt werden nur die KI-Anfragen bei OpenRouter – nach Verbrauch,
ohne Abo. Beispielwerte aus einem echten Haushalt (Dezember 2026, Preise auf openrouter.ai können sich ändern):

| Wofür | Kosten |
|---|---:|
| **Laufender Betrieb:** ein neues Dokument einsortieren | ca. **0,1–1 Cent** |
| **Laufender Betrieb:** eine Frage an die KI-Suche oder den Paperless-Chat | ca. **0,2–1 Cent** |
| Chat-Suchindex für das ganze Archiv (3.600 Dokumente, einmalig) | ca. **0,20 $** |
| **Typischer Monat** (≈ 30 neue Dokumente + einige Fragen) | **meist unter 1 $** |

**Einmalig: die große Aufräum-Aktion.** Wer sein Archiv einmal komplett neu sortieren lässt, zahlt dafür einmal
etwa **0,3 Cent pro Dokument** – also grob:

| Archivgröße | einmalige Neusortierung |
|---:|---:|
| 500 Dokumente | ca. 1,50 $ |
| 1.000 Dokumente | ca. 3 $ |
| 3.600 Dokumente | ca. 11 $ |

Darin steckt schon die gründliche Variante: zwei Modelle prüfen jedes Dokument, bei Uneinigkeit entscheidet
ein drittes. Wer sparen will, lässt den Schiedsrichter weg oder testet erst mit einem Teil der Dokumente –
der Agent nennt dir vor jedem größeren Lauf die erwarteten Kosten und fragt nach.

Tipp: Bei OpenRouter kannst du für deinen Schlüssel ein **Ausgabenlimit** setzen (z.B. 5 $ im Monat) –
dann kann nie mehr ausgegeben werden, egal was passiert. Die Seite „Kosten“ der Weboberfläche zeigt jederzeit, was wofür angefallen ist.

## Demo ansehen (ohne Paperless, ohne Schlüssel)

```bash
python3 demo/demo.py        # -> http://localhost:3999  (Benutzer demo, Passwort demo)
```

## Datenschutz

- Zum Einordnen werden die **Texte deiner Dokumente** an OpenRouter und den jeweiligen Modellanbieter geschickt.
  Wer das nicht möchte, kann in `config.json` mit `ki_endpunkt` eine eigene OpenAI-kompatible Schnittstelle
  (z.B. ein lokales Modell) eintragen – die Qualität vorher mit `werkzeuge/04_benchmark.py` prüfen.
- Zugangsdaten stehen nur in `sortierer/config.json` (in `.gitignore`). Die Weboberfläche ist per Passwort geschützt
  und für das Heimnetz gedacht – nicht ungeschützt ins Internet stellen. Wer sie online nutzt, sollte sie nur über
  HTTPS (z.B. Cloudflare-Tunnel oder Reverse-Proxy) und mit einem starken Passwort erreichbar machen.

## Aufbau

```
sortierer/                 der Dienst (läuft dauerhaft)
  sortierer.py             holt neue Dokumente, fragt die Modelle, setzt das Ergebnis, sammelt Korrekturen
  klassifizierer.py        Prompt + JSON-Schema aus deiner taxonomie.json
  web.py                   Weboberfläche + KI-Suche (Port 3000)
  orlib.py                 schlanker OpenRouter-Client
  taxonomie.example.json   Beispiel-Ordnung (erfundene Familie)
  config.example.json      Vorlage für Zugangsdaten und Modelle
werkzeuge/                 einmalige Erstsortierung (01 … 10), vom Agenten gesteuert
demo/                      Demo-Modus und Screenshot-Skript
CLAUDE.md / AGENTS.md      Arbeitsanweisung für den KI-Agenten
```

## Manuelle Installation (Kurzform)

Ohne Agent: `config.example.json` → `config.json`, `taxonomie.example.json` → `taxonomie.json` anpassen, die Schritte
in `werkzeuge/` der Reihe nach ausführen (Details in `CLAUDE.md`), dann `sortierer/` nach `/opt/paperless-sortierer`
kopieren und `paperless-sortierer.service` aktivieren.

## Lizenz

Code: MIT-Lizenz (siehe `LICENSE`). Schriften: IBM Plex und Archivo unter der SIL Open Font License
(siehe `sortierer/static/LICENSE-FONTS.txt`). Das IK-Logo und die Plakette „Software von Ingo Köttker“ sind
Kennzeichen des Autors und nicht Teil der MIT-Lizenz.

---

<p align="right"><a href="https://www.xn--kttker-wxa.de"><img src="sortierer/static/ik-plakette.svg" height="24" alt="Software von Ingo Köttker"></a></p>
