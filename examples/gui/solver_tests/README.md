# Solver-Testprojekte

![Übersicht der Layouts](overview.png)

Diese Projekte sind normale GUI-Jobs.  Öffnen mit

```bat
run_gui.bat examples\gui\solver_tests\line_50ohm_0100um.json
```

oder auf der Kommandozeile rechnen:

```powershell
$env:PYTHONPATH='src'
python -m mom2d.cli run examples\gui\solver_tests\line_50ohm_0100um.json `
    -o examples\gui\solver_tests\line_50ohm_0100um.s2p `
    --report examples\gui\solver_tests\line_50ohm_0100um.report.json `
    --summary
```

Die Jobs benutzen die schnellen GUI-Defaults `toeplitz=auto`,
`toeplitz max=20000`, `terminal threads=8`.  Damit nimmt die 0,05-mm-Linie
automatisch den BTTB-Pfad, die 0,1-mm-Linie den direkten Toeplitz-/LU-Pfad.

## Übersicht

Gemessen auf dem Referenzrechner (i9-9900K, 8 Kerne, 32 GB), ein Lauf; die
Zeiten streuen um ±10 %.  Die `.s2p`- und `.report.json`-Dateien liegen jeweils
neben dem Job; dieselben Daten sind unter `results` im Job eingebettet, sodass
die GUI die Kurven beim Öffnen sofort anzeigt.

| Projekt | Zelle | Tore | N | Wall | Was es zeigt |
|---|---:|---:|---:|---:|---|
| `line_50ohm_coarse.json` | 0,5 mm | 2 | 51 | 2,2 s | Schneller Smoke-Test; die Linie ist eine Zelle breit, S11 0,085 / S21 0,996 bei 1 GHz |
| `line_50ohm_0100um.json` | 0,1 mm | 2 | 2 255 | 7,7 s | Direkter Toeplitz-Fill + LU; S11 0,063 / S21 0,998 bei 1 GHz |
| `line_50ohm_0050um.json` | 0,05 mm | 2 | 9 510 | 33,1 s | BTTB-Direktlöser, keine dichte Matrix; S11 0,053 / S21 0,999 bei 1 GHz |
| `coupled_pair_4port.json` | 0,5 mm | 4 | 568 | 4,5 s | Vier-Port-Multiport, zwei 2-mm-Leitungen mit 1 mm Abstand; \|S21\| 0,992, Unitarität 2,3e-5 |
| `u_bend_delay.json` | 0,25 mm | 2 | 404 | 4,5 s | Scharfer U-Bend, beide Tore auf derselben Kante; S11 0,49 / S21 0,87 bei 1 GHz (bewusst reflektierend) |
| `stub_notch.json` | 0,25 mm | 2 | 410 | 10,2 s | Offener Stub als Notch-Filter; \|S21\|-Minimum 0,033 bei 5 GHz |
| `patch_5ghz.json` | 0,25 mm | 1 | 5 556 | 35,1 s | Kanten-gespeiste Patch-Antenne, S11; Dip \|S11\| 0,862 bei 5,25 GHz (flach, siehe unten) |
| `ring_resonator.json` | 0,25 mm | 2 | 4 318 | 54,0 s | Quadratischer 16 × 16 mm Ringresonator, 0,25 mm Spalt, keine Galvanik; S11 0,861 / S21 0,416 bei 3,0 GHz |
| `ring_resonator_V2log21.json` | 0,25 mm | 2 | 4 318 | 111 s | Ringresonator mit 21 logarithmisch verteilten Frequenzpunkten über 2,8–3,2 GHz für den Vektor-Curve-Fit (21-Punkt-Sweep) |

Weitere Beispiele im selben GUI-Ordner:

- `examples/gui/coupled_50mm/` – 50-mm-Koppler aus Gerber-Daten, 4 Tore
- `examples/gui/triangle_filter_5g/` – Triangle/RWG-Filter bei 5 GHz
- `examples/gui/triangle_u_gmsh/` – U-förmiges Kupfer mit Gmsh-Vernetzung

## Was die Projekte abdecken

- **Raster/FFT, verschiedene Zellen:** 0,5 / 0,25 / 0,1 / 0,05 mm.
- **Direkter Pfad:** kleine N über die LU, große N über BTTB; `toeplitz_direct`
  steht in jedem Report.
- **Mehrtor:** 4-Port-Koppler; 1-Port-Patch.
- **Diskontinuitäten:** U-Bend und offener Stub.
- **Resonanz:** Stub-Notch, Patch-S11 und der quadratische Ringresonator
  ohne galvanische Verbindung bei 3,0 GHz.
- **Verlustfrei:** alle Beispiele mit `tan_d=0`, damit die S-Parameter sauber
  vergleichbar sind.

## Ergebnisse und Grenzen

Die vorberechneten `.s2p`-Dateien sind Touchstone-1.0 (RI, 50 Ω).  Der
`.report.json` enthält `unknowns`, `elapsed_s`, `solve_seconds`,
`fft_table_seconds`, `toeplitz_fill_seconds` und `toeplitz_direct`.
Beim Speichern eines Projekts schreibt die GUI geladene S-Parameter als
`results` in die Job-JSON; die Beispiele nutzen das bereits.

- Die **0,5-mm-Linie** ist nur eine Zelle breit und dient als schneller
  Sicht-/Smoke-Test, nicht als quantitatives 50-Ω-Ergebnis.
- Der **Patch** ist direkt an der Kante gespeist; dadurch ist der S11-Dip
  flach.  Für einen besser angepassten Patch wäre eine Einspeisung mit
  Inset oder λ/4-Transformator nötig (nicht enthalten).
- Der **U-Bend** ist absichtlich scharf (0,5-mm-Linie, kleiner Radius) und
  reflektiert; er testet die 2D-Stromführung, keine Impedanzanpassung.
- Der **Stub** ist 0,5 mm breit und liegt auf einem 0,25-mm-Raster (2 Zellen).
- Der **Ringresonator** ist ein geschlossener 16 × 16 mm Rahmen und berührt
  die Durchgangsleitung nicht; der 0,25 mm breite Spalt entlang einer Seite
  ist die einzige Kopplung.  Bei 3,0 GHz zeigt S11 ein starkes Maximum (0,861)
  und S21 ein Minimum (0,416); abseits der Resonanz bleibt |S21| über 0,98.
  Die 54,0 s sind Wandzeit inklusive Prozessstart; der Report nennt 52,3 s
  Solverzeit.

## Neu erzeugen

```powershell
$env:PYTHONPATH='src'
python examples\gui\solver_tests\make_examples.py
```

Das Skript schreibt die Job-JSONs und bettet vorhandene `.s2p`/`.report.json`
als `results` ein.  Neue Ergebnisdateien entstehen beim Rechnen; die hier
abgelegten `.s2p`/`.report.json` sind ein Referenzlauf.
`make_preview.py` zeichnet die Layout-Übersicht `overview.png` neu.
