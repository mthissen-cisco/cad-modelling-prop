# Möbel aus Prompts als STL

Ein kurzer Prompt erzeugt einen runden Tisch oder einen Stuhl als eine zusammenhängende STL-Datei. Die Einheit ist Millimeter, so wie ein Slicer sie erwartet. Es braucht kein CAD-Programm und keinen weiteren Agenten.

Maße, die der Prompt nicht nennt, werden ergänzt: ein Tisch mit 120 cm Durchmesser und 75 cm Höhe, ein Stuhl mit 45 cm Sitzhöhe. `Maßstab 1:10` verkleinert das ganze Modell. Ein Tisch in Originalgröße passt nicht am Stück in einen üblichen 3D-Drucker.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Beispiele

```bash
python -m furniture "runder Tisch, Durchmesser 120 cm, Höhe 75 cm, 4 Beine" -o out/tisch.stl
python -m furniture "runder Tisch, Durchmesser 120 cm, Höhe 75 cm, Maßstab 1:10" -o out/tisch-mini.stl
python -m furniture "runder Tisch, Durchmesser 100 cm, ohne Zarge" -o out/tisch-ohne-zarge.stl
python -m furniture "Stuhl, Sitzhöhe 45 cm, Breite 46 cm, Lehne 40 cm" -o out/stuhl.stl
python -m furniture "round table, diameter 120 cm, height 75 cm" -o out/table.stl
```

Bei einem unbekannten Möbel, einer Zahl ohne Einheit oder einem unlesbaren Maßstab bricht das Programm ab und schreibt keine Datei.

Die beiden Beispielmodelle liegen zusätzlich als JSON vor, mit Maßen in Millimetern und den gemessenen Außenmaßen des STL: [examples/table.json](examples/table.json) und [examples/chair.json](examples/chair.json).

Für die Custom Item Library auf [collabexperience.com](https://collabexperience.com) liegt der Stuhl im Importformat `.vrcCustomItems.json`: [examples/stuhl.vrcCustomItems.json](examples/stuhl.vrcCustomItems.json). Das ist der Grundriss als geschlossener SVG-Pfad in Metern, dieselbe Struktur wie ein exportiertes Path-Shape-Objekt.

## Was der Prompt sagen kann

Tisch: `Durchmesser`, `Höhe`, `Plattenstärke`, `Beindurchmesser`, `3` bis `8 Beine`, `Zarge`, `ohne Zarge`.

Stuhl: `Sitzhöhe` (oder `Höhe`), `Breite`, `Tiefe`, `Lehne`, `Beindurchmesser`.

Einheiten: `mm`, `cm`, `m`. Deutsch und Englisch, Komma oder Punkt als Dezimalzeichen. Maßstab von `1:1` bis `1:20`.

Freie Formen, andere Möbel und STEP-Dateien sind nicht enthalten.

## Tests

```bash
python -m unittest discover -s tests
```
