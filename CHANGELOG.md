# Änderungen

## 1.1.0 – 01.12.2026

**Neu**
- Seite **„Kosten“**: Kosten nach Tagen, Wochen, Monaten und Jahren als gestapeltes Diagramm, aufgeteilt nach Grund
  (Sortierung, Schiedsrichter, KI-Suche, Paperless-Chat & Suchindex, einmalige Erstsortierung) und nach Modell
  (Anfragen, Tokens, Ø je Anfrage). Dazu Kennzahlen (heute / Woche / Monat / Jahr), Prognose pro Monat,
  verbleibendes OpenRouter-Guthaben mit Reichweite und die teuersten Vorgänge.
- Jeder KI-Aufruf wird einzeln mit Modell, Zweck, Tokens und Kosten gebucht. Der Verbrauch des OpenRouter-Schlüssels
  wird stündlich abgefragt, so tauchen auch Kosten auf, die Paperless selbst verursacht (Chat, Suchindex).
- Die Erstsortierung (`werkzeuge/10_statistik_uebernehmen.py`) übernimmt ihre einmaligen Kosten in die Statistik.

**Behoben**
- Die Weboberfläche war während des stündlichen Korrektur-Abgleichs minutenlang nicht erreichbar. Der Abgleich holt
  die Dokumente jetzt gebündelt (100 pro Anfrage) und läuft im Hintergrund, ohne die Oberfläche zu blockieren.
- Falsch „gelernte“ Korrekturen: von Paperless automatisch angehängte Eltern-Tags („Person“, „Thema“), reine
  Groß-/Kleinschreibung beim Absender und „leer“ gegen „kein Absender“ gelten nicht mehr als Korrektur.
- Webserver nimmt mehr gleichzeitige Verbindungen an.

**Hinweis zum Update**: Neue Dateien einspielen und Dienst neu starten. Die Datenbank wird automatisch erweitert.
Wer schon falsche Korrekturen gesammelt hat, kann sie auf der Seite „Gelernt“ einzeln vergessen.

## 1.0.0 – 01.12.2026

Erste Veröffentlichung: Einrichtung per KI-Agent mit Interview, Erstsortierung aller Dokumente,
Sortier-Dienst mit Weboberfläche und KI-Suche im Dialog.
