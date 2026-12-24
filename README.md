# digiKam-Statistik

Statistiken zur eigenen [digiKam](https://www.digikam.org)-Fotosammlung, mit Schwerpunkt auf erkannten Gesichtern
und einer Verbindung zum [Gramps](https://gramps-project.org)-Stammbaum. Die App läuft lokal und zeigt ihre
Auswertungen im Browser. Sie braucht nur Python ab 3.10, keine weiteren Pakete und kein Internet.

![Familienseite mit Beispieldaten](docs/familie.png)

## Starten

```sh
git clone https://github.com/quirin053/digikam_statistics.git
cd digikam_statistics
python3 -m digikam_statistics --demo   # mit erfundenen Beispieldaten ausprobieren
python3 -m digikam_statistics          # mit der eigenen Sammlung
```

Mit `pipx install .` steht der Befehl `digikam-statistics` dauerhaft zur Verfügung.

Die Datenbank findet die App über die digiKam-Einstellungen (`digikamrc`). Klappt das nicht, hilft
`--digikam /pfad/zu/digikam4.db` oder das Feld auf der Seite „Gramps verknüpfen“. digiKam darf dabei geöffnet bleiben.

## Gramps verbinden

Es gibt zwei Wege:

- **Datei:** In Gramps „Stammbäume → Exportieren → Gramps XML“ wählen und die `.gramps`- oder `.gpkg`-Datei angeben:
  `--gramps familie.gramps`. Eine geänderte Datei wird beim nächsten Laden der Seite neu eingelesen.
- **Direkt:** `--gramps-tree "Name des Stammbaums"` lässt Gramps den Stammbaum selbst exportieren. Gramps muss dafür
  geschlossen sein. Findet die App das Programm nicht, setzt man `GRAMPS_COMMAND`.

Beides geht auch auf der Seite **Gramps verknüpfen**. Dort ordnet man digiKam-Personen den Personen im Stammbaum zu.
Die App schlägt Zuordnungen vor und berücksichtigt dabei Geburts-, Ehe-, Ruf- und Spitznamen, ähnliche Schreibweisen
und ob die Fotos in die Lebenszeit fallen. Eindeutige Vorschläge lassen sich gesammelt übernehmen, über alle anderen
entscheidet man einzeln.

Die **Ausgangsperson** legt fest, aus wessen Sicht Verwandtschaft benannt wird. Voreingestellt ist die Hauptperson
aus Gramps.

## Was ausgewertet wird

| Seite | Inhalt |
|---|---|
| Überblick | Umfang, Zeitraum, Speicherplatz, Aufnahmen pro Jahr, Vollständigkeit der Angaben |
| Gesichter | Stand der Erkennung (bestätigt, vorgeschlagen, unbekannt, ignoriert), häufigste Personen, Menschen pro Bild, Personen im Lauf der Jahre, wer mit wem, Gesichtsgröße, größte Gruppenbilder, offene Vorschläge |
| Personen | sortierbare Liste, je Person eine Seite mit Zeitverlauf, Begleitung, Orten, Alben, Lebensalter und engster Familie |
| Familie | Fotos nach Verwandtschaft, Generation, Lebensalter und Geburtsname, Paare, mehrere Generationen auf einem Bild, nahe Verwandte ohne Foto, nächste Geburtstage, Aufnahmen vor der Geburt oder nach dem Tod |
| Besondere Tage | die Fotos selbst: Geburtstage, Hochzeiten, Hochzeitstage, Taufen und Ähnliches, auf denen die betreffende Person zu sehen ist; dazu Anzahl je Anlass und Jahr und wessen Geburtstage festgehalten sind |
| Zeit | Kalender, Wochentag und Uhrzeit, Jahreslauf, Wachstum, längste Serie und Pause |
| Orte | Karte, Länder, äußerste Punkte (ohne Onlinedienst) |
| Kamera & Dateien | Kameras, Objektive, Brennweite, Blende, ISO, Belichtungszeit, Auflösung, Formate |
| Ordnung | Stichwörter, Alben, Bewertungen, Farb- und Auswahlmarkierungen, Gruppen |

Zeitraum, Art der Aufnahme, Person und Sammlung lassen sich für alle Seiten filtern. Jedes Diagramm gibt es auch als Tabelle.

### Wie gezählt wird

- Gezählt werden sichtbare Aufnahmen, also nichts aus dem Papierkorb und keine ausgeblendeten Versionen.
- Eine Person gilt als abgebildet, wenn ihr Gesicht bestätigt oder ihr Stichwort vergeben ist. Unbestätigte Vorschläge
  zählen nur bei den Gesichtern.
- Bei ungenauen Geburtsdaten („um 1908“) ist das Alter geschätzt. Als unstimmig gilt eine Aufnahme erst, wenn sie auch
  außerhalb des ungenauen Zeitraums liegt.
- Als besonderer Tag zählt nur, was in Gramps ein taggenaues Datum hat. Mindestens eine der gefeierten Personen muss
  auf dem Foto sein, bei Hochzeitstagen also einer der Partner. Hochzeitstage enden mit Scheidung oder Tod. Selbst
  angelegte Ereignistypen wie „Einschulung“ zählen mit. Wer am 29. Februar geboren ist, feiert sonst am 1. März.
- Aufnahmen vom 1. Januar, exakt 0 Uhr, gelten nicht als besonderer Tag. Scans tragen dieses Datum oft, wenn nur das
  Jahr bekannt ist.
- Länder stammen aus vereinfachten Umrissen. Nahe an Grenzen kann die Zuordnung um einige Kilometer danebenliegen.

## Daten und Privatsphäre

digiKam- und Gramps-Daten sowie die Bilddateien werden nur gelesen. Verknüpfungen und Einstellungen liegen in
`~/.config/digikam-statistics/` (Windows: `%APPDATA%\digikam-statistics`). Der Server ist nur vom eigenen Rechner aus
erreichbar und weist Anfragen fremder Webseiten ab. Er kennt keine Anmeldung: Auf einem gemeinsam genutzten Rechner
können andere angemeldete Benutzer die Seite samt Fotos öffnen, solange die App läuft.

## Grenzen

- Unterstützt wird die SQLite-Datenbank von digiKam, nicht MySQL oder MariaDB.
- Fotos zeigt die App nur in Formaten, die der Browser kennt, vor allem JPEG, PNG und WebP. HEIC und TIFF kann nur
  Safari. RAW-Dateien und Videos erscheinen mit ihrem Dateinamen, ebenso Fotos auf nicht angeschlossenen Laufwerken und
  die Beispieldaten der Demo.
- Die App ist kein natives digiKam-Plugin. Solche Plugins sind in C++ geschrieben und müssen zur jeweiligen
  digiKam-Version passend übersetzt werden.

## Entwicklung

```sh
pip install -e '.[dev]'
python3 -m pytest
```

`tests/fixtures/digikam-8.2.sql` ist eine von digiKam 8.2 selbst angelegte Datenbank mit künstlichen Bildern.
Die Länderumrisse stammen von [Natural Earth](https://www.naturalearthdata.com) (gemeinfrei) und werden mit
`tools/build_countries.py` erzeugt.
