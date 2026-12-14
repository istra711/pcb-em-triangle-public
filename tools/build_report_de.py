"""Build ``docs/PCB_EM_Implementierungsbericht.odt`` — the German edition.

    python tools/build_report_de.py

It is a translation of ``tools/build_report.py``, not a different document: the
same sections, the same tables, the same measured numbers, the same retraction
record.  The figures come from ``examples/report_figures.py de``.

Translation policy: identifiers, file names, units and numbers are shared with
the English edition; decimal points stay points so that prose, tables and
figures agree.  "Gate" is kept as the project's term for an acceptance gate and
is explained the first time it appears.
"""

from __future__ import annotations

import json
import os

from odt_builder import Report

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG = os.path.join(ROOT, "docs", "figures", "report", "de")
DATA = os.path.join(ROOT, "docs", "figures", "report", "data")
OUT = os.path.join(ROOT, "docs", "PCB_EM_Implementierungsbericht.odt")
PAGES = os.path.join(DATA, "pages_de.json")
HEADINGS = os.path.join(DATA, "headings_de.json")
COMMIT = "9c74deb"


def f(name: str) -> str:
    return os.path.join(FIG, name)


# ===========================================================================
# Vorspann
# ===========================================================================
def cover(r: Report) -> None:
    r.p("2.5D-Planar-MoM-Simulator für Mehrlagen-PCBs", "Title")
    r.p("Umsetzungsbericht: was gebaut ist, was gemessen ist und was noch offen ist",
        "Subtitle")
    r.p("", "Rule")
    r.p("Version 1.11", "CoverMeta")
    r.p("10. November 2026", "CoverMeta")
    r.p("Basis-Commit 9c74deb  ·  Repository: github.com/istra711/pcb-em-project (privat)",
        "CoverMeta")
    r.p("", "CoverMeta")
    r.p("448 Tests  ·  54 Testmodule  ·  14 Architekturentscheidungen  ·  "
        "8 Abnahme-Gates", "CoverMeta")
    r.p("", "Rule")
    r.p("Jede Zahl in diesem Bericht ist eine Messung, die ein Skript im Repository "
        "erzeugt, oder sie ist ausdrücklich als Vorschlag gekennzeichnet. Das "
        "Fehlerprotokoll bleibt erhalten: Behauptungen, die später widerlegt wurden, "
        "stehen mit der Messung, die sie widerlegt hat, in Abschnitt 11.2.", "Lead")
    r.start_main()


def control(r: Report) -> None:
    r.h1("", "Dokumentkontrolle")
    r.table(
        "Dokumentkontrolle.",
        ["Feld", "Wert"],
        [
            ["Titel", "2.5D-Planar-MoM-Simulator für Mehrlagen-PCBs — Umsetzungsbericht"],
            ["Version / Datum", "1.12 / 14. Dezember 2026"],
            ["Basis", "Commit 9c74deb auf `main` (privates Repository)"],
            ["Belegbasis", "`validation/acceptance.md` (Gates 0–7 und die aktuellen "
                           "Nachträge), ADRs 0001–0016 und die 448 Tests unter `tests/`"],
            ["Abbildungen", "erzeugt von `examples/report_figures.py de`; der Frequenzdurchlauf "
                            "von `examples/report_sweep.py`; alle Zahlen auf die Abnahmeakte "
                            "zurückführbar"],
            ["Neu bauen", "`python tools/build_report_de.py` (Anhang B)"],
            ["Status", "Gates 0–3 bestehen; Gates 4–7 teilweise (Gate 5: Linien-Coupon gegen "
                       "openEMS besteht, Via nur h/R >= 0.5; Gate 7: geschlossen am "
                       "14.12.2026, der Via-Übergang besteht 1-10 GHz mit ladungsneutralen "
                       "Anschlüssen, Abschnitt 19); Job-Schnittstelle, Coupon-Fluss, "
                       "adaptiver Sweep und CLI umgesetzt; offenes Ende gemessen"],
            ["Leserschaft", "die Ingenieurin, die die Arbeit fortsetzt, und die Prüferin, die "
                            "entscheiden muss, ob sie ihr glaubt"],
        ],
        [3.4, 13.2],
        "Aus dem Repository zusammengestellt; keine Zahl in dieser Tabelle ist geschätzt.")

    r.h2("", "Wie dieser Bericht zu lesen ist")
    r.p("Abschnitt 1 ist die ganze Geschichte auf zwei Seiten. Die Abschnitte 2–6 "
        "beschreiben die Maschine: Geometrie, Basis, Kerne, Assemblierung. Die Abschnitte "
        "7–10 sind die Messungen, in der Reihenfolge, in der sie entstanden sind: erst "
        "Leitungsparameter, dann vertikale Strukturen, dann das Tor, dann S-Parameter. "
        "Abschnitt 11 ist das Register — Gates, Tests und das Rücknahmeprotokoll. "
        "Abschnitt 12 nennt die Grenzen. Abschnitt 13 ist der Genauigkeitsplan: woher der "
        "verbleibende Fehler kommt und welche Schritte ihn beseitigen, jeweils mit Aufwand "
        "und Abbruchkriterium.")
    r.p("Eine Behauptung ohne Zahl ist eine Behauptung, der man nicht trauen sollte. Fast "
        "jeder Satz in den Abschnitten 7–10 trägt einen Messwert und den Ort, an dem er "
        "gemessen wurde; fehlt ein Wert, sagt der Satz das.")
    r.page_break()
    r.toc()
    r.page_break()


# ===========================================================================
# 1 Zusammenfassung
# ===========================================================================
def summary(r: Report) -> None:
    r.h1("1", "Zusammenfassung")

    r.p("Das Projekt ist ein Frequenzbereichs-MoM-Löser für die Klasse von PCB-Strukturen, "
        "die die Signalintegrität zwischen 1 und 40 GHz bestimmen: Mikrostreifen- und "
        "Triplate-Leitungen, Vias, Pads und die Lagenübergänge dazwischen. Es ist ein "
        "2.5D-Löser. Metall ist eine Menge von flächigen Schichten ohne Dicke und von "
        "vertikalen Zylindern; der dielektrische Stapel ist seitlich unendlich und innerhalb "
        "jeder Lage homogen. Das ist ein engeres Modell als ein volles 3D-Netz, und es ist "
        "das richtige für Platinen: das Metall ist planar, der Stapel ist geschichtet, und "
        "die gesuchte Größe ist eine Torantwort.")

    r.p("Die Arbeit wurde als acht aufeinander aufbauende Abnahme-Gates organisiert: eine "
        "Phase ist fertig, wenn ihr Gate besteht, nicht wenn der Code läuft. Die Gates 0–3 "
        "bestehen. Gate 4 ist teilweise: der schnelle Pfad reproduziert die dichte Matrix auf "
        "8e-16, und der Job-Pfad baut jetzt bei jeder Frequenz neu zusammen; der "
        "Vorkonditionierer ist aber schlechter als keiner, und das bleibt offen, statt passend "
        "eingestellt zu werden. Gate 5 ist teilweise: das Impedanz-Gate besteht bei 1.2 %, die "
        "Resonanz des offenen Stichs besteht jetzt bei -0.21 % über das Linien-Tor des Jobs "
        "(Abschnitt 13.17), und der reine Mikrostreifen-Coupon stimmt bei 1/2/5 GHz in Betrag "
        "und Phase mit openEMS überein (|dS11| <= 0.030, |dS21| <= 0.019 dB, |dphase| <= "
        "3.17 Grad). Die Via-Basis ist für h/R >= 0.5 gültig (2 %); feiner wird abgewiesen, "
        "und der Via-Übergang mit lokaler Masseöffnung ist weiterhin nicht darstellbar. Gate 6 "
        "ist teilweise: dielektrischer und Kupferverlust sind gemessen, die Abstrahlung ist "
        "bei 1 GHz geübt. Gate 7 ist geschlossen "
        "(1.12, Abschnitt 19): der Übergang Stripline-Via-Microstrip besteht gegen openEMS "
        "bei 1-10 GHz, sobald jedes Via ladungsneutral angeschlossen ist. Die Job-Datei "
        "(ADR 0013) und der Coupon-Fluss (Phasen 1–4) sind jetzt der Integrationspfad.")

    r.h2("1.1", "Stand auf einen Blick")
    r.table(
        "Die Abnahme-Gates. Ein offenes Gate bleibt in dieser Tabelle offen; nichts wird "
        "aufgerundet.",
        ["Gate", "Gegenstand", "Status", "Kernbeleg"],
        [
            ["0", "Verträge (Einheiten, Importe, Platzhalter)", "BESTANDEN",
             "23 Tests; Import < 1 s; durchgehend SI"],
            ["1", "Diskretisierung", "BESTANDEN",
             "Rasterfehler der Fläche 0.6 %; 0.4-Zellen-Bahn abgewiesen; Divergenz schließt "
             "auf 1e-14"],
            ["2", "Freiraum, volle Welle", "BESTANDEN",
             "Dipolresonanz 0.469 λ; R_r ≈ 73 Ω; dichte Reziprozität 1.4e-15"],
            ["3", "Geschichtete Green'sche Funktion", "BESTANDEN",
             "angepasster Stapel und Luft über PEC auf 1e-12; TM0-Pol auf 1e-6; TM-Schwanz "
             "in geschlossener Form"],
            ["4", "FFT-Beschleunigung", "TEILWEISE",
             "Matvec 8e-16, 12 ms bei 20k Unbekannten; Vorkonditionierer 116 → 236 "
             "Iterationen (schlechter)"],
            ["5", "Tore und S-Parameter", "TEILWEISE",
             "Z0 96.5 Ω gegen 95.4 (+1.2 %); offener Stich 0.99864 gegen 1.00073 GHz "
             "(-0.21 %, Linien-Tor des Jobs); Coupon-Zweitor gegen openEMS besteht (dS11 "
             "0.0299/0.0277/0.0299, dS21 -0.003/0.002/0.019 dB, dphase 0.62/1.23/3.17 Grad "
             "bei 1/2/5 GHz; 19.9-mm-Referenz); Via-Basis gültig für h/R >= 0.5 (2 %), "
             "feiner abgewiesen"],
            ["6", "Verlust und Abstrahlung", "TEILWEISE",
             "dielektrisch 0.303 gegen 0.319 Np/m (5 %); Kupfer mit verlustbehafteter Masse "
             "0.531 gegen 0.535 (0.7 %); Abstrahlung geübt, Freiraum-Dipol 71.6 Ω — nur 1 GHz"],
            ["7", "Glaubwürdigkeit Ende-zu-Ende", "TEILWEISE",
             "reiner Mikrostreifen gegen `ems_msl.csv` besteht (dS11 0.0299/0.0277/0.0299, "
             "dS21 -0.003/0.002/0.019 dB, dphase 0.62/1.23/3.17 Grad bei 1/2/5 GHz; "
             "19.9-mm-Referenz); Via-Übergang nicht darstellbar (lokale Masseöffnung)"],
        ],
        [1.2, 3.9, 2.2, 9.3],
        "Stand wie in validation/acceptance.md bei Commit 9c74deb (2026-11-10) festgehalten.")

    r.h2("1.2", "Die Zahl, auf die es ankommt")
    r.p("Der Leitungswellenwiderstand wird ohne Tor gemessen. `Z0 = sqrt(L'/C')`, wobei "
        "beide längenbezogenen Größen als **innere Steigungen zwischen zwei "
        "Streifenlängen** gewonnen werden, an einem abgeschlossenen Streifen, der von seiner "
        "eigenen homogenen Strommode getrieben wird. Bei acht Zellen pro Substrathöhe liest "
        "das Modell **96.5 Ω** gegen Hammerstads **95.4 Ω**: **+1.2 %**, innerhalb des "
        "2-%-Kriteriums. Bei zwei und vier Zellen pro Höhe liest es 98.6 Ω (+3.4 %), der "
        "Rest ist also Netzdiskretisierung und er verfeinert sich in die richtige Richtung. "
        "Die längenbezogenen Zahlen dahinter sind `L' = 0.5529 µH/m` gegen 0.5565 (−0.6 %) "
        "und `C' = 59.32 pF/m` gegen 61.13 (−2.9 %). Zwei Vorbehalte gehören zur Zahl: sie "
        "braucht das freie Querprofil (Abschnitt 7.5), und sie ist auf der 2/4-mm-Steigung "
        "gemessen, die um einen halben Punkt endbelastet ist — auf dem konvergierten "
        "4/8-mm-Paar liest dasselbe Modell 97.10 Ω (+1.77 %). Das Gate hat 0.23 Punkte "
        "Luft, nicht 0.8.")
    r.p("Das ist wichtiger, als es aussieht. Drei frühere Versuche, dieselbe Größe zu "
        "messen, ergaben erst einen Faktor 3.8, dann einen „Bias“ von 15–25 %, dann einen "
        "„systematischen Fehler“ von 3.4 %. Alle drei waren Fehler in der Referenz oder im "
        "Vergleich eines kurzen endlichen Streifens mit einer Formel für die unendliche "
        "Leitung. Die Methode, die schließlich funktionierte — den Streifen verlängern, bis "
        "die Zahl stehen bleibt, dann eine Steigung nehmen — ist jetzt die stehende Regel.")

    r.h2("1.3", "Die Zahl, die noch nicht bereit ist")
    r.p("Die S-Parameter einer über Via gespeisten Leitung werden berechnet und bestehen "
        "ihre strukturellen Prüfungen: Passivität 0.9998, Reziprozität 7e-9 über zwei "
        "unabhängige Lösungen, Steigung der Verzögerung 0.97–0.99 von `−β`, und eine "
        "Durchverbindung über eine Zelle liest `S21 = +0.96` mit dem richtigen Vorzeichen. "
        "Zitiert werden sie trotzdem nicht für die feinere Via-Anforderung: nseg = 32 ist "
        "`h/R` = 0.25, außerhalb der Tent-Basis und jetzt abgewiesen. Im gültigen Bereich "
        "stimmen nseg 4 / 8 / 12 (`h/R` 2.00 / 1.00 / 0.67) auf **0.6 %** in `|S11|` und "
        "0.15 Ω in `Im Zin` überein; nseg = 16 (`h/R` = 0.5) liegt bei 2.1 %. Der "
        "`n_z`-Effekt bei nseg = 8 ist 3 % (0.6 Ω). Abschnitt 9.4 hat die Tabelle.")
    r.p("Die Reaktanz ist kein offener Punkt mehr. Die gemessene Eingangsimpedanz "
        "**100.0 + 17.9j Ω** gehört zum Bauteil Via + 4-mm-Leitung + Via; `2 L_via = 3.56 Ω` "
        "und die Uniform-Mode-Induktivität der Leitung `L = 2.05 nH = 12.88 Ω` ergeben "
        "**16.44 Ω**, ein Rest von 1.42 Ω (8.6 %). Die frühere Behauptung, 14.3 Ω (2.3 nH) "
        "seien ein Einspeise-Überschuss, hat das Bauteil nur mit `2 L_via` verglichen und die "
        "Leitung als Torartefakt gezählt; sie ist zurückgezogen (Abschnitte 9.5 und 13.4).")
    r.p("Der Frill ist immer noch der beste der drei Einspeisungen — der Delta-Spalt driftet "
        "über dieselbe Verfeinerung um 30 %, der endliche elektrische Spalt um 39 % —, und er "
        "ist ein physikalisches Modell mit einem physikalischen Parameter (dem Antipad-Radius) "
        "statt einem numerischen. Die 22 %, die dieser Bericht einst Nichtkonvergenz nannte, "
        "sind der `h/R` = 0.25-Punkt, jetzt abgewiesen; der gültige Bereich stimmt auf "
        "0.6–2.1 % überein. Die Basis für `h/R` < 0.5 ist die verbleibende Modellfrage, und "
        "sie ist dasselbe Nahfeld-Konditionierungsproblem wie beim Multi-Eps-Via.")

    r.h2("1.4", "Die Disziplin, die diese Zahlen erzeugt hat")
    r.p("Elf handgeschriebene Referenzen waren falsch, während der Code richtig war: eine "
        "Mikrostreifen-Induktivität aus dem Grenzfall des breiten Streifens, eine "
        "Dünndraht-Impedanz in einer anderen Konvention, ein Quadratur-Orakel, das seine "
        "Gewichte zweimal halbierte, ein Test, der den Streifen auf die Massefläche legte, "
        "ein Radialindex, der ein gleichmäßiges Gitter annahm, und weitere. Jede wurde "
        "gefunden, indem dieselbe Größe ein zweites Mal gemessen wurde, nicht durch erneutes "
        "Lesen des Codes. Die Regel daraus ist die, die bleibt: **bevor man eine endliche "
        "Struktur mit einer Formel pro Längeneinheit vergleicht, zeige, dass die Größe in "
        "der Länge konvergiert ist; bevor man den Kern beschuldigt, prüfe die Tabelle an den "
        "Knoten.** Abschnitt 11.2 führt jede Rücknahme mit der Messung auf, die sie "
        "ausgelöst hat.")


# ===========================================================================
# 2 Geltungsbereich
# ===========================================================================
def scope(r: Report) -> None:
    r.h1("2", "Geltungsbereich, Strukturklasse und Abnahmephilosophie")

    r.h2("2.1", "Das Problem")
    r.p("Eine EM-Frage auf Platinenebene ist fast immer eine Torfrage: Wie sieht diese "
        "Leitung an ihren Enden aus, was macht dieses Via mit dem Rückstrompfad, wie viel "
        "des Signals kommt auf der anderen Seite des Übergangs an. Ein planarer 2.5D-Löser "
        "beantwortet sie, indem er Ströme auf dem Metall diskretisiert und eine "
        "Integralgleichung dafür löst. Die Green'sche Funktion des geschichteten Mediums — "
        "nicht ein Volumennetz — trägt den dielektrischen Stapel, die Unbekannten leben also "
        "nur dort, wo der Strom lebt.")
    r.figure(os.path.join(ROOT, "docs", "figures", "pcb-3d.png"),
             "Die Strukturklasse, auf die der Löser zielt, als Kontext gerendert: eine "
             "Leiterbahn über einer Fläche, ein Via durch das Substrat und die koaxartige "
             "Apertur, an der das Via die Massefläche trifft. Das Detail in diesem Rendering "
             "ist illustrativ — die Geometrie, die das Netz tatsächlich nutzt, steht in "
             "Abbildung 3 — und es ist älter als das Frill-Tor, das Via ist daher als "
             "einfacher Pfosten gezeichnet.", 16.4)

    r.h2("2.2", "Was modelliert wird")
    r.table(
        "Modellumfang. Jede Zeile ist eine Modellentscheidung mit einer Folge, kein Wunsch.",
        ["Punkt", "Behandlung", "Folge"],
        [
            ["Metall", "perfekter Leiter ohne Dicke, Manhattan-Kanten",
             "kein Kupferverlust, kein Skineffekt, keine Dickeninduktivität"],
            ["Dielektrikum", "seitlich unendlich, je Lage homogen, komplexes ε",
             "keine seitliche Inhomogenität, keine endliche Platinenkante"],
            ["Vias", "vertikale Zylinder mit Radius a, Strom auf der Oberfläche",
             "kein Pad, kein Annular Ring, keine Wandstärke der Durchkontaktierung"],
            ["Einspeisung", "magnetischer Frill einer Koax-Apertur (a, b); oder elektrischer "
                            "Spalt",
             "der Aperturradius ist ein echter Parameter; siehe Abschnitt 9"],
            ["Frequenz", "10 MHz – 40 GHz, exp(+jωt), geschichtete Green'sche Funktion",
             "kein Transientenfall, kein Gleichstrompfad"],
            ["Materialien", "μ_r = 1, isotrop",
             "keine magnetischen Substrate, keine anisotropen Laminate"],
        ],
        [2.6, 7.4, 6.6],
        "Annahmen A1–A6 in docs/planning-assumptions.md; die widerlegten sind dort ebenfalls "
        "aufgeführt.")

    r.h2("2.3", "Was bewusst außerhalb liegt")
    r.p("Zeitbereich und Transientenanalyse; Gleichstrom und Power Integrity unterhalb von "
        "10 MHz; Nicht-Manhattan-Geometrie (der Rasterer ist ein gleichmäßiges Gitter); "
        "Steckverbinder und Gehäuseübergänge; Abstrahlung von der Platinenkante; und alles, "
        "was ein Volumennetz braucht. Zwei davon sind nicht dauerhaft: Kupferdicke und "
        "dielektrischer Verlust sind billige Ergänzungen desselben Kerns und stehen in "
        "Abschnitt 13. Der Rest würde die Klasse des Lösers ändern.")

    r.h2("2.4", "Abnahmephilosophie")
    r.p("Jede Phase endet in einem Gate mit einer numerischen Schwelle, die vor der "
        "Implementierung niedergeschrieben wurde, und die Gates bauen aufeinander auf: eine "
        "spätere Phase darf eine frühere nicht brechen. Die Gates sind nicht alle gut "
        "gewählt, und das Protokoll sagt das. Zwei Planungsannahmen wurden durch die Arbeit "
        "selbst widerlegt: dass Phasen streng sequenziell ohne Nacharbeit sind (die Gates 2 "
        "und 3 brauchten beide Kriterienänderungen nach der Evidenz), und dass "
        "Gate-Kriterien vor der Implementierung geschrieben werden können und halten — das "
        "Mikrostreifen-Z0-Gate in seiner ursprünglichen Form brauchte ein Tor, das es nicht "
        "gab, und wurde zu Gate 5 verschoben, als die Messung ohne Tor erfunden war.")
    r.p("Das nützlichste Artefakt im Repository ist deshalb nicht der Code, sondern das "
        "Rücknahmeprotokoll: es hält fest, was geglaubt wurde, was gemessen wurde und was es "
        "ersetzt hat. Ein Bericht, der das verschwiege, wäre kürzer und weniger wert.")

# ===========================================================================
# 3 Architektur
# ===========================================================================
def architecture(r: Report) -> None:
    r.h1("3", "Architektur")

    r.p("Der Code ist eine Einbahnstraße mit einem Gate an jeder Nahtstelle. Die Geometrie "
        "erzeugt belegte Zellen; die Basis macht aus Zellen Unbekannte; die Green'sche "
        "Funktion macht aus Paaren von Unbekannten Matrixeinträge; die Assemblierung füllt "
        "die Blöcke; die Verschmelzung verbindet horizontale und vertikale Unbekannte; der "
        "Löser liefert Ströme; das Tor macht aus Strömen eine Impedanz oder einen "
        "Streuparameter. Nichts in der Kette weiß von einer „Platine“ — die Physik lebt im "
        "Kern und im Tor.")
    r.figure(f("fig01-pipeline.png"),
             "Die Modellkette. Jede Nahtstelle ist ein Gate: die Geometrie wird durch den "
             "Rasterfehler und die Dünnfilm-Abweisung geprüft, der Kern durch analytische "
             "Grenzfälle, die Assemblierung durch Reziprozität, das Tor durch Konvergenz "
             "unter Verfeinerung. Vorgeschlagene Erweiterungen (der FFT-Pfad für den "
             "Mischblock, der geschichtete Frill) treten an den in Abschnitt 13 markierten "
             "Nahtstellen ein.", 16.4)

    r.h2("3.1", "Module und Zuständigkeiten")
    r.table(
        "Modulkarte. Etwa 3,000 Zeilen Quelltext; die größte Einzeldatei ist die "
        "geschichtete Green'sche Funktion.",
        ["Modul", "Zuständigkeit", "Geprüft durch"],
        [
            ["`geometry.py`", "gleichmäßiges Gitter, Rasterer, Belegung, Dünnfilm-Abweisung",
             "test_geometry"],
            ["`basis.py`", "Dach- und Zeltfunktionen, Anschlussrampen, Divergenzabtastung",
             "test_geometry, test_via_port"],
            ["`greens/`", "Freiraum, PEC-Spiegel, N-Schicht-Kaskade, statisches Orakel",
             "test_phase2, test_phase3, test_phase6_kernel"],
            ["`assembly.py`", "dichte Galerkin-Füllung, Polar-Quadratur über den 1/R-Kern",
             "test_phase2, test_phase3"],
            ["`vertical.py`", "vertikale Zeltfunktionen mit freiem Peak, Selbstterme, "
                              "ρ-Tabellenzugriff",
             "test_vertical_selftest, test_rho_axis"],
            ["`mixed_assembly.py`", "Block horizontal↔vertikal (nur Skalar-/Ladungsterm)",
             "test_mixed_assembly"],
            ["`via_assembly.py`", "Blocksystem, Umskalierung auf Gesamtströme, "
                                  "Verschmelzung `T^H Z T`",
             "test_via_assembly, test_via_port"],
            ["`fft.py`, `solver.py`", "Toeplitz-FFT-Matvec, BiCGStab, dichter Rückfallpfad",
             "test_phase4"],
            ["`line.py`", "Hammerstad-Referenz, homogene Mode, innere Steigungen",
             "test_line, test_via_port"],
            ["`ports.py`, `sparams.py`", "Tor über die volle Breite, Delta-Spalt, Touchstone, "
                                         "Y→S",
             "test_phase5, test_via_sparams"],
            ["`frill.py`, `via_sparams.py`", "Feld der Koax-Apertur; der über Via gespeiste "
                                             "Zweitor",
             "test_frill, test_via_sparams"],
            ["`monopole.py`", "vertikale Dünndraht-Validierungsstruktur", "test_monopole"],
        ],
        [4.3, 8.3, 4.0],
        "Eine Zeile pro Datei oder zusammenhängendem Paar; die genannte Testdatei ist die, "
        "die fehlschlagen würde, wenn das Modul sich verschlechterte.")

    r.h2("3.2", "Konventionen, eingefroren")
    r.table(
        "Konventionen. Jede wurde einmal gewählt und dann nicht mehr verhandelt; die Zeile "
        "zur z-Achse ist die, die einen Tag gekostet hat.",
        ["Punkt", "Konvention"],
        [
            ["Einheiten", "durchgehend SI (m, Hz, V, A, H/m, F/m)"],
            ["Zeitabhängigkeit", "`exp(+jωt)`; eine Welle in +z ist `exp(−jkz)`"],
            ["z-Achse", "zeigt **nach unten**; `z = 0` ist die Oberkante von Lage 0 "
                        "(Streifenoberfläche, offen)"],
            ["Lagenreihenfolge", "`layers[0]` ist das oberste Dielektrikum"],
            ["Spiegel einer Quelle bei `z'`", "`2t − z'` für ein PEC bei `z = t` — **nicht** "
                                              "`z + z'`"],
            ["Verlust", "`ε = ε0 ε_r (1 − j tan δ)`"],
            ["Horizontale Unbekannte", "Oberflächenstromdichte, A/m"],
            ["Vertikale Unbekannte", "Linienstrom, A"],
            ["Verbindung beider", "`S = diag(cell … cell, 1 … 1)` skaliert auf Gesamtströme"],
            ["Rechte Seite", "`V · cell` für eine horizontale Zelle, `V` für ein vertikales "
                             "Segment"],
        ],
        [4.6, 12.0],
        "Konventionsblock der README und ADR 0002.")

    r.h2("3.3", "Die Konvention, die einen Tag gekostet hat")
    r.p("Ein Orakel für den Kreuzblock widersprach dem Modul um den Faktor zehn bei jedem "
        "Radius. Der Kern war richtig; der Test hatte den Streifen auf die Massefläche "
        "gelegt. In diesem Code läuft die Lage von `z = 0` an der Streifenoberfläche nach "
        "unten bis `z = t` am PEC, der Spiegel einer Quelle bei `z'` ist also `2t − z'`. Das "
        "übliche `z + z'` — richtig für eine Spiegelebene im Ursprung eines anderen "
        "Koordinatensystems — ist bei kleinen Radien um genau den Faktor zehn daneben, was "
        "exakt wie ein Tabellierungsfehler aussieht.")
    r.p("Es ist jetzt eine niedergeschriebene Konvention, und ein Test. Die allgemeine Lehre "
        "steht in Abschnitt 11.3: ein Faktor, der über alle Eingaben konstant ist, ist ein "
        "Koordinatenfehler, bis das Gegenteil bewiesen ist, und der billigste Beweis ist, "
        "denselben Kern an den Knoten auszuwerten statt über die Tabelle.")


# ===========================================================================
# 4 Diskretisierung
# ===========================================================================
def discretisation(r: Report) -> None:
    r.h1("4", "Diskretisierung")
    r.figure(f("fig02-geometry.png"),
             "Was tatsächlich vernetzt wird. (a) Eine dielektrische Platte: der Streifen "
             "belegt die Zellen bei `z = 0`, die Masse ist die Ebene bei `z = t`, und das Via "
             "ist ein Rohr mit Radius `a` durch die Platte. (b) Das Tor ist die ringförmige "
             "Apertur, an der das Via die Massefläche trifft; `b` ist der Antipad-Radius. Die "
             "Gitterlinien sind die Unbekannten, nicht die Zeichnung.", 16.4)

    r.h2("4.1", "Gitter und Rasterer")
    r.p("Geometrie wird als Rechtecke auf Lagen beschrieben und auf ein gleichmäßiges "
        "quadratisches Gitter gerastert. Eine Zelle ist Metall oder nicht; ein Rechteck, das "
        "dünner als 0.4 Zellen ist, wird abgewiesen statt stillschweigend eingerastet. Das "
        "Gate wird gemessen, nicht behauptet: zehn zufällige Rechtecke rastern auf **0.6 %** "
        "ihrer exakten Fläche genau, eine 0.4-Zellen-Bahn löst einen Fehler aus, und die "
        "Unbekanntenzahl des Enumerators stimmt exakt mit der Dachfunktions-Enumeration "
        "überein. Das gleichmäßige Gitter ist der Grund, warum der Operator Toeplitz und "
        "damit FFT-fähig ist; es ist auch der Grund, warum die Geometrie auf "
        "Manhattan-Kanten beschränkt bleibt.")

    r.h2("4.2", "Basis: Dachfunktionen, Zeltfunktionen und der Grund für beide")
    r.p("Ein horizontaler Strom ist eine Dachfunktion: ein Zelt der Höhe eins auf einer "
        "Zelle, getragen von den beiden Nachbarzellen entlang einer Achse, sodass der Strom "
        "über Zellgrenzen hinweg stetig ist. Seine Divergenz ist auf der Zelle unter dem "
        "Gipfel konstant und fällt auf den äußeren Zellen auf null — genau die Ladung, die "
        "das skalare Potential sieht. Ein vertikaler Strom ist ein Zelt entlang des Via: eine "
        "Hutfunktion, die an beiden Enden ihres Zwei-Segment-Trägers null ist.")
    r.p("Die Null an beiden Enden ist der Grund, warum ein Via neue Basisfunktionen "
        "brauchte. Ein gewöhnliches Zelt kann keinen Strom in die Massefläche tragen: am "
        "letzten Segment ist sein Wert null. Die Reparatur ist strukturell, nicht kosmetisch "
        "— ein `ZSegment`, dessen Gipfel überall liegen darf, auch auf der Anschlusskante, "
        "und eine **Anschlussrampe** für den Streifen, eine Unbekannte, deren Gipfel auf der "
        "Endkante des Streifens sitzt und deren Strom eine Zelle zurück in den Streifen "
        "abklingt.")
    r.figure(f("fig03-basis.png"),
             "Die drei Teile, die die Nahtstelle brauchte. (a) Eine Dachfunktion ist entlang "
             "des Streifens stetig, ihre Divergenz ist die Ladung. (b) Ein Zelt verschwindet "
             "an beiden Enden, kann also keinen Strom in die Masse liefern. (c) Eine "
             "Anschlussrampe hat ihren Gipfel **auf** der Kante; verschmilzt man die Rampe "
             "des Streifens mit der Rampe des Via, werden sie eine Unbekannte, und genau das "
             "entfernt die Streuladung, die die Nahtstelle wie einen Leerlauf aussehen ließ.",
             16.4)

    r.h2("4.3", "Einheiten und die Umskalierung, die Blöcke kompatibel macht")
    r.p("Eine horizontale Unbekannte ist eine Oberflächenstromdichte in A/m, eine vertikale "
        "ist ein Linienstrom in A. Sie lassen sich nicht in derselben Matrix addieren, "
        "solange sie nicht dieselbe Art von Ding sind. Die Assemblierung multipliziert "
        "deshalb jede horizontale Zeile und Spalte mit der Zellgröße — "
        "`S = diag(cell … cell, 1 … 1)` —, sodass die Unbekannten Gesamtströme werden und "
        "die rechte Seite überall eine Spannung ist. Das falsch zu machen erzeugt eine "
        "Matrix, die immer noch symmetrisch und immer noch lösbar ist, weshalb es geprüft "
        "und nicht angesehen werden muss: die Reziprozität von `Z` ist 1.3e-9, und die "
        "Verschmelzung trägt auf beiden Seiten gleichen Strom auf 1e-12.")

    r.h2("4.4", "Was die Basis nicht kann")
    r.bullets([
        "**Eine Zelle über die Breite.** Der Strom ist über einen Streifen gleichförmig, was "
        "eine Variationsschranke nach oben ist und kein Fehler: es liest 1–1.5 % zu hoch in "
        "der Induktivität und ist der richtige Energieminimierer für einen symmetrischen "
        "Streifen. Ein unsymmetrischer Querschnitt bräuchte die transversale Verfeinerung, "
        "die `line.py` bereits enthält.",
        "**Treppenkanten.** Eine diagonale Leiterbahn wird durch Zellen angenähert; der "
        "Rasterer berechnet das ehrlich (0.6 % Fläche), aber der Strompfad ist Manhattan.",
        "**Kein Volumen.** Es gibt keine Metalldicke, die innere Induktivität einer "
        "Leiterbahn fehlt also konstruktionsbedingt, nicht versehentlich.",
    ])


# ===========================================================================
# 5 Der Kern
# ===========================================================================
def kernel(r: Report) -> None:
    r.h1("5", "Green'sche Funktionen")
    r.p("Der Kern ist der Ort der Physik und der Ort, an dem der größte Teil des Debuggens "
        "stattfand. Zwei Potentiale werden gebraucht: ein Vektorpotential aus den "
        "horizontalen und vertikalen Strömen und ein Skalarpotential aus der Ladung. In einem "
        "geerdeten geschichteten Medium trägt die TM-Reflexion den Oberflächenwellenpol und "
        "die TE nicht, die Aufteilung ist also `GA ← TE` und `Gq ← TM`.")

    r.h2("5.1", "Freiraum und der Spiegel")
    r.p("Der Freiraumkern ist analytisch, abgesehen vom Sommerfeld-Integral, das das "
        "reflektierte Feld hinzufügt. Das erste Gate ist, dass der geschichtete Code exakt "
        "darauf zurückfällt: ein angepasster Stapel reproduziert `FreeSpaceGreen` besser als "
        "**1e-12**, und Luft über einem PEC reproduziert die analytische Spiegelfunktion auf "
        "**1e-16**. Der räumliche Kern stimmt mit dem analytischen Spiegel auf **3e-6** "
        "überein, was der Quadraturrest ist und kein Modellunterschied.")

    r.h2("5.2", "Die N-Schicht-Kaskade")
    r.p("`LayeredGreen.plane_admittances` baut einseitige Admittanzen an einer beliebigen "
        "Ebene innerhalb von Lage 0. Drei Eigenschaften werden geprüft, und sie sind es, die "
        "die Kaskade vertrauenswürdig machen: `Y_up` ist unabhängig von den Lagen darunter, "
        "`Y_dn` transportiert konsistent durch den Stapel, und eine PEC-Unterseite ergibt "
        "`|r| = 1`. Der TM0-Pol einer geerdeten Platte wird gegen die transzendente Wurzel "
        "besser als 1e-6 getroffen, eine 25-µm-Lage bleibt numerisch endlich, und eine Lage "
        "in zwei zu teilen ändert nichts auf 1e-10.")

    r.h2("5.3", "Quellen im Stapel")
    r.p("Ein Tor liegt bei `z = t`, nicht bei `z = 0`, der Kern muss also eine Quelle und "
        "einen Beobachter auf **verschiedenen** Ebenen verarbeiten. Das wurde viermal "
        "versucht. Die ersten drei scheiterten an ihren eigenen Gates, und die Fehlschläge "
        "sind festgehalten, weil der vierte nur im Kontrast glaubwürdig ist:")
    r.table(
        "Der Aufbau für eingebettete Quellen. Ein Aufbau bleibt nur erhalten, wenn er alle "
        "drei besteht; die drei Fehlschläge sind in ADR 0002 dokumentiert, und einer davon "
        "steht noch im Quellbaum mit einem Docstring, der sagt, dass er falsch ist.",
        ["Gate", "Versuch 1 (Quellenebene)", "Versuch 2 (Zwei-Punkt)", "Ausgeliefert "
                                                                      "(Vier-Spiegel)"],
        [
            ["Rückfall auf den Grenzflächenkern bei `z = z'`", "1e-12 bestanden",
             "1e-12 bestanden", "1e-15"],
            ["Spiegel-Orakel, homogene Platte über PEC", "1e-12 bestanden",
             "1e-12 bestanden", "1e-15"],
            ["Reziprozität `G(z,z') = G(z',z)`", "—", "**0.8 %, FEHLGESCHLAGEN**", "1e-15"],
        ],
        [7.0, 3.4, 3.4, 2.8],
        "ADR 0002; der fehlschlagende Aufbau ist `LayeredGreen._two_point`, und "
        "`spectral()` verweigert `z != z'` für die Pfade, die nie bestanden.")

    r.h2("5.4", "Auswertung des Sommerfeld-Integrals")
    r.p("Der direkte Weg kostet etwa 4,000 spektrale Auswertungen pro räumlichem Punkt, das "
        "sind Minuten für einen Fleck mit 12 Unbekannten. Der Produktionsweg ist eine "
        "Polar-Quadratur mit einer sin/cosh-Substitution in radialer Richtung. Diese "
        "Substitution ist nicht kosmetisch: ohne sie ist der evaneszente Schwanz "
        "unteraufgelöst und das Ergebnis ändert sich mit dem Abbruchbereich.")
    r.p("Der subtile Fehler ist der **TM-Schwanz**. Er klingt nur wie `1/k` ab, das "
        "Sommerfeld-Integral ist also bedingt konvergent: der Abbruchfehler oszilliert mit "
        "dem Bereich und schrumpft nicht, wenn das Gitter verfeinert wird. Gemessen bei "
        "`r = 1e-4 m`, abgeschnitten bei `k_max r = K` und verglichen mit `K = 320`:")
    r.table(
        "Abbruchfehler vor und nach dem analytischen Schwanzabschluss. Die Nichtmonotonie "
        "davor ist die Signatur bedingter Konvergenz, nicht eines Auflösungsproblems.",
        ["K", "40", "80", "160"],
        [
            ["Fehler vorher", "9.6 %", "0.7 %", "5.5 %"],
            ["Fehler nachher", "0.05 %", "0.47 %", "0.37 %"],
        ],
        [4.0, 4.2, 4.2, 4.2],
        "Eine geschlossene Form für den weggelassenen Schwanz, "
        "`∫_K^∞ J0(kr) dk = (1 − ∫_0^K J0)/r`, ausgewertet mit der Struve-Identität; eine "
        "Bereichsuntergrenze `s_max ≥ arccosh(50/(t k_z0))` war nötig, damit die Asymptotik "
        "bei großen Radien gültig ist.")
    r.p("Nach dem Abschluss stimmen der gebündelte und der Referenzpfad auf **GA 8e-9, "
        "Gq 0.37 %** überein. Die Orakel von Gate 3 sind davon unberührt, weil ihr "
        "`f_inf = 1` die Korrektur identisch null macht — eine unabhängige Prüfung, dass die "
        "Reparatur nichts überdeckt.")

    r.h2("5.5", "Tabellierung und zwei stille Fehler")
    r.p("Ein nahes Paar wertet die Green'sche Funktion an rund 30,000 Radien aus. Der "
        "Überschuss über den Freiraumterm ist glatt — nur der direkte "
        "`exp(−jk0 r) / (4π ε0 r)` ist singulär —, deshalb tabelliert `prepare()` den "
        "Überschuss einmal auf einem Radialgitter und die Assemblierung interpoliert. Das "
        "änderte ein Selbstpaar von 6.3 s auf **14 ms** und eine Assemblierung mit `N = 136` "
        "von mehr als 52 Minuten auf **108 s**.")
    r.p("Zwei Defekte mussten behoben werden, bevor die Tabelle vertrauenswürdig war, und "
        "beide waren still. `_pair_polar` setzt 1.0 m für Radius null ein und verwirft diese "
        "Einträge danach, sodass jede Bereichsprüfung auf `rho.max()` jeden Aufruf abwies "
        "und die Tabelle nie benutzt wurde; und die Tabelle deckte nur die Gitterdiagonale "
        "ab, Radien darüber fielen ohne Meldung auf den exakten Pfad zurück. Tabelle gegen "
        "exakten Pfad: **GA 5e-8, Gq 6.4e-4**.")

    r.h2("5.6", "Der vertikale Kern")
    r.p("Vertikale Ströme brauchen `GAzz` und `Gq` als Funktionen von `(ρ, z, z')`. Die "
        "spektrale Arbeit hängt nicht von ρ ab, dreizehn Radien kosten also dieselben 61 s "
        "wie einer — der Zusatzaufwand ist eine Matrixmultiplikation. Das Orakel ist der "
        "geschlossen-analytische statische Kern, konstruktionsbedingt exakt, dessen "
        "Vollwellenkorrektur bei einer Millimeterstruktur bei 100 MHz etwa 1e-3 beträgt. "
        "Gemessen: `GAzz` 0.1–0.6 % an jedem Knoten, schlechtester Wert 0.8 % an "
        "Mittelpunkten zwischen logarithmisch verteilten Knoten, `Gq` 0.1–0.5 % bis 2.4 mm.")
    r.p("`Gq` bei 12 mm liest 20 % relativ — aber es ist eine kleine Differenz zweier großer "
        "Zahlen (4.2 von 83) und trägt 1 % des Direktterms bei, das Gate ist also gegen die "
        "Skala des Direktterms geschrieben. Ein dritter stiller Fehler saß hier: der "
        "Radialindex wurde als `(ρ − ρ0)/dρ` berechnet, was ein gleichmäßiges Gitter "
        "annimmt. Mit logarithmisch verteilten Radien landete jeder Punkt nach dem zweiten "
        "auf der falschen Ebene, und die Tabelle sah 60 % falsch aus. Der Zugriff sucht das "
        "Gitter jetzt.")

    r.h2("5.7", "Der statische Kern als unabhängiges Orakel")
    r.p("Jeder geschichtete Pfad wird gegen einen geschlossen-analytischen statischen Kern "
        "geprüft, der keinen Code mit ihm teilt. Der entscheidende Test legt eine "
        "gleichförmige Ladung auf eine endliche Platte und integriert `Gq` direkt — ein "
        "endliches Integral, es ist also keine Näherung im Spiel:")
    r.table(
        "Die Frage nach der absoluten Impedanz, entschieden durch ein Integral, das sich "
        "exakt ausführen lässt.",
        ["Größe", "Wert", "Verhältnis"],
        [
            ["`h/ε0` (unendliche Platte)", "2.2588e8", "1.0000"],
            ["analytischer statischer Kern, endliche Platte", "1.5279e8", "0.6764"],
            ["**Löser-`Gq`, dasselbe Integral**", "**1.5279e8**", "**0.6764**"],
        ],
        [7.6, 4.6, 4.4],
        "Die 0.676 ist der Kanteneffekt einer endlichen Platte, kein Fehler. Diese Messung "
        "hat die Behauptung „Faktor 3.8“ zurückgenommen, die in Abschnitt 7.6 diskutiert "
        "wird.")


# ===========================================================================
# 6 Assemblierung
# ===========================================================================
def assembly(r: Report) -> None:
    r.h1("6", "Assemblierung und Lösung")

    r.h2("6.1", "Galerkin, mit einer Quadratur, die die Ecke respektiert")
    r.p("Die Matrix wird durch Galerkin-Testung mit Polar-Quadratur um jede Quellzelle "
        "gefüllt: eine Sektoraufteilung der 1/R-Singularität an der Ecke, eine radiale "
        "Gauss-Regel und eine Winkelregel. Das Konvergenz-Gate ist der Vergleich mit einer "
        "verfeinerten Regel bei 5 GHz, **2.6e-4** relativ. Das ist die einzige Frequenz, bei "
        "der die Voreinstellungen validiert sind; Annahme B4 im Planungsdokument ist genau "
        "deshalb offen, und Abschnitt 13.6 plant die Behebung.")

    r.h2("6.2", "Blöcke, und der Kreuzblock, der sich als reine Ladung erwies")
    r.p("Das System hat vier Blöcke: horizontal–horizontal, horizontal–vertikal, "
        "vertikal–horizontal und vertikal–vertikal. ADR 0003 wurde geschrieben, um den "
        "gemischten **Vektor**kern `GAzx` für die Ecke zu gewinnen, und er ist geschlossen, "
        "indem seine Prämisse zurückgenommen wird. Mit einer diagonalen Vektor-Dyade ist der "
        "Vektorbeitrag des Kreuzblocks `J_h·G^A·J_v = 0` für orthogonale Ströme. Die Ecke "
        "koppelt über **Ladung**, getragen von `Gq`, und die war bereits geprüft.")
    r.p("Die Vorzeichenfrage, die der ADR eine binäre Wahl nannte, entscheidet sich stattdessen "
        "durch eine Symmetrie: in einer homogenen Lage über einem PEC ist `r_TM = r_TE`, ein "
        "Differenzkern muss also verschwinden. Er tut es, auf 1.1e-17, und die nicht negierte "
        "Form ist die, die das leistet. `GAzx` bleibt im Code `NaN` als Stolperdraht: wenn "
        "etwas es je braucht, scheitert der Code laut, statt eine plausible Null "
        "zurückzugeben.")

    r.h2("6.3", "Die Verschmelzung")
    r.p("An einer Nahtstelle sind die Anschlussrampe des Streifens und die obere Rampe des "
        "Via dieselbe physikalische Unbekannte. `assemble_block` baut "
        "`[[Z_hh, Z_hv], [Z_vh, Z_vv]]`, skaliert sie auf Gesamtströme und verschmilzt die "
        "beiden Spalten mit `T^H Z T`. Das Gate ist, dass die Verschmelzung auf beiden Seiten "
        "gleichen Strom auf 1e-12 trägt und der Block reziprok auf 1.3e-9 bleibt. Ohne die "
        "Verschmelzung ist das System lösbar und falsch; mit ihr liest eine kurzgeschlossene "
        "Leitung `0.016 + j17.2 Ω`, wo sie klein und positiv sein sollte.")

    r.h2("6.4", "Aufwand")
    r.table(
        "Gemessener Aufwand. Der dichte Pfad ist die Referenz, der FFT-Pfad die "
        "Produktionshoffnung.",
        ["Vorgang", "Größe", "Zeit"],
        [
            ["eine Green'sche Funktion für ein nahes Paar (tabelliert)", "~30,000 Radien",
             "14 ms"],
            ["dichte Assemblierung, von Anfang bis Ende", "N = 136", "108 s"],
            ["ein FFT-Matvec", "~20,000 Unbekannte", "12 ms"],
            ["`Z0`-Messung (zwei Streifenlängen)", "zwei dichte Lösungen", "485 s"],
            ["Zweitor-Aufbau (Frill, nseg = 8)", "10 Zellen, 9 z-Lagen", "18 s"],
        ],
        [8.4, 4.6, 3.6],
        "Gemessen auf dem Entwicklungsrechner; der Z0-Fall ist der Grund, warum 20 Zellen pro "
        "Höhe heute außer Reichweite sind (Abschnitt 7.5).")

    r.h2("6.5", "Der FFT-Pfad und der Vorkonditionierer, der nicht da ist")
    r.p("Die Toeplitz-Struktur liefert einen FFT-Matvec, der mit der dichten Matrix auf "
        "**8e-16** übereinstimmt, mit Invarianz gegen zirkulantes Auffüllen auf 1e-12, und "
        "BiCGStab konvergiert auf 1e-4 in weniger als 300 Iterationen. Der Vorkonditionierer "
        "funktioniert nicht: ein 3×3-Nahfeldband macht die Konvergenz **schlechter**, 116 → "
        "236 Iterationen, weil die weitreichende 1/R-Kopplung nicht klein ist und das "
        "gebandete Inverse überkorrigiert. Ein zirkulanter Vorkonditionierer ist der "
        "Lehrbuchkandidat und das nächste, was zu versuchen ist. Das Gate bleibt offen.")

# ===========================================================================
# 7 Leitungsparameter
# ===========================================================================
def line_params(r: Report) -> None:
    r.h1("7", "Leitungsparameter: Z0 messen, ohne ein Tor")
    r.p("Die ersten vier Versuche, den Wellenwiderstand zu messen, scheiterten alle, und alle "
        "vier hatten dieselbe Form: eine Zahl wurde mit einer Formel verglichen, die auf die "
        "tatsächlich gelöste Struktur nicht zutraf. Der fünfte Versuch nahm das Tor ganz aus "
        "der Messung heraus.")

    r.h2("7.1", "Warum kein Tor")
    r.p("Ein Tor fügt seine eigene Reaktanz und eine Unsicherheit der Bezugsebene hinzu, und "
        "auf einer kurzen Leitung sind beide vergleichbar mit der Reaktanz der Leitung selbst: "
        "das Bauteil Via + 4-mm-Leitung + Via liest 17.9 Ω bei 1 GHz, davon 12.9 Ω für die "
        "Leitung. Jedes aus Torimpedanzen extrahierte Z0 müsste die Leitung aus derselben "
        "Messung herausrechnen. Die Alternative ist, die beiden längenbezogenen Größen aus den "
        "**eigenen quadratischen Formen** des Modells an einem abgeschlossenen Streifen zu "
        "lesen, wo das Tor nie auftritt.")

    r.h2("7.2", "Die beiden Moden")
    r.bullets([
        "**`L'`** — den Streifen mit einer homogenen Strommode treiben: Anschlussrampen auf "
        "beiden Endkanten, sodass die Mode divergenzfrei ist und `u^T Z u` rein magnetisch "
        "ist. Es muss kein Ladungsterm weggerechnet werden. Gemessener Ladungsrest: 1.7e-6.",
        "**`C'`** — mit einer homogenen Ladungsmode treiben: eine lineare Stromrampe, deren "
        "Divergenz auf jeder Zelle `1/length` ist. Dann ist `C = w² / (u^T P u)`.",
        "**Beide** werden als innere Steigungen zwischen **zwei Streifenlängen** gelesen, "
        "`(Q(2ℓ) − Q(ℓ)) / ℓ`, was die Endeffekte in erster Ordnung entfernt.",
    ])

    r.h2("7.3", "Der Endeffekt, und warum die Steigung die Messung ist")
    r.figure(f("fig05-lineparams.png"),
             "(a) Ein kurzer Streifen ist keine Leitung: die Gesamtinduktivität pro Länge "
             "steigt von 0.828 von Hammerstad bei 2 mm auf 1.007 bei 16 mm, weil die "
             "Gegeninduktivität am fernen Ende fehlt. (b) Die innere Steigung entfernt das: "
             "1.011 / 1.014 / 1.015 / 1.008 für `w/h` = 0.25 / 0.5 / 1 / 2. Ein paar Prozent "
             "**darüber** ist die richtige Seite — ein über die Breite gleichförmiger Strom "
             "ist eine Variationsschranke nach oben.", 16.4)
    r.p("Ein einzelner 2-mm-Streifen liest `L'` 17 % zu niedrig und `C'` 13 % zu hoch. Das "
        "ist kein Kernfehler; es ist das, was ein endlicher Streifen ist. Die Steigung "
        "zwischen 2 mm und 4 mm gewinnt bereits 1.011 zurück, und der Wert ist in `w/h` von "
        "0.25 bis 2 flach — so sieht eine konvergierte längenbezogene Größe aus. Die "
        "Testsuite fixiert die Falle, statt sie zu verstecken: "
        "`test_short_strip_reads_low` verlangt 0.70–0.90 der Steigung für einen Streifen von "
        "2.5h, und das hält.")

    r.h2("7.4", "Das Ergebnis")
    r.table(
        "Mikrostreifen bei `w/h = 0.5`, 100 MHz, 8 Zellen pro Substrathöhe. Hammerstad ist "
        "die Referenz für eine Leitung desselben Querschnitts; es ist eine quasistatische "
        "Formel, also eine Referenz für `L'`, `C'` und `Z0`, nicht für Abstrahlung.",
        ["Größe", "Modell", "Hammerstad", "Verhältnis"],
        [
            ["`L'`", "0.5529 µH/m", "0.5565 µH/m", "0.994"],
            ["`C'`", "59.32 pF/m", "61.13 pF/m", "0.971"],
            ["**`Z0`**", "**96.5 Ω**", "**95.4 Ω**", "**1.012**"],
            ["`ε_eff`", "2.948", "3.057", "0.964"],
            ["`ε_eff`, Spiegelkern (voll mit `ε_r` gefüllt)", "4.30", "4.4", "0.977"],
        ],
        [7.6, 3.6, 3.6, 2.4],
        "`tools/check_microstrip_z0.py`; die letzte Zeile ist der Kontrast, der beweist, dass "
        "das geschichtete `C'` die Luft/Dielektrikum-Grenzfläche sieht und nicht einen "
        "gefüllten Halbraum.")

    r.h2("7.5", "Es verfeinert sich ins Gate hinein")
    r.figure(f("fig04-z0.png"),
             "`Z0` gegen die Netzverfeinerung, mit der Hammerstad-Referenz und dem "
             "±2-%-Kriterium. Zwei und vier Zellen pro Höhe lesen beide 98.6 Ω (+3.4 %); acht "
             "lesen 96.5 Ω (+1.2 %). Der Rest ist Diskretisierung, und er fällt.", 12.6)
    r.p("Bei zwei und vier Zellen pro Substrathöhe ergibt dieselbe Messung 98.6 Ω (+3.4 %), "
        "bei acht 96.5 Ω (+1.2 %), innerhalb des 2-%-Kriteriums. Die 20 Zellen pro Höhe, die "
        "das Kriterium nominell annimmt, sind außer Reichweite: der 8-Zellen-Fall dauert "
        "bereits 485 s, und die dichte Assemblierung skaliert etwa quadratisch. Das ist ein "
        "Kostenproblem, kein Physikproblem, und dafür ist Abschnitt 13.5 da.")
    r.p("**Wo die Verfeinerung tatsächlich sitzt.** Nicht allein in der Zellgröße. Zwei und "
        "vier Zellen pro Höhe ergeben eine und zwei Reihen über den Streifen, und mit zwei "
        "Reihen hat das Querprofil keine Freiheit — die Kanten *sind* die einzigen Reihen, das "
        "gleichförmige Profil ist erzwungen. Ab drei Reihen kann sich die Ladung an den "
        "Kanten sammeln, und beide Größen bewegen sich: sechs Zellen lesen `L'` = 1.000, "
        "`C'` = 0.964 und **97.16 Ω (+1.8 %)**; acht lesen 0.994 / 0.971 / **96.54 Ω "
        "(+1.2 %)**. Derselbe Durchlauf mit festgehaltenem Profil liest 98.6 Ω bei allen vier "
        "Netzen. Das Gate wird also über die Querauflösung erreicht, und 20 Zellen pro Höhe "
        "würden 20 Reihen über einen 0.4-mm-Streifen nur kaufen, weil das Gitter "
        "gleichmäßig ist — ein teurer Weg dorthin.")
    r.p("Das hat eine Rücknahme und deren Widerruf gekostet, deshalb steht es hier. "
        "`tools/check_microstrip_z0.py` deklarierte `--variational` als `store_true`-Flag, ein "
        "Aufruf ohne Argumente maß also das *gleichförmige* Modell, während die Tabelle oben "
        "mit gesetztem Flag gemessen wurde. Ein erster Entwurf dieses Abschnitts hat die "
        "96.5-Ω-Zeile deshalb als nicht reproduzierbar zurückgenommen; sie reproduziert exakt "
        "(96.5389 Ω, `L'` 0.5529, `C'` 59.3248). Der CLI-Standard entspricht jetzt dem der "
        "Bibliothek, und `--uniform` reproduziert die verzerrte Zahl. Eine Messung ist nur "
        "zusammen mit den Flags reproduzierbar, die sie erzeugt haben.")

    r.h2("7.6", "Vier Rücknahmen in einer Zahl, und eine widerrufene")
    r.table(
        "Jede davon war eine echte Behauptung, niedergeschrieben, mit einer Zahl daran. Jede "
        "wurde widerlegt, indem dieselbe Größe anders gemessen wurde.",
        ["Behauptung", "Was die Messung zeigte", "Erledigt"],
        [
            ["„Ein systematischer Faktor 3.8 im Impedanzmaßstab“",
             "das Plattenintegral reproduziert den analytischen Kern auf vier Dezimalen; "
             "0.676 ist der Kanteneffekt der endlichen Platte", "zurückgenommen"],
            ["„`L'` ist etwa ein Fünftel von `µ0 h / w`“",
             "der Grenzfall des breiten Streifens als Referenz benutzt; 5× daneben bei "
             "`w/h = 0.5`", "zurückgenommen"],
            ["„Ein Bias von 15–25 % im horizontalen Vektorblock“",
             "Hammerstads `L'` für die unendliche Leitung mit einem Streifen von 2.5 "
             "Substrathöhen Länge verglichen; Verlängern entfernt den „Bias“",
             "zurückgenommen"],
            ["„Der grobe Bias ist das gleichförmige Stromprofil über die Breite“",
             "am 2026-10-30 erneut gemessen, mit freiem Profil: 1.4 % in `L'` und 1.5 % in "
             "`C'` bei `n_y` = 4, 1.5 Punkte auf `Z0`. Die Prüfung von 2026-10-28 lief bei "
             "`n_y` = 2, wo zwei Reihen die Kanten sind und das Profil keine Freiheit hat",
             "**Rücknahme widerrufen — die Behauptung war richtig**"],
        ],
        [5.4, 8.6, 2.6],
        "Die ersten drei sind die elfte, zehnte und neunte handgeschriebene Referenz, die "
        "falsch war, während der Code richtig war; die vierte Zeile ist das Gegenteil — eine "
        "richtige Behauptung, zurückgenommen durch eine Messung bei einem Netz, an dem der "
        "Effekt nicht auftreten konnte. Beide Richtungen sind derselbe Fehler: ein Vergleich, "
        "dessen Konfiguration nicht geprüft wurde. Abschnitt 11.3.")

    r.h2("7.7", "Was hier noch offen ist")
    r.p("`ε_eff` ist 3.6 % zu niedrig und `C'` 2.9 % zu niedrig, was zum um 1.2 % zu hohen "
        "`Z0` passt (`ε_eff ∝ L' C'`). Ein Teil davon ist die fehlende Metalldicke, ein Teil "
        "das Querprofil, welches die Basis noch nicht vollständig darstellen kann — es bewegt "
        "sich um 1.5 % zwischen gleichförmigem und freiem Profil bei vier Reihen, und der "
        "unabhängige Querschnitt sagt, dass danach noch 2.9 % fehlen. Das Gate berührt es "
        "nicht, weil es auf `Z0` geschrieben ist, aber die Verzögerung berührt es, und nach "
        "der Verzögerung wird eine Timing-Ingenieurin zuerst fragen.")


# ===========================================================================
# 8 Vertikale Strukturen
# ===========================================================================
def vertical_structures(r: Report) -> None:
    r.h1("8", "Vertikale Strukturen und die Streifen/Via-Nahtstelle")
    r.p("Bevor ein Tor existieren kann, muss ein Mikrostreifen seinen Strom an ein Via "
        "übergeben, und das Via muss ihn an die Masse übergeben. Die erste vertikale "
        "Struktur war kein Via, sondern ein Monopol, weil es dafür eine geschlossene Lösung "
        "gibt.")

    r.h2("8.1", "Ein Monopol über PEC, gegen eine geschlossene Form")
    r.table(
        "Zehn Zeltfunktionen auf einem Zylinder, 20 mm lang, Radius 0.1 mm, Masse 25 mm "
        "darunter, 100 MHz. Der analytische Wert ist die übliche Dünndraht-Monopolimpedanz; "
        "die Spalte Verhältnis bezieht sich darauf.",
        ["Pfad", "`|Z_in|`", "Verhältnis"],
        [
            ["geschichteter Sommerfeld-Kern", "5981.2 Ω", "0.973"],
            ["geschlossen-analytischer statischer Kern", "5946.2 Ω", "0.967"],
            ["`2π ε0 L / (ln(L/a) − 1)`", "6148.4 Ω", "1.000"],
        ],
        [7.6, 4.2, 3.6],
        "BESTANDEN: 2.7 % vom analytischen Wert, 0.6 % zwischen den beiden Kernen. Zwei "
        "Rücknahmen kamen aus dem ersten Versuch, beide in der Referenz statt im Löser.")
    r.p("Die erste Referenz benutzte `4π ε0 L / (ln(2L/a) − 1)`, eine andere Konvention, die "
        "um 1.7× kleiner ist — das war der größte Teil der „3×-Diskrepanz“. Der zweite "
        "Fehlschlag war die Quadratur: eine Gauss-Regel pro Segment kann einen Grat von "
        "0.1 mm Breite in einem 2-mm-Segment nicht auflösen, und das Ergebnis konvergierte "
        "nicht — es *fiel*, als die Regel verfeinert wurde: 23538, 15281, 10838, 7360. Die "
        "Unterteilung in Panels von etwa der Größe `a` konvergiert: 6115, 5981, 5974. Eine "
        "grobe Regel, die zufällig vernünftig aussieht, ist keine Konvergenz, und die "
        "Testsuite fixiert diesen Fehlschlag jetzt namentlich.")

    r.h2("8.2", "Die Nahtstelle als Leerlauf gelesen")
    r.p("Die erste Streifen/Via-Nahtstelle maß `−j46129 Ω` bei 10 MHz, wo eine "
        "kurzgeschlossene Leitung `+j0.04 Ω` sein muss. Sie wurde zurückverfolgt, nicht "
        "geraten, und die Evidenztabelle ist es wert, erhalten zu bleiben, weil jede Zeile "
        "einen anderen Verdächtigen ausschloss:")
    r.table(
        "Diagnose der Leerlauf-Nahtstelle. Die Zeile, die die Ursache identifizierte, ist die "
        "Verfeinerungszeile: eine vorgeschriebene Ladung divergiert mit schrumpfender Zelle, "
        "ein Stich nicht.",
        ["Beleg", "Lesart"],
        [
            ["jede Hälfte allein: geerdeter Pfosten reproduziert `jωL` von 1 MHz bis 10 GHz",
             "der Pfosten und die Verschmelzung waren in Ordnung"],
            ["alle Blockeigenwerte kapazitiv, kleinster `−j134 Ω`",
             "die Matrix hatte keine magnetische Mode"],
            ["`u_h^T Z_hh u_h = −j7033` für einen *gleichförmigen* Streifenstrom",
             "der horizontale Block lud einen Dipol"],
            ["Verfeinerung `−430 → −466 → −526 → −577 Ω` (Zelle 0.4 → 0.05 mm)",
             "eine **vorgeschriebene** Ladung, kein Stich"],
            ["statischer Kern reproduziert den Kurzschluss",
             "die Sommerfeld-Tabelle war nicht schuld"],
        ],
        [9.4, 7.2],
        "ADR 0006. Ursache: die mit dem Via verschmolzene Dachfunktion behält ihre fallende "
        "halbe Zelle, ein Einheits-Strom an der Nahtstelle deponiert dort also `1/cell` "
        "Divergenz, unabhängig von der Spannung.")
    r.figure(f("fig06-via.png"),
             "(a) Derselbe geerdete Pfosten mit zwei Kernen, 37 % auseinander: der statische "
             "Spiegelkern liest 1.43× des analytischen `jωL`, der geschichtete "
             "Sommerfeld-Kern 1.045×. Deshalb gibt es den geschichteten Pfad. (b) Der "
             "Fehlschlag der Nahtstelle und seine Heilung: die Reaktanz der Schleife "
             "divergiert mit schrumpfender Zelle ohne die Anschlussrampe und ist `+j17.2 Ω` "
             "mit ihr.", 16.4)
    r.p("Mit der Anschlussrampe liest dieselbe Schleife **0.016 + j17.2 Ω**. Die Ursache war, "
        "dass die verschmolzene Dachfunktion ihre fallende halbe Zelle behält, ein "
        "Einheits-Strom an der Nahtstelle also `1/cell` Divergenz deponiert, egal wie die "
        "Spannung ist. Diese Ladung liegt in Reihe zur Schleife und wächst mit schrumpfender "
        "Zelle. Zwei Hypothesen wurden gegen eine Vorhersage geprüft und zurückgenommen: dass "
        "der Stich wegkonvergiert (die Verfeinerung machte es schlimmer) und dass die "
        "Quadratur schuld ist (der Ladungsterm ist zwischen den Ordnungen 3 und 13 auf 1.6e-4 "
        "stabil, während das Reihensignal 1e-3 davon beträgt).")

    r.h2("8.3", "Das Via selbst")
    r.p("Ein geerdeter Pfosten gegen das analytische `jωL` eines Zylinders: der statische "
        "Spiegelkern liest **1.43×**, der geschichtete Kern **+4.5 %**. Beide liegen in ihren "
        "Gates (50 % und 25 %), und der Abstand zwischen ihnen ist der Grund, warum der "
        "geschichtete Pfad gebaut wurde, statt dem Spiegel zu trauen. Der geschichtete Wert "
        "ist der, der überall sonst in diesem Bericht verwendet wird.")
    r.p("Die Toreaktanz summiert sich dann aus unabhängigen Teilen: `X = 9.89 Ω` gemessen "
        "gegen `ω(2 L_via + L_strip) = 9.35 Ω`, eine Übereinstimmung von 5 %. Das ist ein "
        "starkes Ergebnis — es sagt, dass die Nahtstelle, das Via und die Leitung jeweils das "
        "beitragen, was sie sollen. Die frühere Lesart, die 14.3 Ω des Via-Zweitors seien ein "
        "Einspeise-Überschuss, ist zurückgezogen: sie hat die 4-mm-Leitung (2.05 nH) nicht "
        "mitgezählt (Abschnitt 9.5).")


# ===========================================================================
# 9 Das Tor
# ===========================================================================
def port(r: Report) -> None:
    r.h1("9", "Das Tor: Delta-Spalt, elektrischer Spalt, magnetischer Frill")
    r.p("Das Tor ist das Letzte zwischen dem Löser und einem zitierbaren S-Parameter, und es "
        "brauchte drei Modelle, bis eines konvergierte. Die Physik wird einmal ausgesprochen "
        "und hat sich nicht geändert: **ein Mikrostreifentor ist ein Strom, der durch das "
        "Substrat fließt** — der Streifen auf der einen Seite, die zugeordnete Masselage auf "
        "der anderen. Ein Tormodell, das keinen Strom durch das Substrat schickt, ist kein "
        "Tor, so bequem seine Matrix auch aussehen mag.")

    r.h2("9.1", "Modell eins: der Delta-Spalt")
    r.p("Eine 1-V-Quelle über eine Zelle am Via-Fuß. Es überträgt, es ist reziprok, und es "
        "ist auf eine Weise falsch, die nur die Verfeinerung zeigt: die äquivalente "
        "Querkapazität **wächst mit der Segmentierung ohne Grenze**: 0.52 → 2.94 pF, wenn `nseg` "
        "von 6 auf 16 geht, ein Faktor 5.7. Eine physikalische Kapazität konvergiert; diese "
        "läuft davon.")
    r.p("Das ist die Signatur einer zellokalisierten Quelle, deren Ladungssingularität dem "
        "Netz folgt — derselbe Defekt, der früher im Projekt `ModalPort` durchfallen ließ. "
        "Die Schlussfolgerung ist strukturell: der Fehler sitzt nicht im Via, nicht in der "
        "Nahtstelle und nicht in der Leitung, sondern in der Einspeisung. `|S11|` ist 10× "
        "dessen, was die Via-Induktivität allein vorhersagt.")

    r.h2("9.2", "Modell zwei: ein fester elektrischer Spalt, und die Vorhersage, die scheiterte")
    r.p("Die naheliegende Reparatur — die Anregung über einen **festen physikalischen** Spalt "
        "`h_g` verteilen, sodass nur das Netz verfeinert und nicht der Spalt — wurde versucht "
        "und funktioniert nicht. Sie halbiert den Überschuss und bleibt dann stehen:")
    r.table(
        "Der endliche Spalt. Er verbessert die Zahl und zerstört die Konvergenz: die Drift "
        "ist größer als die des Delta-Spalts, und die Antwort hängt von einem Parameter ab, "
        "der keine physikalische Bedeutung hat.",
        ["", "Delta-Spalt", "endlicher Spalt 0.2 mm"],
        [
            ["`|S11|` bei 1 GHz", "0.192", "**0.078**"],
            ["`C_eff`", "0.67 pF", "**0.26 pF**"],
            ["Drift, `nseg` 8 → 32", "×5.7 (6 → 16)", "**+19 %**"],
            ["Abhängigkeit von der Anregungsgeometrie", "Zellgröße",
             "**`h_g`: 136 % über 0.05–0.4 mm**"],
        ],
        [7.0, 4.6, 5.0],
        "Die Spaltkapazität ist selbst `≈ K/h_g` mit `K ≈ 0.07 pF mm`, das Ergebnis ist also "
        "eine Funktion eines beliebigen Modellparameters. `C_eff` = 0.893, 0.481, 0.358, "
        "0.229 pF für `h_g` = 0.05, 0.10, 0.20, 0.40 mm.")
    r.p("Die in der Abnahmeakte niedergeschriebene Vorhersage — dass ein Spalt fester Höhe die "
        "divergente Kapazität entfernt — ist **zurückgenommen**. Die Gründe sind jetzt "
        "gemessen: das eingeprägte Feld springt an der Spaltkante, und ein Sprung ist eine "
        "Ladungssingularität, die Kapazität wächst also weiter mit der Verfeinerung; und die "
        "Spalthöhe ist ein freier Parameter, von dem die Antwort linear abhängt. Gebraucht "
        "wird eine Quelle, die nichts lädt, nicht eine besser geformte.")

    r.h2("9.3", "Modell drei: der magnetische Frill")
    r.p("Eine echte Einspeisung ist ein Koax: Innenleiter mit Radius `a` (das Via), "
        "Außenleiter mit Radius `b` (das Antipad in der Massefläche) und ein TEM-Aperturfeld "
        "dazwischen. Der magnetische Frill ist dieses Aperturfeld als Quelle. Sein Axialfeld "
        "auf dem Via ist")
    r.code("E_z(z) = 1/(2 ln(b/a)) * [ exp(-jk R_a)/R_a - exp(-jk R_b)/R_b ]\n"
           "R_a = sqrt(a^2 + z^2)      R_b = sqrt(b^2 + z^2)")
    r.p("Die Formel wird nicht auf Treu und Glauben übernommen. Sie wird gegen eine direkte "
        "Quadratur des Ringes geprüft (**3.2e-14** relativ) und gegen ihren "
        "Fernfeldabfall, der wie `1/d³` gehen muss, weil sich die beiden Monopolterme in "
        "führender und nächster Ordnung wegheben. Beides hält.")
    r.figure(f("fig08-frill.png"),
             "(a) Die Apertur von oben: das Via mit Radius `a` in der Mitte, das Antipad mit "
             "Radius `b` und der azimutale magnetische Strom der TEM-Apertur. (b) Das "
             "Axialfeld, das sie dem Via aufprägt, pro Volt: glatt, und `1/d` nahe der "
             "Apertur, wenn die beiden Bilder auseinanderlaufen. (c) `|S11|` gegen den "
             "Antipad-Radius — die Abhängigkeit ist physikalisch und schwach, 0.089 bis 0.123 "
             "über einen Faktor fünf.", 16.4)

    r.h2("9.4", "Das Ergebnis, auf das es ankam: konvergiert in h/R, unter R/2 abgewiesen")
    r.table(
        "Das Frill-Tor bei 1 GHz, 10 Zellen, `b` = 0.3 mm, bei `n_z` = 41. Die 22 % sind der "
        "`h/R` = 0.25-Punkt; `h/R` >= 2/3 stimmt auf 0.6 % überein, `h/R` = 0.5 auf 2.1 %.",
        ["`nseg`", "`h/R`", "`|S11|`", "`Z_in` [Ω]", "Passivität"],
        [
            ["4", "2.00", "0.0943", "99.97 + 17.97j", "0.9996"],
            ["8", "1.00", "0.0939", "99.96 + 17.86j", "0.9995"],
            ["12", "0.67", "0.0937", "99.95 + 17.82j", "0.9992"],
            ["16", "0.50", "0.0959", "99.98 + 18.26j", "0.9986"],
            ["32", "0.25", "0.1144", "100.06 + 22.01j", "0.9963"],
        ],
        [2.2, 2.2, 3.0, 5.2, 3.0],
        "`tests/test_frill.py` prüft die Feldformel. `h/R` = 0.25 wird jetzt von `ZSegment` "
        "abgewiesen (siehe `docs/notes/via-port-convergence.md`).")
    r.figure(f("fig07-port.png"),
             "(a) Aus `Z_in` abgeleitete Querkapazität gegen die Via-Segmentierung. Der "
             "Delta-Spalt und der elektrische Spalt steigen beide; der Frill liegt bei "
             "−0.28 pF (induktiv), und die 22 % sind der `h/R` = 0.25-Punkt, keine "
             "physikalische Drift. (b) `|S11|` unter derselben Verfeinerung; die gestrichelte "
             "Linie ist, was die Via-Induktivität allein ergäbe.", 16.4)
    r.p("**Die Tabelle war nicht die Geschichte; die Basis ist es.** Bei `n_z` = 9 las der "
        "Durchlauf 8/16/32 0.0970 / 0.0979 / 0.1009 (4 %), und der Bericht nannte das "
        "Konvergenz; bei `n_z` = 41 liest er 0.0939 / 0.0959 / 0.1144 (22 %). Die fehlende "
        "Variable ist `h/R = (Höhe/nseg)/Radius`: nseg 4 / 8 / 12 (`h/R` 2.00 / 1.00 / 0.67) "
        "ergeben 0.09430 / 0.09391 / 0.09369, eine **0.6 %**-Spanne; nseg = 16 (`h/R` = 0.5) "
        "ergibt 0.09590 (2.1 %); nseg = 32 (`h/R` = 0.25) ergibt 0.11434 (19 %, Passivität "
        "0.9963). Die Tent-Ladungsdichte ist 1/h; unter `h/R` = 0.5 brechen die "
        "Nahfeld-Auslöschung und die Apertur-Ablesung. **Die Behauptung „der Frill konvergiert "
        "nicht unter nseg“ ist zurückgezogen**: er konvergiert im gültigen Bereich "
        "(`h/R` >= 0.5, 2 %), und die feinere Anforderung wird jetzt abgewiesen. Der "
        "`n_z`-Effekt bei `nseg` = 8 ist 3 % (0.6 Ω).")
    r.p("Ein Befund kam aus dem Konvergenztest und änderte die Implementierung. Der Torstrom "
        "wurde als `b^T x` gelesen, die reaktionskonsistente Projektion der Lösung auf die "
        "Quelle. Das ist nur dann der Koaxstrom, wenn der Frill das *exakte* Aperturfeld "
        "ist; mit der Homogenmedium-Näherung ist er es nicht, und die Fehlanpassung "
        "erscheint als etwa **10 nH Phantomreaktanz** (`|S11|` 0.31, `Im Z_in` 64.6 Ω). Den "
        "Strom des Via **an der Apertur** zu lesen ergibt stattdessen 0.094 und 17.9 Ω. Der "
        "Torstrom ist jetzt an der Apertur definiert, und die Definition ist geprüft.")

    r.h2("9.5", "Was noch falsch ist")
    r.p("Die Reaktanz gehört **nicht** dazu. Die gemessene Eingangsimpedanz "
        "`100.0 + 17.9j Ω` gehört zum Bauteil Via + 4-mm-Leitung + Via. Die Teile sind "
        "`2 L_via = 3.56 Ω` und die Uniform-Mode-Induktivität der Leitung "
        "`L = 2.05 nH = 12.88 Ω`, also `16.44 Ω`; der Rest ist 1.42 Ω (0.226 nH, 8.6 %), "
        "innerhalb desselben 15-%-Bandes wie das Kurzschluss-Gate. Die frühere Behauptung, "
        "die Einspeisung trage 14.3 Ω (2.3 nH), hat das Bauteil nur mit `2 L_via` (3.56 Ω) "
        "verglichen und die Leitung als Torartefakt gezählt; 12.9 + 1.4 = 14.3. Sie ist "
        "zurückgezogen.")
    r.p("Drei Kandidaten wurden geprüft und sind jetzt historisch: die Tastkopf-Induktivität "
        "(`tools/probe_reactance.py`, 0.235 nH, Faktor zehn zu klein), das Quellmedium "
        "(Quell-Permittivität 4.4 → 1.0 bewegt `Z_in` um 0.00 Ω) und eine Bezugsebene "
        "(die Aperturebene ist das Minimum der Familie). Keiner wird gebraucht: es gibt "
        "keine 2.3 nH zu erklären.")
    r.p("Im gültigen Bereich ist nichts offen: `h/R` >= 0.5 ist auf 2 % konvergiert (0.6 % "
        "bei `h/R` >= 2/3), und `h/R` = 0.25 wird von `ZSegment` abgewiesen (Abschnitt 9.4). "
        "Dort sind die S-Parameter zitierbar. Die verbleibende Modellfrage ist die Basis für "
        "`h/R` < 0.5, dasselbe Nahfeld-Konditionierungsproblem wie beim Multi-Eps-Via.")


# ===========================================================================
# 10 S-Parameter
# ===========================================================================
def sparams(r: Report) -> None:
    r.h2("9.6", "Port-Konstruktionsatlas: was heute nutzbar ist")

    r.p("Die Job-JSON ist die Produktionsgrenze. **Nur `line` und `via` sind "
        "Job-Tortypen**; die übrigen Konstruktionen sind Bibliotheks-, Mess- oder "
        "Legacy-Modelle und in einer Job-Datei oder der CLI nicht auswählbar. Die "
        "3D-Zeichnungen unten zeigen die exakte Konstruktion; der vollständige "
        "Atlas mit sieben Bildern steht in `docs/notes/ports-3d.md` und "
        "`docs/figures/ports3d/`.")

    r.table(
        "Tornutzung. „Job-JSON“ heißt: der Typ ist serialisiert und erreicht den "
        "Löser/Touchstone-Pfad. Die übrigen brauchen Python-API-Aufrufe.",
        ["Tortyp / Modell", "Job-JSON", "Einsatz im realen Projekt",
         "Status / Vorbehalt"],
        [
            ["`line`", "**ja**", "kanten-gespeiste planare Leitungen, Coupon, "
             "Hairpin; Tor an der x-Kante", "Produktion; durchgehendes Kupfer, ein "
             "Rank-one-`Z0` über das ganze Band"],
            ["`via`", "**ja**", "via-gespeiste/PIFA-/Sonden-Strukturen; Via an "
             "Kante oder innen", "Produktion; `h/R >= 0.5`, ein Dielektrikum, kein "
             "Antipad; konzentrierte Top-Element-Quelle; **keine Via-Längen-"
             "Kompensation**"],
            ["magnetischer Frill", "nein", "genaue Via-S-Parameter-Studien", "nur "
             "via_sparams-API; nicht das Job-`via`-Tor"],
            ["Via-Delta-Spalt", "nein", "Legacy-Regressionsgrenze", "`gap_m=0`; "
             "nicht konvergent"],
            ["Via-Elektrospalt", "nein", "Vergleich mit dem Frill", "`gap_m>0`; "
             "gescheitertes Modell, im Bericht belassen"],
            ["modal / volle Breite", "nein", "Leitungscharakterisierung; "
             "Zweitort-Referenz", "Mess-/Nachverarbeitungsmodell, kein Stecker"],
            ["horizontaler Delta-Spalt", "nein", "nur dünner Strahler", "Legacy; "
             "kann keine breite Leitung terminieren"],
            ["Thru-Kalibrierung", "nein", "nicht verfügbar", "Platzhalter"],
        ],
        [3.4, 1.8, 5.4, 5.8],
        "Nur `line` und `via` sind heute echte Job-Tore. Das Via gehört zum DUT: "
        "eine verschobene Referenzebene oder ein De-Embedding ändert die "
        "DUT-Grenze; ein Kompensationsschalter ist nicht implementiert.")

    r.figure(os.path.join(ROOT, "docs", "figures", "ports3d", "line-port-3d.png"),
             "Das Job-`line`-Tor: durchgehendes Kupfer an der Gebietskante, ein "
             "Rank-one-`Z0` über das Terminalband, 1-V-Thevenin-Quelle. Kein Spalt "
             "im Kupfer.", 15.4)

    r.figure(os.path.join(ROOT, "docs", "figures", "ports3d", "via-port-3d.png"),
             "Das Job-`via`-Tor: Via-Obenende am Kupfer verschweißt, Tor über das "
             "erste (oberste) Via-Element in Serie, Kette zum unteren PEC. Das ist "
             "nicht der magnetische Frill.", 15.4)

    r.figure(os.path.join(ROOT, "docs", "figures", "ports3d", "frill-port-3d.png"),
             "Die magnetische Frill-Quelle aus `via_sparams` (kein Job-JSON-Typ): "
             "Koax-Ring `a<rho<b` in der Masse, `M_phi=-V/(rho ln(b/a))`; das Via "
             "vom Aperturring zum Patch ist das DUT.", 15.4)

    r.p("Die PIFA-Demo ist der reale `via`-Einsatz: ein Speise-Via plus "
        "Nicht-Port-Kurzschluss-Vias (geerdetes Kupfer, keine Tore). Das 5-mm-"
        "Speise-Via gehört zur Antenne; die gemessene `Zin` ist 0.3–10 Ohm real "
        "mit +46 bis +62 Ohm induktiver Reaktanz, also nicht angepasst. Es gibt "
        "keine automatische Via-Längen-Entfernung in `run_job`; nutze die "
        "`via_sparams`-Portebene, ein De-Embedding einer bekannten Via/Fixture "
        "oder eine explizit verschobene Messreferenz.")

    r.h1("10", "S-Parameter")
    r.p("Jeder S-Parameter in diesem Abschnitt ist **über Via gespeist**: die beiden Tore sind "
        "die vertikalen Ströme durch das Substrat an jedem Streifenende. Das horizontale Endtor "
        "als *konzentrierte* Quelle funktioniert nicht — der Delta-Spalt schließt die Leitung "
        "kurz, und das Modal-Tor misst feste 34 fF an seiner eigenen Kante statt der Welle "
        "(Abschnitt 12) —, aber die modale *Zerlegung* des gelösten Stroms funktioniert, und mit "
        "einem Querabschluss hat eine reine Leitung jetzt ein gemessenes `Z0` und eine "
        "gemessene Reflexion und ein Zweitor, das mit der openEMS-Mikrostreifen-Referenz "
        "übereinstimmt (Abschnitt 13.8). Die unten zitierten S-Parameter sind weiterhin die "
        "über Via gespeisten.")
    r.p("**Warum das konzentrierte horizontale Tor scheitert, in vier Messungen.** Der "
        "Delta-Spalt schließt die Leitung kurz (`Z11` = 0.4 Ω, längenunabhängig); das Modal-Tor "
        "liest feste 34 fF an seiner eigenen Kante (4687, 4448 und 4316 Ω bei 1, 2 und 4 mm, wo "
        "ein offener Stich wie `1/L` fallen muss); die Stromsonde zwei und vier Zellen in die "
        "Leitung zu verschieben macht es schlechter (8801 und 10650 Ω); und der Stromabfall ist "
        "bei den Quadraturordnungen 3, 7 und 7-mit-mehr-Nahfeld identisch, also konvergiert. "
        "Alle vier sind derselbe Defekt: das Tor liest die lokale Ladung des Spalts, nicht die "
        "Welle der Leitung.")
    r.p("**Der Strom selbst ist eine Leitung.** Auf dem 32×4-Streifen ist das Profil nach dem "
        "Quellenbereich linear — 0.552, 0.461, 0.389, 0.317, 0.246, 0.174, 0.103 und 0.031 an "
        "den Ebenen 2, 6, 10, 14, 18, 22, 26 und 30 — und extrapoliert auf null bei 4.07 mm bei "
        "einem 4.0 mm langen Stich. Das ist der quasistatische offene Stich, `sin(β(L−x))`. "
        "Eine frühere Lesart dieses Projekts — „er fällt über vier Zellen von 1.00 auf 0.17, "
        "die Leitung wird also nicht dargestellt“ — hat den Quellenbereich gemessen und wird "
        "hiermit zurückgezogen.")
    r.p("**Die modale Zerlegung macht daraus eine Messeebene.** `mode_port.py` liest "
        "`I(x) = A e^(−γx) + B e^(+γx)` an zwei Ebenen und liefert `Γ = −(B/A) e^(2γx)` und "
        "`Z(x)` allein aus dem gelösten Strom — keine neue Assemblierung, kein neues Tor. Am "
        "offenen Stich bei 1 GHz, Ebenen 3 und `NX−4`:")
    r.table(
        "Das Offener-Stich-Gate der modalen Zerlegung. `|Γ| = 1` und `arg Γ = −2βL` sind "
        "Z0-frei; die Impedanzspalte nutzt `Z0 = 53.62 Ω` aus Hammerstad nur zum Vergleich.",
        ["L", "`|Γ|`", "`arg Γ`", "`−2βL`", "`|Z_in|`", "analytisch", "Verhältnis"],
        [
            ["1 mm", "1.0000", "−3.85°", "−4.04°", "1596", "1520", "1.05"],
            ["2 mm", "1.0000", "−7.91°", "−8.08°", "776", "759", "1.02"],
            ["4 mm", "1.0000", "−16.00°", "−16.16°", "381", "378", "1.01"],
        ],
        [2.0, 1.8, 1.8, 1.8, 1.8, 1.8, 1.6])
    r.p("`|Γ| = 1.0000` bei jeder Länge, die Phase liegt 0.2° an `−2βL`, und `|Z_in|` fällt wie "
        "`1/L` (doppeltlogarithmische Steigung −1.032). **PASS.** Das Tor hat also jetzt eine "
        "Bezugsebene, an der die Mode sauber ist — genau das, was die konzentrierten Tore nie "
        "hatten.")
    r.p("**Der Abschluss funktioniert, und er ist ein Querwiderstand.** Ein angepasster "
        "Mikrostreifen-Abschluss ist ein Widerstand gegen Masse, und die planare Basis kann "
        "keinen vertikalen Strom tragen; er wird deshalb aus der Via-Kette gebaut: ein vertikales "
        "Element, an die Endrampe des Streifens geschweißt, mit einem konzentrierten `R` auf der "
        "verschweißten Unbekannten (`BlockSystem.z` ist in physikalischen Strömen, `Z[w,w] += R` "
        "ist also exakt, ohne Zellfaktor). Das Gate enthält kein `Z0`: `R = 0` ist ein Kurzschluss, "
        "`R = ∞` die Leerlaufstelle, und das Minimum von `|Γ|` über `R` ist die Impedanz der "
        "Leitung selbst.")
    r.table(
        "Das Querabschluss-Gate auf einem einreihigen Streifen (0.125 mm auf 0.254 mm RO4350B), "
        "4 mm, 1 GHz, Via-Radius 0.04 mm. Kurzschluss und Leerlauf sind die Grenzen; das Minimum "
        "ist die Messung.",
        ["R / Ω", "`|Γ|`", "`arg Γ`"],
        [
            ["0 (Kurzschluss)", "1.0000", "+164.45° (soll +164.49°)"],
            ["100", "0.0381", "+168.54°"],
            ["108", "0.0030", "−97.27°"],
            ["1e6 (Leerlauf)", "0.9998", "−16.23° (soll −15.51°)"],
        ],
        [3.0, 2.2, 5.0])
    r.p("Das parabolische Minimum liegt bei `R = 107.95 Ω` gegen Hammerstads `103.89 Ω` — "
        "**+3.9 %**, und das ist die Netzabweichung, die dieses Projekt bereits gemessen hat "
        "(3.4 % bei zwei Zellen pro Substrathöhe, 1.2 % bei acht; dieser Lauf hat zwei), kein "
        "neuer Fehler. `|B/A|` ist bei jeder Probe gleich `|Γ|`: die eigene Konsistenzprüfung der "
        "Zerlegung.")
    r.p("**Was das ändert.** Eine reine Leitung hat jetzt einen angepassten Abschluss und ein "
        "`Z0`, das allein aus dem Reflexionsminimum messbar ist. Das aus diesen beiden "
        "Bausteinen gebaute Zweitor — Tor 1 treiben, Tor 2 abschließen — läuft gegen die "
        "openEMS-Mikrostreifen-Referenz in Abschnitt 13.8. Die Aussage vom Anfang dieses "
        "Abschnitts gilt aus einem anderen Grund weiter: die hier *zitierten* S-Parameter sind "
        "die über Via gespeisten.")
    r.p("**Der Abschluss macht auch die Resonanz messbar.** Ein verlustfreier offener Stich ist "
        "bei `βL = π/2` ein Kurzschluss, `|Z_in|` läuft also durch null — eine Prüfung von "
        "`β(f)` über das Band, die der Mikrostreifen-Vergleich nur als Steigung an drei Punkten "
        "geprüft hat. Wobbel 8–12 GHz auf dem 4-mm-Stich (`tools/check_stub_resonance.py`):")
    r.table(
        "Der offene Stich durch seine Viertelwellen-Resonanz. `|Γ| = 1` ist die "
        "Verlustfreiheits-Prüfung; das Minimum von `|Z_in|` ist die Messung.",
        ["f / GHz", "`βL`", "`|Γ|`", "`arg Γ`", "`|Z_in|` / Ω"],
        [
            ["8.0", "1.128", "1.0000", "−128.04°", "26.13"],
            ["9.0", "1.269", "1.0000", "−144.05°", "17.40"],
            ["10.0", "1.410", "0.9999", "−160.06°", "9.43"],
            ["10.5", "1.481", "0.9999", "−168.06°", "5.61"],
            ["11.0", "1.551", "0.9999", "−176.07°", "1.84"],
            ["11.5", "1.622", "0.9999", "+175.93°", "1.91"],
            ["12.0", "1.692", "0.9998", "+167.93°", "5.67"],
        ],
        [2.2, 1.8, 1.8, 2.2, 2.4])
    r.p("Das Minimum liegt bei **11.242 GHz** gegen das vorhergesagte `c/(4L√ε_eff) = "
        "11.139 GHz` (**+0.92 %**), und `|Γ| = 1` bei jeder Frequenz (min 0.9998 — das Modell "
        "ist verlustfrei). Bei 8 GHz liegt `|Z| = 26.13 Ω` innerhalb 2 % von "
        "`−jZ0 cot(βL) = −j25.6`.")

    r.h2("10.1", "Drei Konventionen, alle falsch, alle von einer Prüfung gefangen")
    r.table(
        "Die Y→S-Umrechnung. Jede Zeile wurde geglaubt, lieferte ein plausibel aussehendes "
        "Ergebnis und wurde durch eine strukturelle Eigenschaft widerlegt, nicht durch "
        "Argumente.",
        ["Konvention", "Warum sie geglaubt wurde", "Wie sie scheiterte"],
        [
            ["`z_to_s(inv(Y))`",
             "es ist der Lehrbuchweg von Y nach S",
             "die Tore liegen über den Streifen in Reihe, `Y` ist also singulär und es gibt "
             "keine Z-Matrix; `inv` einer fast singulären Matrix ergab ein beschränktes S mit "
             "einem π auf `S21`"],
            ["`(I − Z0Y)(I + Z0Y)^−1`",
             "gültig für jedes `Y`; die Algebra ergibt exakt `Zs/(2Z0+Zs)` und "
             "`2Z0/(2Z0+Zs)`",
             "hatte das π immer noch — die Formel war richtig und die Daten nicht"],
            ["rohes `Y`, `Y11 = Y12`",
             "das Zweitor war ohnehin reziprok",
             "ein Reihen-DUT verlangt `Y11 = −Y12`; die einzige Diagonaltransformation, die "
             "die Struktur wiederherstellt, ohne die Reziprozität zu brechen, ist "
             "`diag(1, −1)`"],
        ],
        [4.6, 6.2, 5.8],
        "Der Durchverbindungs-Grenzfall legt die Polarität fest: eine Zelle muss `S21 ≈ +1` "
        "lesen, und sie tut es (+0.96).")

    r.h2("10.2", "Die Messung")
    r.table(
        "Zweitor-Leitung bei 1 GHz mit dem Delta-Spalt-Tor (vor dem Frill). `|S11|` wächst "
        "nicht mit der Länge, die Steigung der Verzögerung konvergiert gegen −β, und die "
        "Passivität hält auf 2e-4.",
        ["`ncell`", "`L` / mm", "`|S11|`", "`|S21|`", "`arg S21`", "Passivität",
         "Steigung / −β"],
        [
            ["1", "0.4", "0.169", "0.986", "−0.232", "0.9998", "—"],
            ["5", "2.0", "0.159", "0.987", "−0.263", "0.9998", "0.83"],
            ["10", "4.0", "0.156", "0.988", "−0.334", "0.9998", "0.97"],
            ["25", "10.0", "0.139", "0.990", "−0.552", "0.9998", "0.99"],
        ],
        [1.8, 2.2, 2.2, 2.2, 2.4, 2.6, 3.2],
        "Reziprozität über zwei unabhängige Lösungen: 7e-9. Die Verzögerung wird als "
        "Steigung gelesen, nicht als absolute Phase: die Bezugsebene liegt an den Via-Füßen, "
        "bei 1 GHz bleibt also ein konstanter Versatz von −0.23 rad, der sich in der "
        "Differenz heraushebt.")
    r.p("Die Steigung ist erst ab etwa zehn Zellen aussagekräftig: auf einer kurzen Leitung "
        "dominiert die feste Via-Reaktanz die Phase, weshalb die 5-Zellen-Zeile 0.83 liest "
        "und nicht verwendet wird.")

    r.h2("10.3", "Der Frequenzdurchlauf, und warum hier nichts zitiert wird")
    r.figure(f("fig09-sparams.png"),
             "Gemessenes Zweitor mit dem Frill-Tor, 0.5–3 GHz, aus "
             "`examples/report_sweep.py`. (a) Die Transmission bleibt bei 1 GHz über 0.95. "
             "(b) Die Reflexion wächst mit der Frequenz, weil die verbleibende "
             "Einspeise-Reaktanz induktiv ist: bei 3 GHz dominiert sie und die Leitung sieht "
             "nicht mehr angepasst aus. Das ist der offene Punkt aus Abschnitt 9.5, "
             "gezeichnet statt beschrieben.", 16.4)
    r.p("Bei 1 GHz ist die Struktur glaubwürdig: `|S11|` = 0.094 und 0.262 für die 4-mm- und "
        "die 10-mm-Leitung, Passivität 0.9990–0.9998 und Reziprozität am Rauschniveau. Bei "
        "3 GHz reflektiert dieselbe 10-mm-Leitung 0.575 und überträgt 0.81. Das ist keine "
        "Leitung — es ist eine Leitung mit einem 2.3-nH-Induktor in der Einspeisung, und der "
        "Bericht sagt das, statt die 1-GHz-Zahl zu zitieren, als wäre sie die ganze "
        "Geschichte.")
    r.p("Wenn die Einspeise-Reaktanz abgetrennt ist (Abschnitt 13.2), werden die S-Parameter "
        "zitierbar, und die Resonanz des offenen Stichs — derzeit versperrt, weil der Löser "
        "keine Abschlüsse hat — wird mit derselben Entbettung erreichbar.")

# ===========================================================================
# 11 Validierungsregister
# ===========================================================================
def validation(r: Report) -> None:
    r.h1("11", "Validierungsregister")
    r.p("Ein Gate ist eine numerische Schwelle, die vor der Implementierung "
        "niedergeschrieben wurde und von einem Test geprüft wird, der fehlschlagen würde, "
        "wenn die Eigenschaft sich verschlechterte. Die 445-Test-Suite ist "
        "das Commit-Gate für jede Änderung an `src/`.")

    r.h2("11.1", "Die Tests")
    r.table(
        "Die 448 Tests, nach Modul (die ersten sechzehn Zeilen sind die früheren Module; die "
        "zwei Zeilen vor der Gruppe sind die Sweep- und CLI-Gates; die letzte Zeile fasst "
        "die übrigen 36 neueren zusammen). Laufzeit ist der dokumentierte Wert, wo er "
        "gemessen wurde; der Rest sind Millisekunden.",
        ["Testmodul", "Tests", "Was brechen würde", "Laufzeit"],
        [
            ["test_contracts", "23", "Einheiten, Import-Nebenwirkungen, Platzhalter", "schnell"],
            ["test_geometry", "24", "Rasterfläche, dünne Strukturen, Divergenzschluss",
             "schnell"],
            ["test_phase2", "9", "Freiraumkern, Dipol, Reziprozität", "schnell"],
            ["test_phase3", "9", "geschichteter Kern, Spiegelgrenzfall, TM0-Pol", "schnell"],
            ["test_phase4", "6", "FFT-Matvec, Auffüllen, Krylow (Vorkonditionierer offen)",
             "schnell"],
            ["test_phase5", "10", "Tor über volle Breite, Touchstone, Y→S", "schnell"],
            ["test_phase6_kernel", "24", "Ebenenadmittanzen, Transfer eingebetteter Quellen, "
             "verschachtelte Interface-Tabelle", "schnell"],
            ["test_line", "5", "`L'`, `C'`, innere Steigung, Endeffekt-Falle", "schnell"],
            ["test_via_assembly", "5", "vertikale Mehrelement-Assemblierung, ρ-Achse", "3.8 s"],
            ["test_rho_axis", "4", "ρ-Tabelleninterpolation, Mittelpunkte", "1.8 s"],
            ["test_vertical_selftest", "4", "Zelt-Selbstterme und Quadraturkonvergenz",
             "schnell"],
            ["test_mixed_assembly", "7", "Kreuzblock, TM/TE-Symmetrie, Quadraturordnung",
             "21 s"],
            ["test_via_port", "21", "Nahtstelle, Verschmelzung, Rampen, kurz/offen", "190 s"],
            ["test_via_sparams", "9", "Zweitor-Reziprozität, Passivität, Durchverbindung",
             "50 s"],
            ["test_monopole", "4", "vertikaler Dünndraht gegen die geschlossene Form",
             "schnell"],
            ["test_frill", "11", "Aperturfeld, Ringquadratur, Konvergenz", "8 s"],
            ["test_sweep", "6", "adaptives Sampling: glatt vs. dicht, Lorentz, Q-Wächter, "
             "Maximalpunkte, Validierung, Batch-Löser", "schnell"],
            ["test_cli", "10", "Check, Summary/Quiet, Frequenz-Override, z0/direct, "
             "Cache/Resume, Plot, Batch, Batch-Check, Version, Job-Adaptiv", "683 s"],
            ["36 neuere Module: Coupon, De-Embedding, Job, Apertur, Mehrschichtkern, "
             "Tore, Export, ...", "257", "die Arbeit 2026-11: Coupon-Fluss, Job-Vertrag, "
             "offenes Ende, Hairpin-Schritt 1, Apertur-/Mehrschicht-/Tor-Gates, Tempo, "
             "verschachtelte Kerntabelle, Innenlagen-Mehrfächen-FFT, oberflächliche "
             "Shunt-/Serien-R/L/C, Testplatine",
             "in der aktuellen Suite"],
        ],
        [4.5, 1.3, 8.6, 2.2],
        "Summe: 448 Tests in 54 Modulen. `python -m unittest discover -s tests` läuft die "
        "ganze Menge; die Einzelzeiten oben stammen aus der früheren "
        "Suite.")

    r.h2("11.2", "Das Rücknahmeprotokoll")
    r.p("Das ist die wichtigste Tabelle des Berichts. Jede Zeile war eine Überzeugung, die "
        "Arbeit geprägt hat, die Messung, die sie widerlegte, und das, was sie ersetzt hat. "
        "Das Projekt behandelt eine Rücknahme als Aktivposten: eine verschwiegene kostet die "
        "nächste Ingenieurin dieselbe Woche ein zweites Mal.")
    r.table(
        "Behauptungen, die durch Messung widerlegt wurden. „Erledigt“ beschreibt, was das "
        "Repository jetzt enthält, nicht was beabsichtigt war.",
        ["#", "Behauptung", "Messung, die sie widerlegte", "Erledigt"],
        [
            ["1", "Ein Delta-Spalt ist eine ausreichende Mikrostreifen-Einspeisung",
             "`|S21| ≈ 1e-8` auf einem Streifen mit 4 Zellen — eine Ein-Zellen-Quelle kann "
             "eine Leitungsmode nicht abschließen",
             "Kriterium von Gate 2 nach Gate 5 verschoben"],
            ["2", "Die Einspeisung über die volle Breite war falsch orientiert",
             "der Strom fließt über die vollen 11 mm, 1.50 → 0.12 A/m; ein offener 11-mm-Stich "
             "bei 2 GHz *ist* ein Kondensator (`|S11| = 1.000`, `|S21| = 0.012`)",
             "zurückgenommen"],
            ["3", "Der offene Stich konvergiert weg",
             "er ist ein kurzgeschlossener Stich von 2.5h, kein numerisches Artefakt",
             "zurückgenommen"],
            ["4", "Für den räumlichen Kern braucht man komplexe Bilder",
             "4,000 spektrale Auswertungen pro Punkt; der FFT-Pfad benutzt sie nie",
             "aus dem Umfang gestrichen"],
            ["5", "Der TM-Schwanz scheitert an Gleitkomma-Überlauf in `tan(k_z t)`",
             "die Groß-k-Grenzwerte sind exakt (1 und 1.62); der Schwanz ist `1/k`, das "
             "Integral also bedingt konvergent — der Fehler oszilliert 9.6 / 0.7 / 5.5 % mit "
             "dem Bereich",
             "geschlossene Form + Bereichsuntergrenze; 0.05–0.47 %"],
            ["6", "Ein systematischer Faktor 3.8 im Impedanzmaßstab",
             "das Plattenintegral reproduziert den analytischen Kern auf vier Dezimalen; "
             "0.676 ist der Kanteneffekt der endlichen Platte", "zurückgenommen"],
            ["7", "`L'` ist ein Fünftel von `µ0 h / w`",
             "Grenzfall des breiten Streifens als Referenz benutzt; 5× daneben bei "
             "`w/h = 0.5`", "zurückgenommen"],
            ["8", "Ein Bias von 15–25 % im horizontalen Vektorblock",
             "`L'` der unendlichen Leitung mit einem 2.5h-Streifen verglichen; Verlängern "
             "holt ihn zurück (0.828 → 1.007)", "zurückgenommen"],
            ["9", "Der grobe Bias ist der gleichförmige Strom über die Breite",
             "variationelle transversale Verfeinerung ändert die vierte Dezimale",
             "zurückgenommen"],
            ["10", "Ein fester elektrischer Spalt entfernt die divergente Kapazität",
             "`C_eff` driftet weiter +39 % von `nseg` 8 → 32 und hängt um 136 % von `h_g` ab",
             "durch den magnetischen Frill ersetzt"],
            ["11", "`b^T x` ist der Torstrom",
             "fügt ~10 nH Phantomreaktanz hinzu (`|S11|` 0.31, `Im Z_in` 64.6 Ω), weil der "
             "Frill nicht das exakte geschichtete Aperturfeld ist",
             "Aperturstrom"],
            ["12", "ADR 0003 braucht den gemischten Vektorkern `GAzx`",
             "mit einer diagonalen Dyade ist der Vektor-Kreuzterm null; die Ecke ist reine "
             "Ladung", "ADR durch Rücknahme seiner Prämisse geschlossen"],
            ["13", "Die Streuladung der Nahtstelle war Quadraturfehler",
             "der Ladungsterm ist zwischen Ordnung 3 und 13 auf 1.6e-4 stabil; die "
             "Verfeinerung machte es schlimmer (−430 → −577 Ω)", "Anschlussrampe"],
            ["15", "Die 96.5-Ω-Zeile ist nicht reproduzierbar (2026-10-30, erster Entwurf)",
             "sie ist es: 96.5389 Ω, `L'` 0.5529, `C'` 59.3248 mit dem variationellen Profil, "
             "das bei der Messung gesetzt war. Der CLI-Standard des Prüfskripts setzte das Flag "
             "jedoch *aus*, ein Aufruf ohne Argumente maß also ein anderes Modell",
             "Rücknahme widerrufen; der CLI-Standard entspricht jetzt der Bibliothek, "
             "`--uniform` reproduziert die alte Zahl"],
            ["14", "Der Nahfeld-Vorkonditionierer spart ≥ 2× Iterationen",
             "116 → 236 Iterationen; die weitreichende 1/R-Kopplung ist nicht klein",
             "Gate 4 bleibt offen"],
            ["16", "Ein fernes Tor liefert `S21 = +exp(-j beta L)` auf dem rohen Touchstone",
             "ein gerader 15-mm-Coupon las `-exp(-j beta L)`: +149.6 Grad bei 1 GHz "
             "statt -30.4 Grad; die Linienparameter des De-Embeddings sind "
             "vorzeicheninvariant",
             "Linientore am rechten Rand tragen Signum -1; rohes S21 -30.4 Grad; "
             "`test_job.test_far_line_port_uses_standard_s21_sign`; Coupon unverändert"],
        ],
        [0.8, 5.0, 7.3, 3.7],
        "Sechzehn Zeilen; die kleineren Defekte — ein doppelter Radiuseintrag, ein "
        "Radialindex, der ein gleichmäßiges Gitter annahm, ein Orakel, das seine "
        "z-Gewichte zweimal halbierte — stehen in den Abschnittsnotizen der Abnahmeakte.")

    r.h2("11.3", "Die Orakel-Regel")
    r.p("Elf handgeschriebene Referenzen waren falsch, während der Code richtig war. Sie "
        "waren nicht nachlässig; jede war eine Formel, die in einem Zusammenhang "
        "autoritativ aussah, in dem sie nicht galt — der Grenzfall des breiten Streifens für "
        "`L'`, eine unendliche Leitung für einen kurzen Streifen, eine Dünndrahtimpedanz in "
        "einer anderen Konvention, eine Quadraturregel über das falsche Intervall "
        "integriert. Die Regel daraus hat drei Teile:")
    r.numbered([
        "**Die Referenz ein zweites Mal berechnen**, bevor der Code geändert wird. Stimmen "
        "die beiden Wege überein, ist der Code der Verdächtige.",
        "**Die Tabelle an den Knoten prüfen.** Eine Tabelle, die gegen dieselbe Quadratur "
        "verglichen wird, die sie erzeugt hat, misst die Tabelle, nicht den Kern.",
        "**Die Einheiten des Vergleichs prüfen.** Ein Faktor, der über alle Eingaben konstant "
        "ist, ist ein Koordinaten- oder Konventionsfehler, bis das Gegenteil bewiesen ist.",
    ])
    r.p("Das Korollar daraus ist, dass ein Gate auf eine Art scheitern können muss, die "
        "*informativ* ist. Jedes Gate in diesem Repository druckt die gemessene Zahl neben "
        "die Schwelle, ein Fehlschlag sagt also, was falsch ist, nicht bloß dass etwas "
        "falsch ist.")


# ===========================================================================
# 12 Grenzen
# ===========================================================================
def limitations(r: Report) -> None:
    r.h1("12", "Bekannte Grenzen")
    r.table(
        "Bekannte Grenzen am 2026-11-07. Zeilen, die die spätere Arbeit geschlossen hat, "
        "sagen das; der frühere Stand bleibt im Protokoll, statt umgeschrieben zu werden.",
        ["Grenze", "Wirkung heute", "Plan"],
        [
            ["Metall ohne Dicke",
             "innere Induktivität und endliche Dicke fehlen; die Oberflächenimpedanz "
             "modelliert jetzt den Kupferverlust (Abschnitt 13.7)",
             "eine Schicht mit endlicher Dicke ist offen"],
            ["Gleichförmiger Strom über die Streifenbreite",
             "`L'` 1–1.5 % zu hoch (Variationsschranke); falsch für unsymmetrische Leitungen",
             "transversale Verfeinerung existiert in `line.py`, noch nicht in der "
             "2-D-Assemblierung"],
            ["Konzentrierte Elemente und ein angepasster Abschluss",
             "das konzentrierte Streifentor und das offene Ende existieren; diskrete R/L/C und "
             "eine angepasste Last fehlen; das Antipad des Via-Übergangs ist nicht darstellbar",
             "das Linientor ist das Tor der Wahl (Abschnitt 13.17); eine Widerstandsfolie "
             "bleibt der Plan für eine angepasste Last"],
            ["Mehrebenen und das Multi-Epsilon-Via",
             "die `(rho,z,z')`-Tabelle und der FFT-Operator sind umgesetzt; das "
             "Multi-Epsilon-Via ist zurückgestellt (ADR 0014)",
             "eine ladungsneutrale vertikale Basis (ADR 0014)"],
            ["Quadratur-Voreinstellungen nur bei 5 GHz validiert",
             "unbekannte Drift über 10 MHz – 40 GHz (B4)",
             "Frequenzdurchlauf des Konvergenztests (Abschnitt 13.6)"],
            ["TM/TE-Mischung für `ε_r > 1` nicht feldvalidiert",
             "FR-4-Ergebnisse sind plausibel, nicht zertifiziert (B6)",
             "`E_x`-Referenz im Halbraum gegen Fresnel-Koeffizienten (ADR 0003)"],
            ["Kein FFT-Pfad für die Mischblöcke",
             "8 Zellen/Höhe kosten 485 s; 20 sind unbezahlbar", "Abschnitt 13.5"],
            ["Der Via-Übergang mit lokaler Masseöffnung",
             "der reine Linien-Coupon ist gemessen; das Via/Antipad ist nicht darstellbar",
             "die Aperturbasis (ADR 0008); die Via-Hälfte von Gate 7 bleibt offen"],
            ["Keine externe Referenz für den Via-Übergang",
             "der reine Mikrostreifen besteht gegen `ems_msl.csv`; das Via hat keine Referenz",
             "Abschnitt 13.8 / 13.17"],
            ["Der volle Hairpin (U-Bogen und Speiseleitung)",
             "das gekoppelte Paar mit offenen Enden besteht bei 1 GHz; U-Bogen und "
             "Speisekopplung sind nicht validiert",
             "der nächste Hairpin-Schritt; eine bogenspezifische Referenz oder ein "
             "Energie-/Reziprozitäts-Gate"],
        ],
        [5.2, 7.0, 4.4],
        "Die Tabelle ist der aktuelle Stand; die Zeilen des 2026-10-31-Stands, die inzwischen "
        "geschlossen sind, sind durch das ersetzt, was sie geschlossen hat.")


# ===========================================================================
# 13 Der Genauigkeitsplan
# ===========================================================================
def plan(r: Report) -> None:
    r.h1("13", "Die Genauigkeit verbessern: ein geordneter Plan")
    r.p("Die Frage, die dieser Abschnitt beantwortet, ist die, die jeder Zahl oben folgt: das "
        "Modell ist nah dran und nicht nah genug — **was genau macht es besser?** Die Antwort "
        "ist nicht „ein feineres Netz“. Sie ist eine Folge von sechs Schritten, geordnet "
        "danach, was jeder freischaltet, jeder mit Aufwand, einem Gate und einem Kriterium, "
        "das sagt, wann der Schritt gescheitert ist.")

    r.h2("13.1", "Wo der Fehler sitzt")
    r.figure(f("fig10-error-budget.png"),
             "Das Fehlerbudget bei Commit 9d30b6c. (a) Quasistatische Größen gegen ihre "
             "Hammerstad-Referenzen: `ε_eff` 3.6 %, `C'` 2.9 %, Via-`L` 4.5 %, `L'` 1.4 %, "
             "`Z0` 1.2 %. (b) Das Torpanel ist zurückgezogen (Abschnitt 9.5): die Reaktanz "
             "ist die Leitung plus die Vias (16.44 Ω vorhergesagt, 17.86 Ω gemessen, 8.6 %); "
             "offen ist die Gültigkeit der Basis (`h/R` < 0.5), nicht die Reaktanz.", 16.4)
    r.p("Zwei Anmerkungen zum Lesen von (a). Der Balken für `L'` ist die **innere Steigung** "
        "bei `w/h = 0.5`, 1.014 von Hammerstad; der Wert für den endlichen Streifen in "
        "Abschnitt 7.4 liest 0.6 % *zu niedrig*, weil bei der gemessenen Länge ein "
        "Rest-Endeffekt mit umgekehrtem Vorzeichen überlebt. Beides sind Messungen, sie "
        "klammern den längenbezogenen Fehler ein, und welchen man zitiert, entscheidet die "
        "Richardson-Studie in Schritt 1. Zweitens sind die Balken nicht unabhängig: "
        "`Z0² = L'/C'`, die 1.2 % auf `Z0` sind also die Differenz zweier Fehler, die sich "
        "weitgehend aufheben, und kein eigener Verdienst.")
    r.p("Die Tor-Tafel ist die ehrliche Zusammenfassung der Projektlage. Alles, was der Löser "
        "kontrolliert — das Via, die Nahtstelle, die Leitung — summiert sich zu `X = 9.89 Ω` "
        "gegen `ω(2L_via + L_strip) = 9.35 Ω`, eine Übereinstimmung von 5 % zwischen "
        "unabhängigen Teilen. Die fehlenden 14.3 Ω sitzen in der Einspeisung, und eine "
        "Einspeisung ist etwas, das der Löser nicht modelliert: er modelliert ein Feld auf "
        "einer Apertur.")

    r.h2("13.2", "Drei Arten von Fehler, in der Reihenfolge ihrer Behebung")
    r.table(
        "Die Einteilung, die die Reihenfolge der Arbeit bestimmt. Ein Netz gegen eine falsche "
        "Referenz zu verfeinern konvergiert mit beeindruckender Präzision auf die falsche "
        "Antwort.",
        ["Art", "Signatur", "Beispiel aus diesem Projekt", "Behebung"],
        [
            ["Referenz", "ein konstanter Versatz, der jede Verfeinerung überlebt",
             "der Grenzfall `µ0 h / w` für `L'`; 5× daneben bei `w/h = 0.5`",
             "die Referenz ein zweites Mal berechnen"],
            ["Modell", "konvergiert, aber auf einen Wert, der einer vertrauenswürdigen "
                       "Referenz widerspricht",
             "Frill für ein homogenes Medium geschrieben; keine Kupferdicke",
             "die Physik ändern, dann neu konvergieren"],
            ["Diskretisierung", "die Antwort bewegt sich monoton mit der Netzverfeinerung",
             "`Z0` 98.6 → 96.5 Ω von 2 auf 8 Zellen/Höhe",
             "verfeinern oder den Löser beschleunigen, damit Verfeinerung bezahlbar wird"],
        ],
        [2.4, 4.7, 6.3, 3.2],
        "Elf Referenzfehler sind in Abschnitt 11.2 verzeichnet. Keiner davon wäre durch "
        "Netzverfeinerung gefunden worden.")
    r.p("Die Reihenfolge zählt. Ein Modellfehler lässt sich nicht messen, solange die "
        "Referenz falsch ist, weil es nichts gibt, wogegen man messen könnte. Ein "
        "Diskretisierungsfehler lässt sich nicht extrapolieren, solange ein Modellfehler "
        "vorhanden ist, weil die Grenze, auf die er extrapoliert, die falsche Grenze ist. Der "
        "Plan verbringt deshalb seine ersten zwei Wochen mit Referenzen und die nächsten drei "
        "mit dem Tor, bevor er das Netz anfasst.")

    r.h2("13.3", "Schritt 1 — die Referenzen zertifizieren (2 Wochen)")
    r.p("**1a. Die Tastkopf-Reaktanz — erledigt, und die Frage ist zurückgezogen.** Das Gate "
        "war, den Überschuss auf 20 % zu reproduzieren. `tools/probe_reactance.py` löst die "
        "Magnetostatik des Strompfades (Via plus radialer Rückstrom) auf einem geometrischen "
        "axisymmetrischen Gitter und liefert **0.235 nH**, 1.5 Ω bei 1 GHz, auf 1 % stabil "
        "über die Boxgröße. Die Tastkopf-Hypothese ist falsifiziert. Aber die 14.3 Ω waren "
        "die 2.05 nH der 4-mm-Leitung plus der Übergangsrest, kein Quellenüberschuss "
        "(Abschnitt 9.5); die Messung bleibt als negatives Ergebnis, nicht als Grund, das Tor "
        "zu ändern.")
    r.p("**1b. Die Steigung in der Länge konvergieren, und sagen, mit welchem Profil.** Die "
        "Richardson-Extrapolation wurde versucht und sie konvergiert auch — 98.61 / 97.16 / "
        "96.54 Ω bei 4 / 6 / 8 Zellen —, aber die Hälfte dieser Bewegung sind die Querreihen, "
        "nicht die Zellgröße (Abschnitt 7.5); der Fit extrapoliert also zwei Dinge gleichzeitig "
        "und ist nicht die Messung, auf die man sich stützt. Was noch nicht konvergiert ist, "
        "ist das **Längenpaar**: drei Paare bei einem Netz lesen 98.61 / 99.13 / 99.17 Ω für "
        "das gleichförmige Profil (die letzten beiden stimmen auf 0.03 % überein) und "
        "97.16 / 97.69 Ω für das variationelle bei 6 Zellen und 96.54 / 97.10 Ω bei 8, "
        "die 2/4-mm-Steigung des Gates ist also um einen halben Punkt endbelastet. **Gate: das dritte Paar stimmt mit dem zweiten auf "
        "0.3 % überein, und das konvergierte `Z0` liegt innerhalb 2 %.** Die unabhängige "
        "Prüfung existiert jetzt auch: `tools/cross_section_2d.py`, ein "
        "Finite-Differenzen-Querschnitt ohne gemeinsamen Code mit dem Löser, gibt `C'` = "
        "60.84–61.14 pF/m gegen 59.32 des Modells und 61.13 von Hammerstad — die restlichen "
        "2.9 % in `C'` sind also die des Modells, und die Referenz ist richtig. **Das ist das "
        "eigentliche 1c**: die Frage ist nicht mehr, ob Hammerstad falsch liegt, sondern wo "
        "das Modell 3 % verliert.")
    r.p("**1c. Eine zweite Implementierung.** Eine kanonische Struktur — ein "
        "Mikrostreifenquerschnitt — gelöst mit einem Verfahren, das keinen Code mit diesem "
        "teilt: ein 2-D-Finite-Elemente- oder Randelemente-Querschnitt, oder eine "
        "veröffentlichte geschlossene Form mit dokumentiertem Gültigkeitsbereich. **Gate: "
        "Übereinstimmung auf 1 % in `C'` bei `w/h = 0.5`.** Das ist der einzige Test, der "
        "einen Fehler fangen kann, den alle Gates des Repositories teilen, und er ist "
        "billig, weil die Struktur zwei Dimensionen hat.")
    r.p("Aufwand: zwei Wochen, eine davon für 1a. Nutzen: jede folgende Zahl wird entweder "
        "zertifiziert oder ausdrücklich verdächtig, und die Torfrage ist beantwortet, bevor "
        "weitere Arbeit ins Tor fließt.")

    r.h2("13.4", "Schritt 2 — das Tor fertigstellen (3 Wochen)")
    r.p("**2a. Der geschichtete Frill — zuerst gemessen, und eine Sackgasse.** Der Plan war, "
        "das homogene Aperturfeld durch das geschichtete zu ersetzen. "
        "`tools/check_frill_medium.py` misst die Größe dieser Tür, bevor sie gebaut wird: "
        "derselbe Stapel, dieselbe Geometrie, nur die *Quell*-Permittivität über eine Klammer "
        "variiert, die alles abdeckt, was eine Grenzflächenkorrektur erzeugen könnte "
        "(4.4 → 3.06 → 1.0). `Z_in` liest 99.96 + 17.86j für alle drei — eine Streuung von "
        "0.00 Ω. Das Frill-Feld ist bei 1 GHz über 0.1–1 mm quasistatisch, das Medium, in dem "
        "es ausgewertet wird, spielt also keine Rolle.")
    r.p("Dafür gibt es einen Grund, und er ist der nützliche Teil: der Frill ist ein "
        "**magnetischer** Stromring, dual zu einem vertikalen magnetischen Dipol, der **TE** "
        "abstrahlt. An einer dielektrischen Grenzfläche geht `r_TE → 0` für `k → 0`, während "
        "der TM-Koeffizient gegen `(ε1 − ε2)/(ε1 + ε2)` strebt. Ein rein dielektrischer "
        "Stapel ist für diese Quelle nahezu transparent — deshalb würde die geschichtete "
        "Fassung die Antwort um weniger als 0.01 Ω verschieben, und deshalb muss dieser "
        "Schritt nicht gebaut werden, um geschlossen zu sein.")
    r.p("**2b. Das Antipad in die Masse legen.** Heute ist der Frill eine Quelle auf einer "
        "durchgehenden Massefläche; eine echte Einspeisung hat ein Loch mit Radius `b`. "
        "Modelliere den Ring als fehlendes Metall und lass den Frill die Apertur treiben. "
        "**Gate: `|S11|` gegen `b` bleibt monoton, und der Verlauf trifft die gemessenen "
        "0.093 → 0.125 über `b` = 0.2 → 1.0 mm.** Das ist der Schritt, der das Antipad von "
        "einem Parameter der Quelle zu einem Merkmal der Geometrie macht.")
    r.p("**2c. Entbetten — erledigt, und es funktioniert nicht.** Eine Reiheninduktivität pro "
        "Tor war der naheliegende Kandidat, und `tools/deembed_port.py` prüft ihn sauber: S "
        "nach ABCD, das Reihenglied an beiden Toren entfernen, zurück nach S (an einem "
        "synthetischen Zweitor geprüft, wo ein 2.3-nH-Glied je Tor auf `|S11| = 3e-17` "
        "entfernt wird). Über 1–3 GHz wählt der Fit **L = 0 bei beiden Leitungslängen** — "
        "jedes Reihenglied macht die entbettete Reflexion schlechter. **Gate: nicht "
        "bestanden, und zwar in der informativen Richtung.** Ein Zweitor-Reihenglied kann den "
        "Überschuss nicht darstellen: er ist entweder über den Übergang verteilt oder sitzt in "
        "der Quelle, wohin die magnetostatische Schranke schon zeigte. Die verbleibende "
        "Schritt-2-Arbeit ist damit die Quelle, nicht der Abschluss.")
    r.p("Aufwand: drei Wochen. Nutzen: zitierbare S-Parameter zwischen 1 und 3 GHz, das Gate "
        "für den offenen Stich freigeschaltet und die Antipad-Abhängigkeit erklärt statt "
        "beobachtet.")

    r.h2("13.5", "Schritt 3 — 20 Zellen pro Höhe bezahlbar machen (5 Wochen)")
    r.p("Der größte einzelne verbleibende Diskretisierungsfehler ist das Netz. Acht Zellen "
        "pro Substrathöhe kosten 485 s für eine `Z0`-Messung; zwanzig Zellen sind etwa 6× "
        "die Unbekannten, und die dichte Assemblierung skaliert quadratisch, also grob 50 "
        "Minuten pro Lösung — und eine Messung braucht zwei Längen. Das ist die falsche Art "
        "von teuer: nicht unmöglich, aber langsam genug, dass niemand die Konvergenzstudie "
        "fahren wird, die das Modell rechtfertigen würde.")
    r.p("Der FFT-Pfad reproduziert den horizontalen Block bereits auf 8e-16 bei 12 ms pro "
        "Matvec. Die Misch- und Vertikalblöcke sind noch nicht darin, und der "
        "Vorkonditionierer ist schlechter als keiner. Die Arbeit ist: den Blöcken `hv`, `vh` "
        "und `vv` dieselbe Toeplitz-Struktur geben (sie sind Faltungen in der horizontalen "
        "Ebene bei festem `z` und `z'`), und das gebandete Nahfeld-Inverse durch einen "
        "zirkulanten Vorkonditionierer ersetzen, die Lehrbuchwahl für einen "
        "Toeplitz-Operator und das, wofür das gescheiterte Band einstand.")
    r.p("**Gate: Matvec des Gesamtsystems innerhalb von 2× des rein horizontalen Matvec; "
        "BiCGStab unter 300 Iterationen bei 20 Zellen pro Höhe; und das 20-Zellen-`Z0` "
        "innerhalb von 0.5 % der Richardson-Extrapolation aus Schritt 1b.** Die letzte "
        "Klausel ist wichtig: sie zwingt den schnellen Pfad, sich gegen den langsamen an "
        "einer Größe zu beweisen, die bereits eine Referenz hat.")
    r.p("Aufwand: fünf Wochen; das ist das höchste technische Risiko im Plan, weil ein "
        "Vorkonditionierer, der nicht funktioniert, bereits einmal gebaut wurde. Nutzen: er "
        "entfernt den dominierenden Fehlerterm und macht einen Design-Durchlauf möglich.")

    r.h2("13.6", "Schritt 4 — die Kernauflösung klären (1 Woche)")
    r.p("Die Via-Induktivität liegt 4.5 % über dem analytischen Wert, der statische "
        "Spiegelkern 43 %. Der Unterschied zwischen den beiden Kernen ist echte Physik, aber "
        "ein Teil der 4.5 % ist Tabellenauflösung, und dieser Teil ist jetzt gemessen statt "
        "vermutet. `tools/check_nz_resolution.py` fährt das Frill-Tor bei `n_z` = 9, 13, 21 "
        "und 41: der Wirkwiderstand ist auf 0.15 % stabil, aber die **Reaktanz bewegt sich um "
        "3.5 %** (18.50 → 17.86 Ω) und `|S11|` um 3.2 %, monoton. **Gate: auf 1 % stabil — "
        "NICHT BESTANDEN.** `n_z` zu erhöhen kostet 61 s bei 41 Ebenen, also sollte es erhöht "
        "werden, bevor das Tor weiter kalibriert wird; sonst absorbiert der Torfit ein "
        "Tabellenartefakt und berichtet es als Physik. Der radiale Abstand ist die nächste "
        "Achse.")
    r.p("Dieselbe Woche fährt den Konvergenztest der Quadraturordnung bei 0.5 und 10 GHz, "
        "nicht nur bei 5 GHz, damit Annahme B4 — die Voreinstellungen sind bei nur einer "
        "Frequenz validiert — geschlossen statt weitergeschleppt wird.")
    r.p("Diese Woche sollte auch ADR 0005 schließen, der noch offen ist: ein vertikales "
        "Stromelement hat bei `ρ = 0` keinen Selbstterm, der Via-Radius ist also ein "
        "Parameter der Basis und nicht der Geometrie. Entweder wird der Selbstterm für einen "
        "endlichen Radius hergeleitet (der Zylindergrenzfall) oder der Radius wird als "
        "Modellparameter mit dokumentiertem Bereich erklärt. **Gate: die Via-Induktivität "
        "ändert sich um weniger als 2 % für `a` = 0.1 → 0.2 mm bei festem `b`.**")
    r.p("Aufwand: eine Woche. Nutzen: die 4.5 % sind entweder erklärt oder reduziert, und der "
        "vertikale Kern ist nicht mehr der am wenigsten verstandene Teil des Codes.")

    r.h2("13.7", "Schritt 5 — die fehlende Physik ergänzen (3 Wochen)")
    r.p("Drei Auslassungen sind billig zu beheben und jede hat eine Referenz: "
        "**Kupferdicke** über eine Oberflächenimpedanz-Schicht (die innere Induktivität einer "
        "35-µm-Bahn beträgt bei 1 GHz ein paar Prozent von `L'` und wächst wie `√f`); "
        "**dielektrischer Verlust**, im Kern bereits als `ε(1 − j tan δ)` enthalten, aber nie "
        "gegen die Hammerstad-Dämpfungsformel geprüft; und das **Via-Pad samt Annular Ring**, "
        "das die Einspeisekapazität direkt ändert und deshalb Teil des Tors ist, kein "
        "kosmetisches Detail.")
    r.p("**Gate: Dämpfung innerhalb 10 % der geschlossenen Form bei 1–10 GHz; die "
        "Dickenkorrektur verschiebt `L'` in der Richtung und um den Betrag, den die "
        "Oberflächenimpedanz vorhersagt; das Pad ändert `C_eff` monoton mit dem "
        "Paddurchmesser.** Beachte, was *nicht* in diesem Schritt steckt: Abstrahlung, "
        "Platinenkanten und Steckverbinder. Die ändern die Klasse des Lösers und liegen "
        "außerhalb.")
    r.p("**Kupfer ist jetzt ergänzt, und die Masse ist die ehrliche Lücke.** `conductor.py` "
        "legt eine Oberflächenimpedanz `Z_s = (1+j)R_s` auf den Streifen, als dieselbe lokale "
        "Überlappung wie beim Widerstandsblatt, komplex und über die ganze Leitung, "
        "durchgereicht über `assemble_dense → assemble_block → via_line_two_port`. Bei 1 GHz, "
        "`R_s = 8.25 mΩ/sq`, `tan δ = 0.02`:")
    r.table(
        "Kupferverlust gegen `α_d + α_c`, `α_c = R_s/(Z0 w) = 0.2162` Np/m. Die Zeile "
        "„nur Streifen“ ist das, was das Modell rechnet; die verdoppelte Zeile ist eine obere "
        "Schranke, keine Messung.",
        ["Massefaktor", "`α_total`", "soll", "Verhältnis"],
        [
            ["1 (nur Streifen)", "0.5148", "0.5353", "**0.962**"],
            ["2 (Streifen + Masse)", "0.7248", "0.5353", "1.354"],
        ],
        [3.4, 2.4, 2.0, 2.0])
    r.p("Der Fall „nur Streifen“ besteht das 10-%-Gate. Die verdoppelte Variante überschießt um "
        "35 %, weil der Masse-Rückstrom sich ausbreitet und nicht gleich dem Streifenstrom ist; "
        "das Blatt zu verdoppeln ist also falsch. Die Masse ist im geschichteten Kern ein "
        "**PEC**, ihre Dissipation fehlt also ganz — und die Behebung ist kein zweites Blatt, "
        "sondern eine Impedanzrandbedingung im Kern.")
    r.p("**Diese Randbedingung gibt es jetzt.** `LayeredGreen(bottom=\"impedance\", "
        "bottom_z_s=Z_s)` setzt die spektrale Admittanz an der unteren Wand auf `1/Z_s` für "
        "beide Polarisationen (die TM- und TE-Wellenimpedanz sind beide `Z`), die "
        "Stapelrekursion bleibt also unverändert. Ihre Grenzen sind getestet: `Z_s → 0` ergibt "
        "`r = −1` (PEC), `Z_s → ∞` ergibt `r = +1` (**PMC** — eine magnetische Wand, nicht die "
        "abstrahlende Öffnung; die erste Fassung dieses Tests nahm das Gegenteil an und ist als "
        "Korrektur festgehalten), und bei senkrechtem Einfall reproduziert sie Fresnel "
        "`(Z_s − η)/(Z_s + η)` auf 1e-12. Mit der Masse im Kern:")
    r.table(
        "Die Dämpfung mit dem Eigenverlust der Masse in der Green-Funktion. 1 GHz, "
        "`tan δ = 0.02`, `R_s = 8.250 mΩ/sq`.",
        ["Modell", "`α_total`", "soll", "Verhältnis"],
        [
            ["PEC-Masse, nur Streifenblatt", "0.5148", "0.5353", "0.962"],
            ["Impedanzmasse + Streifenblatt", "**0.5313**", "0.5353", "**0.993**"],
        ],
        [4.4, 2.2, 1.8, 1.8])
    r.p("`α_c` gemessen 0.2122 gegen die geschlossene Form 0.2162 (Verhältnis 0.981), und der "
        "Anteil der Masse ist 0.0165 Np/m — 8.4 % des Streifenanteils, die richtige "
        "Größenordnung für `h = 0.8 mm` gegen `w = 0.4 mm`, wo der Masse-Rückstrom über etwa "
        "`w + 2h` verteilt ist. **PASS**, und der Vorbehalt „untere Schranke“ ist weg.")
    r.p("**Die Abstrahlung wurde als nicht modelliert beschrieben, und das war ungenau.** Die "
        "offene obere Randbedingung *ist* eine Abstrahlbedingung — das Sommerfeld-Integral trägt "
        "den Verzweigungsschnitt. `tools/check_radiation.py` misst sie mit dem "
        "Horizontal-Dipol, den Gate 2 bereits verankert hat: Freiraum ergibt `R = 71.6 Ω` bei "
        "0.469 λ (die 73 Ω eines dünnen Halbwellendipols); auf 0.254 mm RO4350B verkürzt sich "
        "die Resonanz auf 0.286 λ, die dielektrische Last; und `R` fällt auf 0.0145 Ω, weil der "
        "Dipol `h/λ = 1/236` über der Masse sitzt und das Bild ihn um `~(2πh/λ)² = 7.1e-4` "
        "unterdrücken muss (gemessenes Verhältnis 2.0e-4, gleiche Größenordnung). Der "
        "Abstrahlpfad ist also geübt und der Bildsatz reproduziert. Abstrahlung einer Struktur, "
        "deren Höhe mit der Wellenlänge vergleichbar ist — ein Patch, an dem Oberflächenwellen "
        "und Abstrahlwirkungsgrad geprüft würden —, ist eine neue Struktur und wird hier nicht "
        "behauptet.")

    r.h2("13.8", "Schritt 6 — eine externe Referenz (3 Wochen)")
    r.p("Jedes Gate bisher vergleicht den Code mit einer Formel oder mit einem anderen Teil "
        "des Codes. Ein systematischer Fehler, den Kern, Basis und Referenz teilen, würde "
        "alle bestehen. Das einzige Gegenmittel ist eine externe Zahl: ein veröffentlichter "
        "S-Parameter eines Via-Übergangs mit vollständig spezifiziertem Stapel oder ein "
        "gemessener Coupon.")
    r.p("**Gate: `|ΔS11| < 0.05` und `|ΔS21| < 0.5 dB` über 1–10 GHz, an einer exakt "
        "reproduzierten Geometrie — derselbe Stapel, dieselben Radien, dieselben "
        "Bezugsebenen.** Benutzt die Referenz eine andere Entbettung, ist der Vergleich "
        "sinnlos, und das Gate muss das sagen, bevor die Zahl berechnet wird, nicht nachdem "
        "sie widerspricht.")
    r.p("Aufwand: drei Wochen, der größte Teil für die Suche nach einer Referenz mit genug "
        "Geometrie zum Reproduzieren. Nutzen: es ist der Unterschied zwischen „intern "
        "konsistent“ und „glaubwürdig“, und das ist das ganze Gate 7.")
    r.p("**Die Referenz ist gewählt.** Das openEMS-Tutorial „Stripline to MSL transition“ "
        "veröffentlicht die Geometrie als ausführbares Skript statt als Bild — Leitungslängen, "
        "Breiten, beide Substratdicken, `ε_r` 3.66, `tan δ` 1e-3, Via-Radius 0.25 mm, Antipad "
        "0.625 mm, 0–10 GHz, Bezugsebene 5 mm davor — mit einer unabhängigen Methode (FDTD "
        "gegen diese MoM) und einer veröffentlichten `|S11|`/`|S21|`-Kurve. Zwei "
        "Voraussetzungen kamen aus der Suche, und sie ordnen die Arbeit neu. Erstens hat diese "
        "Struktur eine vergrabene Stripline *und* einen oberen Mikrostreifen, und dieser Löser "
        "hat noch nie mehr als eine horizontale Metallebene benutzt (Annahme A3, "
        "„implementiert, aber ungetestet“): die Mehrebenen-Assemblierung muss laufen, bevor "
        "irgendein Via-Übergang verglichen werden kann. Zweitens braucht ein gemessener Coupon "
        "zuerst Gate 6, weil das Modell verlustfrei ist — gegen eine andere Simulation mit "
        "idealen Toren entfällt das Problem. Die Reihenfolge ist also: zwei Ebenen üben, die "
        "openEMS-Geometrie reproduzieren, und den Coupon erst, wenn es Verlust gibt.")
    r.p("**Beide Voraussetzungen haben inzwischen eine Antwort, und keine ist eine "
        "Formsache.** Die Referenz ist erzeugt: das Tutorial lief headless in der "
        "installierten Octave in 70 s, und seine S-Parameter liegen als Zahlen vor "
        "(`validation/reference/ems_strip2msl.csv`, 1601 Punkte, `|S11|` −35.8 dB bei 1 GHz, "
        "Phasensteigung −45°/GHz — was die Referenz gegen sich selbst prüft). Mehrebenen ist "
        "jedoch nicht bloß ungetestet: die Assemblierung übergab ein einziges `z` für Quelle "
        "und Beobachter, eine zweite Ebene war also nie durch den Kern verdrahtet; und als sie "
        "verdrahtet war, wurde eine Zwei-Ebenen-Struktur mit 80 Unbekannten in 30 Minuten nicht "
        "fertig, weil der `z ≠ 0`-Pfad das Sommerfeld-Integral an jedem Radius neu auswertet. "
        "Mehrebenen braucht eine Tabelle über `(rho, z, z')`. Der erste externe Vergleich ist "
        "deshalb die Ein-Ebenen-Hälfte der Referenz — der 0.5-mm-Mikrostreifen auf 0.254 mm "
        "RO4350B —, der Übergang folgt, wenn diese Tabelle existiert.")
    r.p("**Der Ein-Ebenen-Vergleich ist gelaufen, und er besteht.** Das Zweitor ist aus den "
        "beiden Bausteinen von Abschnitt 10 gebaut — der modalen Zerlegung für die Reflexion an "
        "einer Bezugsebene und dem Querabschluss — und läuft auf der Geometrie der Referenz "
        "selbst: 0.5 mm auf 0.254 mm RO4350B, 15 mm, verlustfrei, bei 1, 2 und 5 GHz. Bei jeder "
        "Frequenz wird der Abschlusswiderstand über das Reflexionsminimum gewählt, es geht also "
        "kein `Z0` ein.")
    r.table(
        "Der reine Mikrostreifen gegen `validation/reference/ems_msl.csv`. `ΔS11` ist linear, "
        "`ΔS21` in dB; das Tor ist `|ΔS11| < 0.05` und `|ΔS21| < 0.5 dB`.",
        ["f / GHz", "R_opt / Ω", "`|S11|`", "`|S21|`", "Ref `|S11|`", "Ref `|S21|`",
         "ΔS11", "ΔS21 / dB"],
        [
            ["1", "56.99", "0.0049", "1.0032", "0.0299", "1.0004", "−0.025", "0.024"],
            ["2", "56.59", "0.0031", "1.0043", "0.0277", "0.9998", "−0.025", "0.039"],
            ["5", "55.75", "0.0039", "0.9923", "0.0299", "0.9978", "−0.026", "−0.048"],
        ],
        [1.6, 1.8, 1.6, 1.6, 1.8, 1.8, 1.6, 1.8])
    r.p("Das Gate ist das, das vor dem Tor aufgeschrieben wurde, und es besteht an allen drei "
        "Punkten. Die "
        "Phasensteigung stimmt auf **1.6 % pro Millimeter** (2.019 gegen 2.052 °/GHz/mm), und "
        "das ist die Zahl, die `ε_eff` prüft und nicht das Tor. Zwei Grenzen stehen beim Ergebnis "
        "und nicht danach: die Leitung ist bei 0.5-mm-Zellen eine Zelle breit, der Querstrom ist "
        "also konstruktiv gleichförmig; und der Vergleich ist eine **Betrags**prüfung, weil die "
        "Phase der Referenz an jedem Ende etwa 2.4 mm Zuleitung enthält, die dieses Zweitor nicht "
        "hat.")
    r.p("**Auch die vergrabene Hälfte ist jetzt gemessen.** Die `(ρ, z, z′)`-Tabelle lässt den "
        "horizontalen Kern an einer inneren Ebene auswerten, ein Streifenleiter ist also "
        "darstellbar: Streifen bei `z = 0.512 mm`, `top=\"pec\"` (die obere Masse bei `z = 0`), "
        "`bottom=\"pec\"` (die untere Masse bei `z = 1.024 mm`). Auf 4 mm × 0.5 mm, vier Vias "
        "parallel, liegt das Reflexionsminimum bei **54.76 Ω** gegen Cohns Formel für den "
        "zentrierten Streifenleiter **52.96 Ω** (**+3.4 %**), mit `|Γ| = 0.018` und "
        "`|S21| = 1.005`. Das ist der erste *vergrabene* Streifen, den dieser Löser gemessen hat.")
    r.p("**Der Versatz nimmt die Symmetrie weg, und er besteht bei der Änderung.** Ein zentrierter "
        "Streifen liegt `b/2` von jeder Ebene entfernt, die beiden Bildreihen sind also gleich "
        "lang, und ein Fehler in der einen kann sich gegen den anderen aufheben. Verschiebt man "
        "den Streifen auf `h1` über die eine und `h2 = b − h1` unter die andere Ebene, ist das "
        "vorbei. Die Referenz teilt keinen Code mit dem Löser: `tools/stripline_cross_section.py` "
        "löst den Querschnitt mit finiten Differenzen, konvergiert erster Ordnung (das Feld ist an "
        "der Streifenkante singulär) und wird deshalb als Richardson-Wert `2 Z0(2n) − Z0(n)` "
        "zitiert; die beobachtete Ordnung ist 1.97, und der zentrierte Wert liegt **+0,34 %** über "
        "Cohn (0,39 % beim feineren Netzpaar). Bei 1 GHz, 32 × 4 Zellen à 0.125 mm, "
        "`b = 1.024 mm`, `w = 0.500 mm`:")
    r.table(
        "Versetzter Streifenleiter gegen die Finite-Differenzen-Referenz. Die letzten drei Spalten "
        "sind die Änderung gegenüber dem zentrierten Fall — genau das, was die Asymmetrie prüft.",
        ["`h1/b`", "MoM `Z0`", "FD `Z0`", "absolut", "ΔMoM", "ΔFD", "Δ Fehler"],
        [
            ["0.50", "55,125", "53,137", "+3,74 %", "—", "—", "—"],
            ["0.30", "49,254", "47,349", "+4,02 %", "−5,871", "−5,787", "−0,083"],
            ["0.20", "41,074", "39,353", "+4,37 %", "−14,050", "−13,784", "−0,267"],
        ],
        [1.3, 1.8, 1.8, 1.6, 1.6, 1.6, 1.6])
    r.p("Die Änderung mit dem Versatz wird auf **0,08 Ω und 0,27 Ω** reproduziert, gegen ein Tor "
        "von 2 % (1,10 Ω): **BESTANDEN** — und das ist es, was der asymmetrische Kern richtig "
        "machen musste. Das absolute Niveau liegt bei +3,7 bis +4,4 % und wird **nicht** als "
        "bestanden in einem 2-%-Band behauptet: es ist derselbe Versatz, den das zentrierte Tor "
        "gegen Cohn schon trägt (+3,4 %), berichtet statt korrigiert. Eine Sache bleibt offen: der "
        "Versatz wächst mit dem Offset, und es ist nicht die vertikale Diskretisierung (`n_z` 11 → "
        "21 mit `order` 2 → 3 bewegt den schlechtesten Fall um 0,06 %). Das Abschluss-Via wird "
        "länger (0,512 → 0,819 mm), während der Streifen sich der oberen Ebene nähert, und die "
        "Reflexionsanpassung sieht den Lastwiderstand in Reihe dazu — seine Reaktanz ist also der "
        "Hauptverdächtige, eine Hypothese, keine Messung.")
    r.p("**Das Broadside-Paar legt Metall auf beide Ebenen, und es besteht beim Gegentakt.** Zwei "
        "Folien bei `z_a` und `z_b` zwischen denselben Massen, gleichphasig (Gleichtakt) oder "
        "gegenphasig (Gegentakt) angeregt. Der Gleichtakt ist der schwache Test — die Folien "
        "schirmen einander ab und jede liegt nahe ihrer eigenen Masse —, während der Gegentakt das "
        "Feld zwischen ihnen hat. `tools/check_broadside.py`, `b = 1.024 mm`, `s = 0.256 mm`, "
        "1 GHz:")
    r.table(
        "Broadside-Paar gegen die Zwei-Folien-Referenz aus finiten Differenzen. Das "
        "Gegentakt/Gleichtakt-Verhältnis ist die Kopplung; ein gemeinsamer Versatz des Aufbaus "
        "kürzt sich darin heraus.",
        ["Zeilen", "Modus", "FD `Z0`", "MoM `Z0`", "`|Γ|`", "G/T FD", "MoM", "Fehler"],
        [
            ["2", "Gleichtakt", "49,430", "51,689", "0,0212", "—", "—", "—"],
            ["2", "Gegentakt", "43,938", "46,764", "0,0089", "0,8890", "0,9047", "1,57 %"],
            ["3", "Gleichtakt", "42,220", "43,935", "0,0270", "—", "—", "—"],
            ["3", "Gegentakt", "33,857", "35,625", "0,0098", "0,8019", "0,8109", "0,89 %"],
        ],
        [1.1, 1.6, 1.6, 1.6, 1.3, 1.5, 1.2, 1.3])
    r.p("Das Gegentakt/Gleichtakt-Verhältnis — die Kopplung — wird auf **1,57 %** beim Zweizeilen-"
        "Streifen und **0,89 %** beim Dreizeilen-Streifen reproduziert, und die Verbesserung mit "
        "der Breite ist die Richtung, die ein Diskretisierungsfehler nehmen muss. Die absoluten "
        "Werte liegen bei +4,1 bis +6,4 %, dem Versatz, den die zentrierten und versetzten Tore "
        "schon tragen. Eine Kontrolle mit einer Lage bei `z = 0,384 mm` liefert 74,845 gegen "
        "71,436 (**+4,77 %**); der Aufbau ist also kalibriert, bevor die Zwei-Ebenen-Zahlen "
        "zitiert werden. Die erste Version des Werkzeugs schloss nur die erste Zeile ab: die "
        "Reflexion ging nie in die Senke, `|Γ|` war 1,0000 bei jedem Versuch, und das Verhältnis "
        "traf die Referenz trotzdem exakt (0,8890 gegen 0,8890) — das Tor meldete BESTANDEN. Eine "
        "Totalreflexion ist skalierungsinvariant und kürzt sich im Verhältnis heraus; deshalb "
        "werden Kontrolle und `|Γ|` gedruckt, und deshalb ist jetzt jede Zeile abgeschlossen.")

    r.p("**Der volle Übergang ist nicht darstellbar, und das wird festgehalten statt "
        "angenähert.** Seine mittlere Masse hat eine *lokale* Öffnung — das Antipad, Radius "
        "0.625 mm — um das Via, und dieser Kern setzt unendliche, gleichförmige Ebenen voraus. "
        "Ein Loch in einer Masse ist eine andere Problemklasse als ein geschichteter Stapel: es "
        "braucht eine lokale Basis auf der Öffnung oder eine Gebietszerlegung, keine weitere "
        "Ebene. `ems_strip2msl.csv` bleibt also unbenutzt, und das Via-Tor von Gate 7 bleibt aus "
        "einem genannten Grund offen.")

    r.h2("13.9", "Reihenfolge, und wie gut die Genauigkeit wird")
    r.figure(f("fig11-roadmap.png"),
             "Die vorgeschlagene Reihenfolge mit dem Stand bei Commit b3d7711 (2026-11-09). "
             "Das Band oben sind die acht Abnahme-Gates: 0–3 sind genommen (grün), 4–7 sind "
             "teilweise (orange). Die Balken sind die Planschritte; ~ markiert einen "
             "teilweise genommenen, – einen offenen Schritt. Kein Planschritt gilt als fertig: "
             "Schritt 1 ist teilweise (die unabhängige 2-D-`C'`-Prüfung liegt 2.9 % zu "
             "niedrig gegen ein 1-%-Gate), Schritt 2 teilweise (Linien-Coupon und offenes "
             "Ende bestehen; Antipad/Via offen), Schritt 3 offen (der Vorkonditionierer), "
             "Schritt 4 teilweise (`n_z` verschiebt 3.5 %, Multi-Epsilon-Via zurückgestellt), "
             "Schritt 5 teilweise (Verlust gemessen; Dicke/Pad offen), Schritt 6 teilweise "
             "(reiner Mikrostreifen besteht; Via-Übergang offen). Die Balken sind Laufzeiten, "
             "die Beschriftungen der Nutzen; das ist weiterhin ein Plan, kein Protokoll. Die "
             "Zahlen stehen in der Tabelle unten und in Abschnitt 13.17.", 16.4)
    r.table(
        "Erwartete Genauigkeit nach jedem Schritt. Die letzte Spalte ist ein Urteil, keine "
        "Messung; die ersten beiden sind die eigenen Zahlen des Projekts, der Rest sind "
        "Extrapolationen aus der bereits beobachteten Konvergenz.",
        ["Stand", "`Z0`", "Tor-`|S11|`", "Via-`L`", "S-Parameter zitierbar"],
        [
            ["aktuell (63c8e23, 2026-11-10)", "1.2 % bei 8 Zellen/h",
             "0.030 gegen openEMS (Linien-Coupon); Via 0.098", "4.5 %",
             "Linie 1–5 GHz; Via nein"],
            ["nach Schritt 1", "0.5 % (extrapoliert)", "Überschuss zugeordnet", "4.5 %",
             "nein"],
            ["nach Schritt 2", "0.5 %", "< 0.02 entbettet", "4.5 %", "1–3 GHz"],
            ["nach Schritt 3", "0.3 % bei 20 Zellen/h", "unverändert", "≈ 3 %", "1–10 GHz"],
            ["nach Schritt 5", "0.3 % mit Dicke", "unverändert", "≈ 3 %", "mit Verlust"],
            ["nach Schritt 6", "extern", "extern", "extern", "zertifiziert"],
        ],
        [4.4, 4.0, 4.0, 2.4, 3.0],
        "Die 0.5 % und 0.3 % setzen voraus, dass der Richardson-Fit zweiter Ordnung ist; "
        "Schritt 1b ist der Test dieser Annahme. Die aktuelle Zeile ist gemessen; die "
        "folgenden Zeilen sind weiterhin Projektionen.")

    r.table(
        "Die sechs Planschritte bei Commit b3d7711 (2026-11-09). Die Marken in Abbildung 12 "
        "sind diese Zustände; kein Schritt gilt als fertig.",
        ["Schritt", "Status 2026-11-09", "Beleg"],
        [
            ["1 Referenzen", "teilweise", "openEMS-Referenz und die 19.9-mm-Phase bestehen; "
             "die unabhängige 2-D-`C'`-Prüfung liegt 2.9 % zu niedrig gegen das 1-%-Gate"],
            ["2 Tormodell", "teilweise", "Linien-Coupon und Zwei-Linien-De-Embedding bestehen; "
             "das offene Ende besteht; das Antipad/der Via-Übergang ist offen"],
            ["3 FFT-Mischblock", "offen", "der Gate-4-Vorkonditionierer ist schlechter als "
             "keiner; nur der horizontale Block liegt auf dem FFT-Pfad"],
            ["4 Kernauflösung", "teilweise", "die 1.43×-Frage statisch/geschichtet ist "
             "geschlossen; `n_z` verschiebt die Reaktanz um 3.5 % (> 1 %); das "
             "Multi-Epsilon-Via ist zurückgestellt (ADR 0014)"],
            ["5 Physik", "teilweise", "dielektrischer und Kupferverlust gemessen, Abstrahlung "
             "bei 1 GHz; Dicke und Via-Pad offen"],
            ["6 Externe Validierung", "teilweise", "reiner Mikrostreifen gegen openEMS besteht "
             "bei 1/2/5 GHz; Via-Übergang und 4-Lagen-Coupon offen"],
        ],
        [3.2, 2.6, 11.0],
        "Der Status ist derselbe wie in Abbildung 12; er ist eine Messung, keine "
        "Neuschätzung des Aufwands.")

    r.h2("13.10", "Wie jeder Schritt scheitern kann")
    r.p("Ein Schritt ist nicht fertig, wenn die Zahl besser wird; er ist fertig, wenn das "
        "Gate besteht. Diese Zeilen sind als Fehlschläge formuliert, damit kein Schritt "
        "durch Stimmen bis zum richtigen Aussehen für erledigt erklärt werden kann.")
    r.table(
        "Falsifikationskriterien. Jede Zeile nennt die Beobachtung, die hieße, dass die "
        "Prämisse des Schritts falsch ist — was mehr aussagt als ein Bestehen.",
        ["Schritt", "Gate", "Scheitert, wenn"],
        [
            ["1a Tastkopf-Reaktanz", "innerhalb 20 % um 15.1 Ω",
             "der unabhängige Wert < 5 Ω oder > 30 Ω ist — die Einspeisung ist kein Tastkopf, "
             "und das Frill-Modell ist der Verdächtige"],
            ["1b Richardson", "`|Z0(0) − 95.4| < 0.5 %`, `p > 1`",
             "`Z0(h)` nicht monoton ist oder `p < 1` — die Verfeinerung konvergiert nicht, und "
             "das Netz ist nicht der Fehler"],
            ["1c zweiter Code", "1 % in `C'`",
             "die Abweichung > 3 % ist — die Referenz ist falsch oder es gibt einen "
             "gemeinsamen Modellfehler"],
            ["2a geschichteter Frill", "`|S11|` ändert sich < 30 %, konvergiert weiter",
             "er sich stärker ändert oder die Konvergenz verloren geht — das homogene Feld war "
             "keine kleine Korrektur"],
            ["2b Antipad im Metall", "monoton in `b`, trifft 0.093 → 0.125",
             "der Verlauf sich umdreht — Quelle und Geometrie widersprechen sich"],
            ["2c Entbettung", "Rest-`|S11| < 0.02`, `L` auf 10 % stabil",
             "die extrahierte `L` mit der Länge driftet — es ist ein Fit"],
            ["3 FFT-Mischblock", "Matvec ≤ 2×, < 300 Iterationen, `Z0` innerhalb 0.5 %",
             "die Iterationen mit dem Netz wachsen — der Vorkonditionierer funktioniert wieder "
             "nicht"],
            ["4 Kernauflösung", "Via-`L` auf 1 % stabil",
             "es sich stärker bewegt — gemessen wurde die Tabelle, nicht die Physik"],
            ["5 Physik", "Dämpfung innerhalb 10 %",
             "das Vorzeichen der Dickenkorrektur falsch ist — die Randbedingung"],
            ["6 extern", "`|ΔS11| < 0.05`, `|ΔS21| < 0.5 dB`",
             "die Referenz nicht exakt reproduzierbar ist — der Vergleich ist kein Test"],
        ],
        [3.4, 5.4, 7.8],
        "Die Spalte „scheitert, wenn“ ist der Grund für die Reihenfolge: die meisten "
        "Fehlschläge eines späteren Schritts werden durch einen früheren diagnostiziert.")

    r.h2("13.11", "Die erste Woche — was erledigt ist und was sich geändert hat")
    r.numbered([
        "Die Tastkopf-Reaktanz wurde gemessen (`tools/probe_reactance.py`): 0.235 nH, "
        "1.5 Ω bei 1 GHz. Sie hat die Tastkopf-Hypothese falsifiziert; die 14.3 Ω waren die "
        "Leitung plus die Nahtstelle.",
        "Der Durchlauf mit 4 / 6 / 8 Zellen pro Höhe steht in `check_microstrip_z0.py`; das "
        "Querprofil, nicht die Zellgröße, trägt die Hälfte der Bewegung (Abschnitt 7.5).",
        "Der `n_z`-Durchlauf wurde gefahren (`tools/check_nz_resolution.py`): die Reaktanz "
        "verschiebt sich um 3.5 % von 9 auf 41 Ebenen, womit das 1-%-Gate scheitert; "
        "Abschnitt 13.17 lässt es offen.",
        "Die README trägt jetzt den aktuellen Gate-Stand; die 71-Test-Zeile ist weg.",
        "Die Frage nach dem angepassten Abschluss ist nicht mehr der Weg zum Gate des offenen "
        "Stichs: das Linien-Tor des Jobs misst einen einportigen Stich als Reflexion, und das "
        "offene Ende besteht bei -0.21 % (Abschnitt 13.17). Eine angepasste Last bleibt ein "
        "eigener Punkt.",
    ])
    r.note("Was man nicht tun sollte",
           "Den Frill nicht stimmen, bis `|S11|` zur Via-Schätzung passt. Der Frill ist nah "
           "dran, und die Übereinstimmung wäre leicht herzustellen; genau das Herstellen ist "
           "es, was das Rücknahmeprotokoll verhindern soll. Jede Zahl in diesem Abschnitt ist "
           "eine Hypothese mit einem Gate, und das Gate darf scheitern.")

    r.h2("13.12", "Stand des Übergangs, 2026-11-01")

    r.p("Der Übergang Streifenleitung → Via → Mikrostreifen war die eine Struktur, die dieser "
        "Löser nicht darstellen konnte, weil die mittlere Masse ein lokales Loch hat. Er ist "
        "jetzt auf zwei Arten assembliert, und der Vergleich zwischen ihnen ist das eigentliche "
        "Ergebnis.")

    r.table("Dieselbe Geometrie, zwei Formulierungen, 1 GHz, 5 + 5 Zellen à 0,25 mm.",
            ["Formulierung", "S11", "S21", "|S21|"],
            [["Zwei-Bereiche-Apertur (Äquivalenzprinzip)", "0,863 − 0,393j",
              "0,305 − 0,086j", "0,317"],
             ["mittlere Masse als Leiter (aktuell)", "−0,020 − 0,094j",
              "0,968 − 0,234j", "0,995"]],
            [7.6, 3.4, 3.4, 2.2])

    r.p("Die erste Zeile ist keine schlechte Näherung, sondern ein Modell mit einem fehlenden "
        "Stück: das Antipad unterbricht den **Rückstrom** der Masse unter dem Streifen, und in "
        "der Zwei-Bereiche-Formulierung fehlt dieser Strom schlicht. Gemessen, nicht vermutet: "
        "die Kopplung Streifen–Apertur kam auf `4,2e-14` der Via-Kopplung, und eine Rechnung "
        "mit und ohne sie stimmte bitgenau überein.")

    r.p("Der Grund ist eine Eigenschaft des Kerns, und er wird benannt statt umgangen. Das "
        "Äquivalenzprinzip braucht die magnetische Greensche Funktion **eines** Bereichs, mit "
        "der Loch-Ebene auf dieser Seite offen. Mit `top=\"pec\"` sitzt der magnetische Strom "
        "*auf* dem PEC, wo sein Bild mit umgekehrtem Vorzeichen am selben Ort liegt; die "
        "Transferfunktion ist dann in jeder Beobachterebene identisch null (`|ga| = 1e-13` "
        "gegen `mu0 * direct = 9,7e-5`). Mit `top=\"open\"` erscheint ein Halbraum auf der "
        "Lochseite — das ist der *andere* Bereich, also doppelt gezählt. Keine Randbedingung "
        "liefert die einseitige Antwort.")

    r.p("Die funktionierende Formulierung braucht sie nicht: die mittlere Masse wird als das "
        "diskretisiert, was sie ist — ein Leiter mit rundem Loch, der gewöhnliche "
        "Dachstrom-Unbekannte trägt, mit der Via durch das Loch. Jede Unbekannte liegt dann "
        "auf einer inneren Ebene innerhalb der obersten Schicht, und dieser Kern funktioniert "
        "bereits. Eine Falle ist festzuhalten, weil sie still scheitert: ein erster Versuch "
        "teilte das Dielektrikum in drei Schichten und legte die Streifenleitung auf 0,766 mm, "
        "außerhalb der obersten Schicht — die Assemblierung lieferte **NaN**. Das Dielektrikum "
        "des Tutorials ist tatsächlich ein einziger Kasten, also fallen der treue und der "
        "unterstützte Stapel zusammen.")

    r.p("Eine dritte Korrektur betrifft eine Erwartung, nicht eine Zahl. Das Schließen des "
        "Lochs um die Via sollte die Via kurzschließen und den Durchgang töten. Gemessen: "
        "`|S21| = 0,9943`, die Erwartung war also falsch — ein 50 µm breiter Ring ist eine "
        "kleine Kapazität, kein Kurzschluss. Was sich bewegt, ist die Reflexion: `|S11|` "
        "0,0956 → 0,1067 beim Verkleinern des Lochs, und genau das prüft das Gate.")

    r.p("Zwei weitere Korrekturen folgten, und beide betreffen *Stille*. Die Ein-Schicht-Grenze "
        "der Zwei-Punkt-Kerne war wahr, aber nicht erzwungen: eine Ebene außerhalb lieferte NaN, "
        "und ein vertikaler Knoten außerhalb wurde geklemmt — der geschichtete Anteil des Kerns "
        "fror ein, während der Freiraum-Anteil weiter variierte. Beides wirft jetzt einen "
        "Fehler. Das erzwingend, wird die Via-Last des vergrabenen Streifenleitungs-Gates "
        "zurückgezogen — diese Kette lag vollständig im geklemmten Bereich — und das Gate wurde "
        "auf dem ehrlichen Ein-Schicht-Stapel neu gemessen: 54,77 Ω gegen Cohns 52,96 "
        "(+3,4 %). Die Zahl bleibt; die Begründung dahinter nicht, und jetzt schon.")

    r.p("Eine exakte Abkürzung ist jetzt unterstützt, und sie beantwortet die praktische Frage "
        "direkt. Ein Board, dessen „Schichten“ dasselbe Dielektrikum sind, ist physikalisch eine "
        "Platte; `collapse_homogeneous` liefert die äquivalente Ein-Schicht-Form, und jede Ebene "
        "und jede Via liegt dann im unterstützten Bereich. Das ist exakt — die Felder hängen "
        "nicht davon ab, wo die Buchhaltungs-Grenzflächen gezogen werden — und es verweigert, "
        "sobald `ε_r`, `tan δ` oder `μ_r` abweichen. Gemessene Übereinstimmung beider Formen: "
        "1,45e-7 relativ, vier Größenordnungen unter dem 1,2-%-`Z0`-Gate. HF auf den ersten "
        "zwei Kupferlagen mit einer Masselage auf der dritten ist also heute darstellbar, wenn "
        "das Dielektrikum ein Material ist; zwei verschiedene Dielektrika brauchen weiterhin "
        "den Mehrschicht-Kern.")

    r.p("Ein weiteres Ergebnis ist eher eine Warnung über Gates als über Physik. Eine Massedurchkontaktierung "
        "von der ersten Kupferlage zur dritten, durch ein Antipad in der zweiten, assembliert jetzt und ist "
        "passiv: die Via überspannt genau den unterstützten Bereich. Aber die erste Version des Gates hat "
        "fast nichts gemessen — das Entfernen der *gesamten* zweiten Kupferfläche bewegte die Reaktanz um "
        "1,3 % — weil eine diskretisierte innere Ebene, die nicht an Masse **angestochen** ist, den "
        "Rückstrom des Streifens nicht führen kann. Sie verhielt sich wie eine schwebende Platte, und die "
        "Referenz des Streifens blieb in jedem Lauf auf der dritten Lage. Zwei Anstich-Vias erhöhten die "
        "Wirkung des Antipads um den Faktor neun, auf 1,01 Ω. Dieselbe Frage gilt daher für die mittlere "
        "Masse des Übergangs, die ebenfalls eine nicht angestochene Fläche ist: größer relativ zu ihrem "
        "Merkmal, aber nicht geklärt.")

    r.p("Und die absolute Reaktanz aus diesem Gate ist kein Board-Ergebnis: bei einer Zelle von 0,25 mm ist "
        "der Abstand zwischen erster und zweiter Lage *eine Zelle*, der Mikrostreifen über der Fläche ist "
        "also nicht aufgelöst. Die Kopplung zwischen den Lagen ist nicht das Problem "
        "(`|Z01|/|Z00| = 0,097`); die Diskretisierung ist es. Sie aufzulösen braucht etwa 60 µm Zellen und "
        "sechzehnmal so viele Unbekannte. Das Werkzeug prüft die Reaktion, nicht den Wert, und sagt das "
        "auch in seiner Ausgabe.")

    r.p("Diese Sorge ist jetzt gemessen statt getragen, und sie gilt für den Übergang *nicht*. Die "
        "Massenabschneidung von 2 auf 3 Reihen je Seite bewegt `S11` um 0,0003 und `S21` um 0,0003 dB — "
        "zwei Größenordnungen innerhalb des Gates —, und das Anstechen der mittleren Masse ändert 0,0005 "
        "bzw. 0,0003 dB. Die Fläche des Stubs war etwa das 1,5-Fache des Merkmals, diese Ebene etwa das "
        "Zehnfache, und eine schwebende Fläche nähert eine Masse nur an, wenn ihre Ränder weit vom Strom "
        "entfernt sind. Die frühere Zahl bleibt also, auf einer gemessenen Ebene; vor der openEMS-Referenz "
        "stehen noch zwei Dinge: die Rasterung des Antipads (4–16 Zellen gegen ein 25-µm-Kantengitter) und "
        "der Hinweis auf die dicke Via.")

    r.p("Der Like-for-like-Lauf mit openEMS ist ebenfalls erledigt, und er schließt die Frage, statt sie zu "
        "beantworten. Dieselbe Geometrie auf demselben uniformen 250-µm-Netz (ohne Kantenverfeinerung), "
        "sodass die einzige Variable FDTD gegen MoM ist, konvergiert auf `|S11| = 0,9946`, "
        "`|S21| = 0,2622` — und `|S11|² + |S21|² = 1,058`. Das ist **nicht passiv**: bei zwei Zellen über "
        "dem Streifen und zwei über der Via sind die beiden Tore nicht konsistent normiert. Es kann das "
        "MoM nicht beurteilen, das konstruktionsbedingt bis 1e-4 passiv ist. Es gibt also keine gemeinsame "
        "Diskretisierung, auf der beide bei einem 2,5-mm-Übergang vertrauenswürdig sind: FDTD braucht "
        "viele Zellen pro Merkmal plus ein PML-Gebiet, das MoM ist mit ~100 Unbekannten bezahlbar. Die "
        "15-mm-Geometrie des Tutorials ist die kleinste, auf der FDTD etwas bedeutet, und genau die kann "
        "das dichte MoM nicht assemblieren — das ist das Kostenproblem, das Gate 7 bereits benannt hat. "
        "Die grobe CSV liegt unter einem Namen mit `UNUSABLE`, damit die Zahl dokumentiert ist, ohne als "
        "Referenz verwechselt zu werden.")

    r.p("Das Projekt hat jetzt einen unabhängigen Löser. Eine Via durch ein kreisrundes Antipad ist "
        "axisymmetrisch, also ein 2-D-Problem in `(ρ, z)`, lösbar mit einer Oberflächen-Integralgleichung "
        "— Ringe konstanter Ladung, eine Freiraum-Green-Funktion aus einem vollständigen elliptischen "
        "Integral —, die nichts mit dem planaren MoM teilt: weder Kern noch Basis noch Quadratur noch "
        "Randbehandlung. Er wird zertifiziert, bevor er irgendetwas beurteilt: eine leitende Kugel muss "
        "`4πε₀a` ergeben (0,99901 bei 32 Panels), eine verschwindend dünne Scheibe `8ε₀a` (0,99455). Die "
        "Referenz für das Antipad des Übergangs — Via `r = 0,25` mm durch ein Loch `r = 0,625` mm, "
        "`ε_r = 3,66` — ist `57,1 ± 0,2 fF` im Vakuum, **≈209 fF** im Substrat, konvergierend wie `1/n` "
        "und bis 0,5 % unabhängig vom Außenrand.")

    r.p("Was bleibt, ist der Vergleich selbst. Die Via des MoM ist ein Dünndraht ohne Zylinderfläche, "
        "und ihre Ebene ist ein Rechteck in einem geschichteten Medium; dieselbe Kapazität muss also "
        "durch eine Niederfrequenz-Anpassung von `Z_in(ω)` aus ihm extrahiert werden — die Anpassung, "
        "die das Ground-Via-Werkzeug bereits berechnet. Diese Anpassung gegen 209 fF ist das nächste "
        "Gate, und es wird das erste in diesem Projekt sein, dessen Referenz nichts mit dem geprüften "
        "Löser teilt.")

    r.p("**Die Anpassung wurde versucht, und sie ist noch keine Zahl.** Zwei Aussagen wurden dabei "
        "zurückgenommen. Erstens ist die Spaltbreite null das falsche Werkzeug, und die Arithmetik "
        "wurde dafür verantwortlich gemacht: ein Kontakt-Port liefert `Z_in = -0,041j` Ohm bei einer "
        "*exakten* Lösung (Residuum 6,3e-11); die 39 nF sind also eine Eigenschaft des Modells und "
        "nicht des Rundungsfehlers. Zweitens hat die Größe über einem Spalt der Breite null überhaupt "
        "keinen konvergierten Wert: die Kapazität des BEM über einer Trennung der Breite null wächst "
        "von 0,266 über 0,466 auf 0,665 nF, wenn die Panels von 8 über 14 auf 20 gehen; kein Netz "
        "definiert sie, in keinem der beiden Löser, aus demselben Grund. Die Referenz mit endlichem "
        "Spalt dagegen bleibt gültig — 162,3 fF bei 0,45 mm Loch und 150,6 fF bei 0,625 mm für eine "
        "Spitze 0,25 mm über der Ebene — und wartet auf ein Modell, dem man die passende Frage stellen "
        "kann.")

    r.p("**Der Faktor 3000 wurde dann gefunden, und er ist die Messung.** Komponente für Komponente "
        "bisektiert, liefert eine *nackte Via* — ohne Annulus, ohne Stitching — bereits 155 nF; nichts "
        "am Antipad ist beteiligt, und ein schwebender Annulus ändert die Antwort überhaupt nicht. Die "
        "vertikale Matrix selbst ist richtig: ihre Diagonale ist `1/(w 4 pi eps0 eps_r a)` bis auf eine "
        "Größenordnung, sie ist symmetrisch, das Residuum ist 1e-13, und `eps_r` von 1 auf 4 senkt "
        "`|Im Z|` um 3,4 — wie es der Ladungsterm muss. Was versagt, ist die Konditionierung, und zwar "
        "wie `1/(k0 l)^2` über sechs Dekaden: 4,1e8, 4,1e6, 4,1e4, 7,4e2 bei 0,01, 0,1, 1 und 10 GHz — "
        "der Ladungsblock ist auf dem ladungsfreien Modus singulär. Ein Residuum von 1e-13 bei "
        "`cond ~ 1e8` ist trotzdem eine falsche Antwort.")

    r.p("Und der Port misst überhaupt keine Kapazität. Treibt man das letzte Element (den Kontakt), "
        "so ist seine Reaktanz -101j, -250j, +0,89j, -7,7j Ohm bei 0,01, 0,1, 1 und 10 GHz — an drei "
        "der vier Punkte kapazitiv und am vierten induktiv, also weder Kondensator noch Induktivität. "
        "Die `C` aus den kapazitiven Punkten sind 158 pF, 6,4 pF, 2,1 pF: drei Werte ohne Trend, und "
        "das ist der ladungsfreie Modus. (Mit der unteren Ebene 10 mm entfernt liefert derselbe Port "
        "stattdessen eine saubere Induktivität `L = 0,059 nH`, konstant über drei Dekaden — der "
        "wohlerzogene Grenzfall ist der ohne Nachbarschaft, also das Gegenteil der Antipad-Frage.) "
        "Eine Via, die die Ebene durch den Port berührt und oben frei endet, ist ein kurzgeschlossener "
        "Stub; `Im Z` wie einen Kondensator zu invertieren, hat sowohl die 39 nF als auch die 155 nF "
        "erzeugt. Die Referenz von ~209 fF lässt sich durch diesen Port bei keiner Frequenz "
        "vergleichen, und das Gate bleibt offen — aus einem Grund, der eine Eigenschaft des Ports ist "
        "und kein Verdacht gegen die Montage. `assemble_block` akzeptiert jetzt ein reines "
        "Via-Problem, was es vorher nicht tat, und `tests/test_via_only_block.py` sichert den "
        "vertikalen Block allein ab — einschließlich der Richtung der `eps_r`-Skalierung, ein Test, "
        "der zuerst mit umgekehrter Behauptung fehlschlug. Die Messung ist reproduzierbar: "
        "`tools/check_via_lf_breakdown.py` druckt beide Tabellen.")

    r.p("Was der Versuch statt einer Zahl erzeugt hat, ist eine Absicherung: "
        "`solve_check.checked_solve` zertifiziert jede Lösung mit einer Konditionszahl und einem "
        "Residuum und verweigert die Rückgabe, wenn eines von beiden schlecht ist. "
        "`shorted_stub_z` benutzt es, sodass das Gate, das von einer Via abhängt, seine "
        "Konditionierung jetzt als Teil seines Ergebnisses meldet; elf Tests sichern es ab, "
        "einschließlich der achtzehn Dekaden Skalierung, die diese Matrizen tatsächlich haben, und "
        "des Reihenfolgefehlers, mit dem es geschrieben wurde — es prüfte die Kondition erst nach "
        "dem Lösen.")

    r.note("Noch offen, und warum `ems_strip2msl.csv` weiter ungenutzt ist",
           "Nichts davon ist ein Vergleich mit der Referenz. Drei Dinge stehen davor, und "
           "keines ist ein Stellknopf: die Massenabschneidung (`margin`) ist ein "
           "Konvergenzparameter, für den noch nicht gezeigt ist, dass er nichts bewegt; das "
           "Antipad wird auf 4–16 Zellen gerastert, wo openEMS es mit 25 µm kantengittert, und "
           "die Lochform ist der Prüfgegenstand; und die Via mit r = 0,25 mm in einem 0,254 mm "
           "Substrat liegt am Rand des Dünndrahtmodells. Das Gate |ΔS11| < 0,05, "
           "|ΔS21| < 0,5 dB wird nicht behauptet.")


# ===========================================================================
# 14 Fahrplan
# ===========================================================================
def roadmap(r: Report) -> None:
    r.h2("13.13", "Export: STL und STEP ohne CAD-Kern")

    r.p("Die Geometrie existierte bisher nur als die Zahlen, die der Löser verbraucht hat. Beide "
        "Formate schreibt jetzt das Projekt selbst, in numpy, weil das Python hier keine "
        "OpenCASCADE-Bindung hat. STL ist eine Dreiecksmenge; STEP ist ein AP214-**B-rep** — "
        "`MANIFOLD_SOLID_BREP` über `CLOSED_SHELL`s aus `ADVANCED_FACE`s mit echten "
        "`PLANE`-Flächen und gemeinsamen `EDGE_CURVE`s.")

    r.p("Der naheliegende minimale STEP, ein *facettenreiches* B-rep mit einem Dreieck pro "
        "`POLY_LOOP`-Fläche, wurde zuerst versucht und scheiterte am CAD-Kern: FreeCAD las ihn als "
        "**0 Solids, 0 Faces, `isValid() == False`**. Dieselbe Zwei-Solid-Datei als echtes B-rep "
        "liest 2 Solids, 32 Faces, gültig und geschlossen, `0,249233142 mm³` gegen "
        "`0,249233142` analytisch. Die erste Platine ergibt 33 Solids, 226 Faces, "
        "`18,760482 mm³` — gleich dem Netzvolumen des Exporters bis auf jede gedruckte Stelle.")

    r.p("Zwei Dinge kamen aus dem Benutzen. Erstens: **jeder Körper muss ein eigener `PRODUCT`** "
        "mit Namen sein. Die erste Version legte alle 45 Solids in eine Shape-Representation, und "
        "FreeCAD zeigte 45 Objekte, alle `crosstalk_3layer001…` genannt, während SpaceClaim sie in "
        "unbenannte Körper zerlegte. Kupfer wird jetzt zu Rechtecken verschmolzen (ein 20-Zellen-"
        "Leiter ist ein Körper, nicht zwanzig) und die 3-Lagen-Platine exportiert als **7 benannte "
        "Teile** — `substrate`, `L0_copper_0`, `L1_copper_0`, `via_0`, `via_1`, `via_2`, "
        "`ground_L3` — bei gleichem Volumen, 369 kB → 158 kB. Zweitens die **z-Konvention**: die "
        "`z`-Achse des Lösers läuft in den Stapel hinein, Kupfer wächst also *aus* ihm heraus "
        "(`[-t, 0]` an der Oberfläche, `[total, total+t]` unten). Die erste Version ließ das "
        "Dielektrikum vom Streifen nach oben wachsen, was den Streifen im Slab begrub und die "
        "Masse außerhalb ließ; die Bounding-Box des Exports ist die Prüfung.")

    r.h2("13.14", "Vier Tore, und wohin die Montagezeit geht")

    r.p("Ein Tor ist ein Widerstand nach Masse am Streifenende, beim Treiben ersetzt durch 1 V "
        "hinter `Z0` (`V + Z0 I = V_s`: Diagonale `+Z0` plus RHS auf dieser Unbekannten), sodass "
        "eine Lösung pro Tor eine echte 50-Ω-S-Matrix ergibt. Das alte Zweitor treibt einen idealen "
        "Spalt ohne Quellimpedanz und bleibt unverändert, weil die veröffentlichten Gates darauf "
        "beruhen; beide stimmen für eine angepasste Leitung überein und unterscheiden sich bei "
        "Fehlanpassung.")

    r.table("Viertor der Zwei-Leiter-Platine (10 mm, 2 mm Abstand, 50 Unbekannte), 50-Ω-Tore.",
            ["f / GHz", "S11", "NEXT", "Durchgang", "FEXT", "Reziprozität", "Unitariät"],
            [["1", "−15,0", "−42,5", "−0,1", "−44,7", "1,2e-11", "1,3e-4"],
             ["2", "−9,9", "−37,9", "−0,5", "−39,1", "9,8e-11", "4,1e-4"],
             ["3", "−7,8", "−36,4", "−0,8", "−36,6", "3,2e-10", "6,2e-4"]],
            [1.6, 1.6, 1.6, 1.8, 1.6, 2.2, 2.0])

    r.p("Gegen die 2-D-Referenz (eine Finite-Differenzen-Kapazitätsmatrix plus die "
        "Mehrleiter-Gleichungen) stimmt NEXT auf 3–4,5 dB und der Durchgang auf 1,5 dB. **FEXT "
        "nicht**: es liegt ~12 dB zu hoch, und im Löser ist FEXT fast gleich NEXT, was eine "
        "quasi-TEM-Leitung mit ungleichen Modengeschwindigkeiten nicht tun sollte. Der eine Zelle "
        "breite Streifen (gleichförmiger Querstrom) ist der Hauptverdächtige, und das Viertor ist "
        "jetzt das Instrument, das es entscheiden kann.")

    r.p("Dieser Verdacht wurde dann getestet und ist **gestützt, nicht bewiesen**. Vier Zeilen pro "
        "Leiter (vier Zellen über die Breite, die erste Zeilenzahl, die ein symmetrisches Profil "
        "bewegen kann) brauchen ein *Bündel*-Tor, und ein Bündel ist nur dann ein Tor, wenn die "
        "Zeilen am Einspeisepunkt äquipotential sind. Jede Zeile mit einer eigenen Quelle hinter "
        "`Z0/n` zu treiben tut das nicht: gemessen ergab es Unitariät `1,9e2` und `S11 = +15,9 dB`, "
        "dieser Versuch ist also als ungültig festgehalten. Ein ideales 1 V auf jeder Zeile erzwingt "
        "es, und in dieser Konvention wandert das FEXT/NEXT-Verhältnis von **0,105** der Referenz "
        "(eine Zeile, 0,5 mm breit, 10 mm Abstand, 10 mm lang) auf **0,658** (vier Zeilen, 2 mm "
        "breit, 12 mm Abstand, 6 mm lang). Die Abweichung fällt von ~10x auf ~1,5x, aber die beiden "
        "Geometrien unterscheiden sich: ein Beleg für die Querauflösung, kein sauberes Vorher/Nachher. "
        "Die saubere Version — vier Zeilen bei 0,125 mm Zellen, dieselbe Breite von 0,5 mm — kostet "
        "~1,5 h pro Frequenz und ist die nächste Messung, nicht diese. Die beiden Verhältnisse in "
        "diesem Absatz (0,105 und 0,658) wurden mit der 2-D-Referenz vor dem Fund der geschlossenen "
        "Decke berechnet und stehen hier als Historie, nicht als Beleg; die korrigierte Reihe ist die "
        "G4-Tabelle weiter unten.")

    r.p("Auch die wörtliche Platine wurde gefahren: **50 mm, 10 mm Abstand, 0,5 mm breit, 208 "
        "Unbekannte, 1 GHz**. NEXT kommt auf **−55,9 dB**, FEXT auf −51,9 dB. Eine frühere Fassung "
        "dieses Absatzes nannte das „Diskretisierungsrauschen“, weil die 2-D-Referenz −102,7 dB sagte. "
        "Das war falsch, und der Einwand, der diesen Absatz ausgelöst hat, hatte recht: der Löser hat "
        "überhaupt kein Rauschglied — er löst `Z I = V` —, und kaputt war die Referenz. "
        "`tools/coupled_line.py` deckelte seine Luftbox bei 6b mit einer **geerdeten** Wand, und eine "
        "geerdete Decke über dem geerdeten Boden macht den Querschnitt zu einem "
        "Plattenwellenleiter: das statische Feld stirbt dann exponentiell entlang x. Gemessen war die "
        "Abklingrate 0,885 /mm gegen `π/(b + t_air)` = 0,883 /mm, Cm fiel von 10 mm auf 20 mm um "
        "6800×, und eine Decke von 6b auf 20b verschob Cm(10 mm) um 33×. Mit der geometrisch "
        "gestreckten Luftbox auf 40 mm — die Decke konvergiert jetzt auf 0,2 % — liefert dieselbe "
        "Referenz Cm/C = 1,49e-3 und **NEXT −60,9 dB**; ihr C11 im Vakuum von 26,07 pF/m trifft "
        "Hammerstads 26,2 pF/m für einen streifenförmigen Leiter ohne Dicke. *(Beide Zahlen sind "
        "falsch: der Permittivitätsfehler an der Grenzfläche blähte C12 um 4× auf. Die korrigierte "
        "Platine liegt bei −72,6 dB; siehe das Ende dieses Abschnitts.)* Der Löser ist auf "
        "derselben Platine auflösungsbegrenzt und konvergiert auf diese Referenz zu, nicht auf "
        "−100 dB: NEXT −52,7, −55,9 und −57,8 dB bei 1, 0,5 und 0,25 mm Zelle (50, 100 und 200 "
        "Zellen entlang der Leitung) gegen −60,9 dB. Auch das Durchlassmaß wandert mit der Zelle "
        "(−0,9, −4,2, −6,6 dB), weil der angesteuerte Spalt eine Zelle lang ist; die Absolutpegel "
        "tragen also einen Tor-Modellfehler, der bei dieser Größe nicht konvergiert ist — der "
        "Kopplungspegel ist es. Auf einer 25-mm-Leitung ist der Abstands-Sweep −38,0, −59,8 und "
        "−65,4 dB bei 2, 5 und 10 mm, das algebraische Gesetz, und flacht erst bei 20 mm auf −61 dB "
        "ab — die eigene Grenze des Modells. Die −50,9 dB im Screenshot stammen aus einer früheren "
        "Variante mit angesteuertem Durchkontakt am nahen Tor (210 Unbekannte); das heutige Werkzeug "
        "mit 208 Unbekannten liefert −55,9 dB bei 0,5 mm. Keines von beiden ist Rauschen.")

    r.p("Diese Zahl ist außerdem das, was die *Tore* der Platine tun, nicht die Leitungen. Die "
        "wörtliche Platine mit den durchkontaktgestützten Toren, die sie tatsächlich hat "
        "(`tools/check_board.py`, 210 Unbekannte), reproduziert NEXT −51,0 dB; die 2-D-"
        "Leitungskopplung mit offener Decke ist −60,9 dB (NEXT) und −79,7 dB (FEXT). Die "
        "entscheidende Messung ist ein Paar **nackter Durchkontakte** ohne Leitungen, 10 mm "
        "auseinander, über dasselbe konzentrierte Tor angesteuert und belastet: sie übertragen "
        "allein −46,7 dB, und ihre Reihe ist glatt — −34,5, −42,0, −46,7 und −51,0 dB bei 2, 5, 10 "
        "und 20 mm. Bei 10 mm werden die vier S-Parameter also von den konzentrierten "
        "Durchkontakt-Toren dominiert — einer 1-V-Quelle über eine Basisfunktion im Durchkontakt —, "
        "und die Leitungskopplung liegt unter diesem Boden. Deshalb wandern die Absolutpegel mit der "
        "Zelle, während das Verhältnis steht: eine Eigenschaft des Tor-Modells, kein Rauschen. An die "
        "Leitungskopplung kommt man mit einem Wellen- oder Modentor oder mit größerem Abstand. Auf "
        "dem FFT-Pfad liefert dieselbe Platine identische S-Parameter, kostet bei 210 Unbekannten "
        "aber mehr als dicht — 24,9 s Montage plus 117,8 s Tabellen gegen 112,1 s —, weil die "
        "Tabellen mit der Gitterfläche skalieren.")

    r.p("Die Tor-Frage lässt sich klären, indem man den Durchkontakt aus dem Tor nimmt. "
        "`Port(..., horizontal=True)` legt Quelle und Last auf die Endrampe des Streifens, und "
        "`assemble_block` akzeptiert jetzt eine Struktur ganz ohne Vertikale; beim 6-mm/2,5-mm-Fall "
        "stimmt das Durchlassmaß dann auf 2 % mit der 2-D-Referenz überein (0,973 gegen 0,979), "
        "und eine Ein-Zeilen-Leitung zwischen zwei 50-Ω-Leitungstoren ist reziprok auf 2e-4. Auf "
        "der wörtlichen Platine bei 10 mm liefert das NEXT **−65,3 dB** gegen −51,0 dB mit "
        "Durchkontakten und −60,9 dB aus der 2-D-Referenz: die 14 dB zwischen den beiden Torarten "
        "sind die Durchkontakt-Kopplung, genau dort, wo das nackte Durchkontakt-Paar hingedeutet "
        "hat. Es bleibt ein Rückstand von 4,4 dB im NEXT, das ist nach dieser Messung das "
        "Querprofil einer Zeile. Bei vier Zeilen stimmen die beiden Torarten dann nicht mehr "
        "überein: auf dem 2 mm breiten, 4 mm-Mitte-6-mm-4-Tor passt das Durchlassmaß in beiden "
        "(Durchkontakt 1,0162, Leitung 1,0137, 2-D 1,0188), aber NEXT/FEXT lesen −52,11/−46,37 dB "
        "über Durchkontakte und −55,28/−69,45 dB auf den Leitungstoren — 23 dB auseinander im FEXT "
        "bei gleichem Durchlass. Die absoluten Mehrzeilen-Kopplungen sind also noch nicht "
        "belastbar. Das für diese Messung gesetzte 3-dB-Absoluttor ist damit **nicht bestanden** — "
        "4,4 dB bei 10 mm, 6,9 dB bei 2,5 mm, dazu die Vier-Zeilen-Streuung — und wird als solches "
        "festgehalten.")

    r.p("Die Verfeinerung quer zur Leitung entscheidet, welchem Tor man traut. Bei fester 2-mm-Breite "
        "und 2-mm-Spalt, 6 mm lang, geht die Zelle von 0,5 mm (4 Zeilen) auf 0,25 mm (8 Zeilen): mit "
        "Durchkontakt-Toren wandert NEXT von −52,11 auf **−43,52 dB** gegen −42,81 aus der 2-D, und "
        "das Durchlassmaß von 1,0162 auf **1,0187** gegen 1,0188 — 0,7 dB und 0,01 dB. Mit "
        "Leitungstoren ändert dieselbe Verfeinerung nichts (−55,28 → −54,95 dB, FEXT −69,45 → "
        "−68,57), ein Mehrzeilen-Leitungstor ist also nicht tragfähig: seine konzentrierten "
        "Serienwiderstände erzwingen an der Endkante einen gleichförmigen Strom, den die Mode nicht "
        "hat. Nur das Ein-Zeilen-Leitungstor ist sinnvoll. Was die Verfeinerung als echten "
        "Widerspruch überlebt, ist **FEXT**: es bleibt 3,6–5,7 dB zu hoch, während NEXT und das "
        "Durchlassmaß stimmen — das ist die Größe, an der G4 scheitert.")

    r.p("Die erste Erklärung war die direkte Tor-Kopplung — der Durchkontakt des fernen Tores liegt "
        "6,3 mm vom angesteuerten, wo das nackte Paar allein −43,8 dB überträgt — und eine "
        "Längenreihe widerlegt sie. Bei gleicher Breite und gleichem Spalt liefern 6 / 12 / 24 mm "
        "FEXT −40,18 / −33,83 / −26,99 dB gegen −43,78 / −38,90 / −34,10 aus der 2-D, der Überschuss "
        "*wächst* also (+3,6, +5,1, +7,1 dB), wo ein längenunabhängiger Durchkontakt-Pfad ihn "
        "verkleinern würde; NEXT tut dasselbe (+0,10, +2,55, +7,01 dB), während das FEXT/NEXT-"
        "Verhältnis konvergiert (+1,51, +0,96, +0,12 gegen −1,99, −1,56, +0,02 dB). Die Phase des "
        "Durchlassmaßes stimmt bei jeder Länge (arg S31 −6,7/−6,4, −13,8/−13,5, −33,0/−33,4°), die "
        "Propagationskonstante ist also richtig; die Phase der Kopplung driftet (57,1/66,3, "
        "33,9/48,8, −1,5/28,6°). Das Substrat war der nächste Kandidat — eine TM0-Oberflächenwelle, "
        "für die das quasi-TEM-Modell keinen Term hat —, und eine Kontrolle bei εr = 1 widerlegt "
        "auch das: bei 24 mm ist NEXT 11,4 dB zu niedrig und FEXT 7,4 dB zu hoch, gegen +7,0/+7,1 "
        "bei 3,66. Beide Erklärungen sind gemessen und verworfen; der Widerspruch sitzt im "
        "Kopplungspegel selbst, und das nächste Werkzeug ist ein modales Wellentor.")

    r.p("Der Vier-Zeilen-Fall legte dann einen zweiten Torfehler offen, und er ändert G4. Ein "
        "Bündel-Tor belastete jede Zeile mit `Z0/n`. Die Zeilen liegen über die Streifenbreite "
        "parallel, also stellen `n` Lasten von `Z0/n` dem Streifen `Z0/n²` — bei vier Zeilen 3,1 Ω "
        "statt 50 Ω, ein Fast-Kurzschluss. Richtig ist `n·Z0` pro Zeile. Gemessen an einem "
        "Vier-Zeilen-Tor, 0,5 mm breit, 0,125-mm-Zellen: Durchlass 0,200 mit `Z0/n`, 0,975 mit "
        "`n·Z0`, 0,979 aus der 2-D. Beim Sechs-Zeilen-G4 ist das Durchlassmaß 1,0235 gegen 1,0232 "
        "und NEXT −41,69 gegen −41,79.")

    r.p("Diese Vier-Zeilen-Zahl wurde dann zum Tor erhoben (G4): 6 mm lang, 2 mm Spalt, L1 oben und "
        "L2 im Dielektrikum, 1 GHz, vier gebündelte Tore. Mit der korrigierten Beschaltung liest der "
        "Vier-Zeilen-Punkt (2 mm breit, **208 Unbekannte**) NEXT −52,11 dB gegen −42,81 und FEXT "
        "−46,37 gegen −46,61, das FEXT/NEXT-Verhältnis liegt 9,5 dB daneben: **nicht bestanden.** "
        "Sein Durchlassmaß, 1,0162 gegen 1,0188, ist nahezu exakt — das Tor stimmt also, die "
        "Kopplung nicht.")

    r.p("Sechs Zeilen pro Leiter (3 mm breit, **324 Unbekannte**): NEXT −41,69 dB gegen −41,79, FEXT "
        "−40,18 gegen −43,78, FEXT/NEXT +1,51 dB gegen −1,99 dB — ein Verhältnis der Verhältnisse "
        "von **0,669, also 3,50 dB, das Tor wird um 0,5 dB verfehlt.** Durchlassmaß (1,0235 gegen "
        "1,0232) und NEXT (0,1 dB) stimmen jetzt mit der Referenz überein, was das alte Tor nie "
        "geprüft hat. **Rücknahme:** das frühere „G4 besteht mit 1,80 dB“ kam von der `Z0/n`-Last "
        "und wird zurückgezogen. Die Breite folgt bei fester 0,5-mm-Zelle der Zeilenzahl, es ist "
        "also eine Auflösungsreihe, kein kontrollierter Durchlauf bei konstanter Breite.")

    r.p("Geplant war, dieses Tor auf dem FFT-Pfad zu fahren, doch das Tor hatte andere Vorstellungen. "
        "Der Operator ist eine Faltung über **volle Zell-Dächer** — ein Zwei-Zellen-Zelt —, ein "
        "Durchkontakt lässt sich also nur an der Spitze eines Zelts anschweißen. Auf einem 5-mm-"
        "Streifen bei 1 GHz, mit dem fernen Durchkontakt als Kurzschluss, liest die Terminal-Naht "
        "`0,007 + 15,9j Ω` und die Voll-Dach-Naht `0,002 − 2723j Ω`: die zweite ist ein "
        "**Leerlauf**, weil der an der Zeltmitte eingespeiste Strom sich in zwei gleiche, "
        "entgegengesetzte Hälften teilt und aufhebt. Ein Terminal auf seine Trägerzelle abzubilden "
        "kostet `9,8e-2` Matvec-Fehler, der Operator verweigert ein Terminal also, statt es zu "
        "nähern.")

    r.p("Das ist eine Grenze der Architektur, kein Urteil über das Tor. Der Operator deckt jetzt nur "
        "noch das terminalfreie Präfix der horizontalen Unbekannten ab, und "
        "`assemble_block(horizontal=\"fft\")` legt die Terminal-Zeilen und -Spalten dicht daneben — "
        "`hft`, `htf`, `htt`, alle von `assemble_partial` gefüllt, also derselbe Lauf, dieselbe "
        "Quadratur und derselbe `prepare`-Aufruf wie die dichte Matrix. Der Matvec teilt sich bei "
        "`n_full`: `h_f = H_fft u_f + hft u_t + C_f^T v`, `h_t = htf u_f + htt u_t + C_t^T v`, "
        "`g = C_f u_f + C_t u_t + V v`, und die Montage prüft, dass das terminalfreie Präfix genau "
        "das ist, was `RooftopSpace(cells)` aufzählt — die beiden Hälften können also nicht auf "
        "verschiedenen Unbekannten arbeiten.")

    r.p("Gemessen an einem 4-Tor mit 56 Unbekannten und acht Terminals liefern beide Pfade dieselbe "
        "S-Matrix auf **1,01e-13** (schlechtester GMRES-Residuum 9,6e-13). Bei der geprüften "
        "Sechs-Zeilen-Auflösung — 324 Unbekannte, 252 voll und 24 Terminal — liefert der FFT-Pfad "
        "dieselben Zahlen, Verhältnis 0,669, 3,50 dB: Montage 63,7 s plus 12,6 s für "
        "die Zwei-Ebenen-Tabellen, vier GMRES-Lösungen 11,8 s bei einem schlechtesten Residuum von "
        "9,8e-13. Die dichte Matrix braucht 294,0 s Montage und 1,0 s für dieselben vier direkten "
        "Lösungen, das sind **3,3× Ende zu Ende** bei 324 Unbekannten — Streifen und Tabellenbau sind "
        "dort noch ein großer Anteil, und der Schnittpunkt wandert mit `n` nach oben. Der Streifen "
        "kostet `2 n_full n_t + n_t²` dichte Paare, und das ist der Preis für "
        "ein Tor, das wirklich Strom in die Masse bringt. **Rücknahme:** der frühere Satz, \"G4 läuft "
        "deshalb dicht\", weil der Operator das Tor nicht tragen könne, ist jetzt falsch; er galt nur, "
        "solange der Streifen nicht existierte.")

    r.p("Die Performance-Arbeit fand etwas, was die Intuition nicht sagte. Profil einer Montage mit "
        "34 Unbekannten: **94,5 % sind die Kern-Tabelle**, 4,1 % die N²-Matrixfüllung, 0,5 % die "
        "vertikalen und Kreuz-Blöcke. Die Innenebenen-Transformation baute dasselbe "
        "2500-Punkte-k-Gitter und machte dieselben vier Reflexionsaufrufe *einmal pro Radius*, "
        "obwohl alles nur vom Ebenenabstand und der Frequenz abhängt. Herausziehen und `J0(k r)` "
        "als gestückeltes Außenprodukt auswerten ergibt 15–25× auf diesem Pfad und **5,0× Ende-zu-"
        "Ende (133 s → 26,6 s)**, bei unveränderter Antwort auf `4e-15`; die Suite fiel von 999 s "
        "auf 805 s.")

    r.p("Die Grenzfläche lässt sich nicht genauso herausziehen (ihr k-Bereich wächst wie `1/r`), "
        "und das Binning wurde **versucht und verworfen**: 4,2×, aber 6,5e-5 bis 1,8e-4 entfernt "
        "von der Referenz pro Radius - zu viel, solange die veröffentlichten Gates auf diesen "
        "Kernen beruhen. Auch eine in `k` gleichförmige Quadratur wurde versucht und scheiterte aus "
        "einem grundsätzlichen Grund: ein einziges `dk` kann keine Radien über drei Dekaden "
        "bedienen, gemessen 0,9× (langsamer) und 2,3e-4. Die Paarschleife dagegen hat sich "
        "bezahlt: ein Viertel davon war die *i*-Seite der Quadratur, für dieselbe Zelle bei jedem "
        "`j` neu gerechnet; das Zwischenspeichern ergibt **1,62×** (1,85 s → 1,14 s für 169 Paare) "
        "bei bit-identischer Matrix. Die Skalierung selbst bleibt, deshalb braucht die 50-mm-"
        "Platine weiterhin CG-FFT (ADR 0012).")

    r.p("Eine GPU würde das hier nicht ändern. Die Maschine hat eine GeForce GTX 1060 (Pascal), die "
        "fp64 mit 1/32 von fp32 fährt: etwa 0,14 TFLOP/s doppelt gegen rund 0,1 TFLOP/s praktisch "
        "aus der AVX2 der CPU. Das ist Parität, kein Gewinn, und fp32 steht diesem Löser nicht zur "
        "Verfügung (eine Matrix mit `cond ≈ 1e8` und eine kancelnde Sommerfeld-Summe). Die GPU wird "
        "auf 1/2- oder 1/4-fp64-Hardware interessant, und die ist das hier nicht.")

    r.p("Das modale Tor wurde dann gebaut, und es war eine Einzeiler-Änderung mit großer Folge. Ein "
        "Lumped-Tor über den Streifen ist **ein Widerstand**, `Z0 u uᵀ`: die Zeilen teilen sich eine "
        "Spannung, und der Strom verteilt sich nach der Mode; das diagonale `n·Z0` pro Zeile erzwingt "
        "stattdessen gleiche Zeilenströme. Die Aufteilung ist real — gemessen geht `max/min` am "
        "belasteten Ende von 1,03 auf 4,5 —, während sich die S-Matrix überhaupt nicht bewegt: 6, 12 "
        "und 24 mm reproduzieren auf vier Stellen. Das Abschlussprofil ist also nicht die Ursache. "
        "Ein einzelner Durchkontakt in der Streifenmitte ist auch kein Tor (Durchlass 0,0103 bei "
        "6 mm), ein breites Tor muss also verteilt sein.")

    r.p("Der Durchkontakt-Zaun ist aber keine *feste Geometrie*: ein Kontakt pro Zeile verdoppelt "
        "die Zahl, wenn sich das Netz halbiert, und 0,5 → 0,25 mm verschiebt NEXT von −41,69 auf "
        "−35,18 dB und FEXT von −40,18 auf −34,45 bei unverändertem Durchlass. Das ist Metall am "
        "Tor, kein Diskretisierungsfehler. **Rücknahme:** „das Durchkontakt-Tor ist das konvergente“ "
        "ist nicht belegt — die 6-mm-Übereinstimmung bei 0,5 mm war ein Zufall der Zaundichte.")

    r.p("Das Leitungstor hat keine Durchkontakte und ist unter Verfeinerung fest: 6 Zeilen bei "
        "0,5 mm liefern NEXT −55,81 / FEXT −62,60 dB, 12 Zeilen bei 0,25 mm −55,48 / −62,03 dB, also "
        "0,3–0,6 dB Änderung, mit dem Durchlass auf der 2-D (1,019 gegen 1,023). Die 2-D sagt −41,79 "
        "/ −43,78 dB — **13,7 und 18,2 dB Abstand**. Der Abstand ist statisch, nicht dynamisch: bei "
        "10 MHz liest dasselbe Paar −95,30 / −103,31 gegen −81,07 / −83,21 dB, dieselben 14–20 dB. "
        "Beide Seiten sind im eigenen Netz konvergiert (`k = C12/√(C11C22)` der 2-D ist −0,0229 / "
        "−0,0230 / −0,0231 bei n = 24/48/96; der MoM bewegt sich 0,3 dB bei 2×) und unterscheiden "
        "sich um etwa 8× im Kopplungskoeffizienten.")

    r.p("G4 bleibt damit **FAIL, jetzt aber *unarbitriert***: zwei konvergierte Formulierungen "
        "widersprechen sich um 14–18 dB bei einer Größe, die beide zu berechnen beanspruchen. Weder "
        "eine absolute Übersprechzahl noch die 2-D als Maßstab darf zitiert werden, bis ein "
        "unabhängiger statischer Löser entscheidet. Das ist die nächste Messung, und sie ist bewusst "
        "eine *dritte* Methode statt eines feineren Netzes.")

    r.p("Die dritte Methode wurde gebaut, und sie arbitriert nicht. `tools/check_mutual_capacitance.py` "
        "löst dasselbe 2-D-Problem aus der Feldenergie, `C12 = W11 − W10 − W01`, auf eigenem Netz "
        "und in einer geschlossenen Box, und liest k = −0,0059 (C12 −1,97 pF/m gegen −8,36 aus dem "
        "Ladungsintegral). Sie fällt aber durch ihr eigenes Tor: ein einzelner 3-mm-Streifen kommt "
        "9,7 % über `tools/cross_section_2d.py` heraus (244,1 gegen 222,5 pF/m), und die Box ist "
        "nicht die Ursache — 12, 40 und 80 mm liefern alle 243,8. Ein Fehler von 10 % in den "
        "absoluten Energien kann eine Differenz von 0,8 % nicht überleben, also ist auch ihr "
        "Kopplungsterm nicht zitierbar. Gesichert ist nur das Engere: zwei Finite-Differenzen-"
        "Formulierungen desselben statischen Problems, die sich nur in der Ablesung von C "
        "unterscheiden, widersprechen sich um 4× bei C12. Auch die Referenz ist damit noch nicht "
        "belastbar, und der nächste Schritt ist, den Energielöser durch sein Einzelstreifen-Tor zu "
        "bringen, bevor sein Kopplungsterm gelesen wird.")

    r.p("Dieses Urteil war am Nachmittag falsch, und die Entscheidung kam aus dem Code der Referenz "
        "selbst. `coupled_line.face()` las die Permittivität am *Quellknoten*, und in der "
        "Grenzflächenzeile ist dieser Knoten `εr` — jede Fläche nach oben in die Luft wurde also als "
        "Dielektrikum gezählt. Liest man sie an der Fläche, fällt C11 von 278,1 auf **235,9 pF/m** "
        "gegen Hammerstads 236,2, C12 von −8,36 auf **−2,11** gegen −2,10 des Energielösers und k "
        "von −0,0229 auf −0,0065. Das einzige Tor der Referenz konnte das nicht sehen: bei εr = 1 "
        "tragen Knoten und Fläche dieselbe Zahl.")

    r.p("Der Flächen-Fix brach dann den *anderen* Durchlauf, und dieser zweite Fehler war meiner: "
        "`face()` las `εr` direkt, statt das `vacuum`-Flag zu respektieren, also kam `C_vac` "
        "dielektrisch heraus. Über `L = μ0ε0 inv(C_vac)` war die Induktivität rund 3× zu klein und "
        "die Phasengeschwindigkeit vakuumartig selbst bei εr = 3,66 — die Durchlassphase war halb so "
        "groß wie sie sein sollte. Das einzige Tor der Referenz liegt bei εr = 1, wo Vakuum und "
        "Dielektrikum dieselbe Zahl sind, ist also blind dafür; ein Test prüft jetzt, dass `C_vac` "
        "sich mit εr nicht bewegt.")

    r.p("Mit beiden Durchläufen richtig stimmt der Durchlass in Betrag und Phase bei jeder Länge "
        "(+0,161/+0,646/+2,605 dB und −6,4/−13,3/−31,4° gegen +0,164/+0,649/+2,594 dB und "
        "−6,4/−13,5/−33,4°), und die Kopplungspegel sind:")

    r.table(
        "Kopplungspegel nach beiden Referenz-Korrekturen.",
        ["L", "MoM NEXT", "2-D NEXT", "ΔNEXT", "MoM FEXT", "2-D FEXT", "ΔFEXT"],
        [["6 mm", "−55,81", "−51,26", "−4,55", "−62,60", "−59,22", "−3,38"],
         ["12 mm", "−48,96", "−46,62", "−2,33", "−53,95", "−51,98", "−1,97"],
         ["24 mm", "−42,90", "−42,03", "−0,88", "−43,73", "−42,84", "−0,89"]],
        [1.2, 1.6, 1.6, 1.0, 1.6, 1.6, 1.1])

    r.p("**G4 besteht.** FEXT/NEXT als Verhältnis der Verhältnisse ist **+1,17 / +0,37 / −0,02 dB** "
        "bei 6/12/24 mm, innerhalb des 3-dB-Tors bei allen drei Längen, wo dasselbe Tor gegen das "
        "kaputte Vakuum −6,1/−4,5/−1,0 dB las. Der absolute Rest sind 0,9–4,6 dB und nimmt mit der "
        "Länge ab — Tor und Endbereich, am größten wo die Leitung am kürzesten ist; das Verhältnis "
        "ist auf 1,2 dB flach. Die 50-mm-Platine bei 10 mm liegt bei **−66,1 dB NEXT und −64,7 dB "
        "FEXT**; die eben genannten −72,6/−82,1 dB stammten aus diesem kaputten Vakuum und sind "
        "zurückgenommen.")

    r.p("Die Platine selbst wird jetzt gelöst statt nur referenziert. 50 mm, 0,5 mm breit, 10 mm "
        "Mittenabstand, 1 GHz, Leitungstore, 202 Unbekannte: der Löser liefert **NEXT −65,29 dB und "
        "FEXT −66,70 dB** gegen die korrigierte 2-D mit −66,13 / −64,74 — 0,8 und 2,0 dB Abstand, "
        "Durchlass 0,617 gegen 0,646. Der 4,6-dB-Rest der kurzen Leitung ist bei der Größe der "
        "Platine unter 2 dB gefallen, wie es ein Endeffekt tun soll.")

    r.p("Mit Durchkontakt-Einspeisung ist dieselbe Platine eine andere Komponente. Ein Kontakt pro "
        "Tor (210 Unbekannte) liest **NEXT −51,02 dB und FEXT −48,70 dB**, mit dem Durchlass auf "
        "0,04 dB übereinstimmend (0,6227 gegen 0,6174). Das nackte Kontaktpaar bei 10 mm überträgt "
        "−46,72 dB, also bestimmt bei diesem Abstand die **Einspeisung und nicht die Leitung** die "
        "Untergrenze — 14,3 und 18,0 dB über der Leitungskopplung und innerhalb 5 dB des isolierten "
        "Paares. Die Design-Folge ist direkt: bei 10 mm ist der *Kontakt*-Abstand der Hebel, und der "
        "Leitungsabstand zahlt erst, wenn die Einspeisung besser wird.")

    r.table(
        "Die 50-mm-/10-mm-Platine unter drei Einspeisungen.",
        ["Einspeisung", "NEXT", "FEXT", "Durchlass"],
        [["keine (2-D-Referenz)", "−66,13", "−64,74", "0,646"],
         ["Lumped, volle Breite", "−65,29", "−66,70", "0,617"],
         ["ein Kontakt pro Tor", "−51,02", "−48,70", "0,623"],
         ["nacktes Kontaktpaar", "−46,72", "—", "—"]],
        [3.4, 1.5, 1.5, 1.4])

    r.p("Die De-Embedding-Messung prüfte dann, ob dieser Rest am Tor sitzt. Beide Modelle lassen sich "
        "nach dem Gesamtstrom an einer inneren Ebene fragen — 1 V auf Tor 1, sonst 50 Ω, also dieselbe "
        "Größe auf beiden Seiten. Bei 6 mm stimmt der **treibende** Strom auf **0,06 dB** an jeder "
        "Ebene, während der **gekoppelte** Strom 0,57–0,60 der Referenz beträgt und nach innen nicht "
        "zurückkommt. Der Rest ist damit **nicht torlokal**: er ist ein Faktor 1,75 in der "
        "Gegenkopplung, und das nimmt auch die frühere Aussage „fest additiver Torkopplungsanteil von "
        "−59 dB“ zurück, die aus Beträgen ohne Phase stammte.")

    r.table(
        "Ströme auf inneren Ebenen, 6 mm, 3 mm breit, 1 GHz.",
        ["x", "MoM I1", "2-D I1", "MoM I2", "2-D I2", "ΔI1", "ΔI2"],
        [["1,0 mm", "−33,34", "−33,40", "−92,02", "−87,47", "+0,06", "−4,55"],
         ["3,0 mm", "−33,62", "−33,66", "−99,07", "−93,86", "+0,04", "−5,20"],
         ["5,0 mm", "−33,78", "−33,80", "−100,21", "−96,97", "+0,02", "−3,25"]],
        [1.3, 1.4, 1.4, 1.4, 1.4, 1.1, 1.1])

    r.p("Die volle 4×4 beantwortet dann die Frage, die das 0,646 aufgeworfen hat. In der echten "
        "Streumatrix — 1 V hinter 50 Ω an jedem Tor, `S = 2V − 1` — ist die Platine:")
    r.table(
        "Alle sechzehn S-Parameter, dB, 1 GHz, 2-D-Referenz.",
        ["", "P1 L1-nah", "P2 L2-nah", "P3 L1-fern", "P4 L2-fern"],
        [["P1 L1-nah", "−7,71", "−63,15", "−0,81", "−61,76"],
         ["P2 L2-nah", "−63,15", "−35,15", "−61,76", "−0,00"],
         ["P3 L1-fern", "−0,81", "−61,76", "−7,71", "−63,15"],
         ["P4 L2-fern", "−61,76", "−0,00", "−63,15", "−35,15"]],
        [1.6, 1.5, 1.5, 1.5, 1.5])
    r.p("Die Reziprozität ist 4,4e-16 und jede Spalte summiert `|S|²` zu **1,0000** — es wird nichts "
        "absorbiert. S31 = −0,81 dB ist die 78-Ω-Leitung in 50-Ω-Toren, und S11 = −7,71 dB sind "
        "17 % Reflexion: 0,83 + 0,17 = 1. Die vergrabene L2-Leitung liegt fast exakt auf 50 Ω "
        "(S22 −35 dB, S24 −0,00 dB). Das frühere „Durchlass 0,646“ ist ein Spannungsverhältnis mit "
        "idealer Quelle, eine andere Größe — und kein Verlust. Der Lauf mit Lumped-Tor reproduziert "
        "die Matrix (−6,94 / −62,08 / −0,98 / −63,49 / −29,70 / −0,00); mit Durchkontakten werden "
        "die Kopplungen **−47,85 / −45,53 dB**, während sich S31 und S11 kaum bewegen — die "
        "Einspeisung fügt einen Pfad hinzu und ändert die Leitungen nicht.")

    r.p("Der Test am symmetrischen Paar macht aus dem Rest eine schärfere Aussage. Ein koplanaren "
        "Paar — beide Leiter auf einer Ebene — macht `S11 ± S12` zu einer echten Gleich-/Gegentakt-"
        "Ansteuerung, und beide Modelle können es jetzt: `build_model(coplanar=True)` und die 2-D "
        "bei h2 = 0 (was einen Referenz-Fix brauchte: ein Leiter wurde über seine z-Zeile "
        "identifiziert, zwei Leiter auf einer Zeile waren also einer). Bei 3 mm Streifen, 2 mm "
        "Spalt, b 0,508 mm, 1 GHz ist das Verhältnis der Eingangsimpedanzen Gegentakt/Gleichtakt "
        "**0,99616 bei 6 mm und 0,90433 bei 45 mm** für die 2-D und **1,00239 / 1,10526** für den "
        "Löser. Die 2-D legt die Gegentaktmode unter die Gleichtaktmode, wie es sein muss "
        "(C_odd > C_even); der Löser legt sie darüber. Beide sind reziprok auf 1e-13 und unitär, das "
        "ist also kein Rauschen — die Formulierungen widersprechen sich im *Vorzeichen* der modalen "
        "Aufspaltung, derselbe Effekt wie die +10 dB NEXT auf der Durchkontakt-Platine.")

    r.p("Das Vorzeichen wurde dann ohne stehende Welle geprüft. `tools/check_mutual_sign.py` liest "
        "die Leerlauf-Übertragungsimpedanz `Z = z0 (I + S)(I − S)⁻¹`, also Leitung 1 treiben und die "
        "Spannung auf Leitung 2 lesen. Bei 6 mm, 1 GHz: die 2-D liefert Z21 = −j0,968 Ω (arg −90°), "
        "der Löser −0,185 + j0,429 Ω (arg +113°). Für eine negative Gegenkapazität muss "
        "`Z21 = (1/jω)(C⁻¹)21` **negativ imaginär** sein — der Kopplungsterm des Lösers hat also das "
        "entgegengesetzte Vorzeichen. Die 2.5D-S-Matrix ist zudem um 1,6e-3 nicht unitär (physikalische "
        "Abstrahlung), was die Torgenauigkeit begrenzt; bei 45 mm, wo die Aufspaltung 10 % beträgt, "
        "kann Abstrahlung das Vorzeichen nicht erklären.")

    r.p("Das Vorzeichen hatte dann eine Ursache, und sie war unsere. Die Torlast steht als `+Z0` in "
        "der Diagonale, die Knotengleichung ist also `V + Z0 I = Quelle` und an **jedem passiven Tor** "
        "gilt `V = −Z0 I`; der Code las `+Z0 I`, an vier Stellen. Damit wird die "
        "10-MHz-Übertragungsimpedanz **+5,246e-3** gegen +9,178e-3 der Referenz (beide −90,0°), die "
        "S-Matrix ist auf **7,3e-13** unitär, und die koplanare Gleich-/Gegentakt-Aufspaltung stimmt "
        "bei 45 mm auf **0,05 %** (0,90476 gegen 0,90433). Alle veröffentlichten Beträge bleiben "
        "gleich — der Fehler drehte nur die Vorzeichen der Nebendiagonalen —, und was bei 6 mm bleibt, "
        "ist der 1,75×-Endbereich der kurzen Leitung, nicht die Kopplung.")

    r.p("Der Rest der kurzen Leitung hat sich dann selbst identifiziert. Über eine Längenserie ist "
        "die komplexe Differenz `S21(2-D) − S21(Löser)` **−55,93 / −55,51 / −59,47 dB** bei 6 / 12 / "
        "24 mm — sie bewegt sich nicht, während die Kopplung selbst um 9 dB wächst; sie ist also ein "
        "fester Term und kein Kopplungskoeffizient. Verdoppelt man den Torabstand von 5 auf 10 mm, "
        "fällt sie auf **−67,36 dB** (11,4 dB, also 1/d²), und die Phase bleibt bei 76,1° gleich: es "
        "ist der direkte Pfad zwischen den beiden Abschlüssen, für den das Leitungsmodell keinen Term "
        "hat. Die Leitungskopplung ist richtig; das Torpaar liegt bei −56 dB bei 5 mm und ist "
        "vernachlässigbar, sobald die Leitung lang ist.")

    r.p("Der Mehrschicht-Kern hat seinen ersten messbaren Schritt gemacht. `two_point_spectral` wertet "
        "den Vier-Bild-Transfer jetzt in **jeder** Schicht aus, aus den Reflexionen an den beiden "
        "Flächen dieser Schicht, und `spectral` ist der Fall `layer = 0`, der dorthin delegiert. Die "
        "Tore aus ADR 0008: **exakte Regression** gegen den alten Kern 0.0 (Bit für Bit, über "
        "propagierende und evaneszente k), **Reziprozität** 0.0 auf einem Zwei-Material-Stapel mit "
        "beiden Punkten vergraben, **homogene Reduktion** 1,06e-14. Das erste `_down_admittance` gab "
        "den Kurzschluss-Eingang der letzten Schicht statt der Grenzfläche zurück, und die Regression "
        "fand es bei 7,8e305 — deshalb kommt Stufe 1 vor jeder Physik. Die **schichtübergreifende** "
        "Form, also die L1-nach-L2-Kopplung, die eine Platine braucht, existiert jetzt und ist "
        "abgesichert: Reziprozität 1,9e-15 (TM) und 1,5e-15 (TE) über eine 3,66/9,8-Grenzfläche, "
        "homogene Reduktion 7e-15. Das entscheidende Kriterium für TM war die Konstanz von `p·W` über "
        "die Grenzfläche: die Feld-Admittanz `ωε/kz` ergibt 0,059/0,357/1,11 bei kr = 0,5/2/8 k0, die "
        "des Potentials `ε·kz` ist auf 1e-6 konstant. Der Ladungskern setzt daher überall "
        "`(φ, ε ∂φ/∂z)` fort — spektral und räumlich. Die erste Messung war ein **falsch negatives "
        "Ergebnis**: nur den spektralen Pfad umzuschalten ließ die Platine unverändert, weil der "
        "Solver über die räumliche Transformation läuft. Mit beiden Hälften liest die 4x4 bei "
        "50 mm / 10 mm (Transfer-Konvention, 1 GHz) NEXT / FEXT −66,52 / −64,20 dB statt "
        "−65,29 / −66,70; gegen die 2-D-Referenz (−67,06 / −65,66) ist NEXT 1,8 → 0,5 dB näher und "
        "FEXT 1,0 → 1,5 dB weiter weg. Die Anpassung ist nicht der Grund, sie zu behalten: die "
        "beiden Kerne widersprachen sich vorher, und ein nicht reziproker Kern kann nicht richtig "
        "sein. **Tor 4 besteht**: ein Streifenleitungs-Stub auf L2, über einen Durchkontakt gegen "
        "die L3-Masse kurzgeschlossen, liest +j15,16 / +j37,42 / +j93,74 Ω bei 10 / 20 / 30 mm "
        "gegen das analytische j Z0 tan(βl) = +j14,65 / +j35,73 / +j89,67 — 3,5 / 4,8 / 4,5 %, "
        "rein reaktiv auf 1,7e-6 Ω. Die schichtübergreifende *räumliche* Transformation ist "
        "ebenfalls geschrieben — u/v in der Quellschicht normiert, sodass jede Exponentialfunktion "
        "ein Abstand ist und der Tail nicht mehr überläuft (eine Schicht stimmt mit den "
        "validierten Pfaden auf 1e-10 überein, zwei Buchhaltungsschichten mit einer Platte auf "
        "1e-10, Reziprozität über die Grenzfläche 4,5e-7). Die Quadratur ist jetzt auch gebuckelt: "
        "ein k-Gitter pro Aufruf mit einem gestückelten J0(k r)-Außenprodukt, 9 s pro Ebenenpaar "
        "statt der 14 Minuten für neun, und die beiden Reihenfolgen jedes Paars werden gemittelt, "
        "sodass der tabellierte Kern an seinen Knoten auf 1e-13 symmetrisch ist. Der Job-Pfad "
        "**akzeptiert daher ein zweites Dielektrikum**: der 2-Schicht-4-Tor-Job läuft in etwa 50 s "
        "(Residuum 7,5e-10, Spaltenleistung 0,99999995). Seine S-Matrix behält einen "
        "Interpolationsrest von 8,6e-7 — die beiden Richtungen speichern den Überschuss gegen ihren "
        "eigenen Direktterm — im Test auf 1e-6 festgehalten statt weggeglättet. "
        "**Unabhängiges Tor**: dieselbe Zwei-Material-Geometrie gegen den 2-D-Finite-Differenzen-"
        "Querschnitt mit stückweiser Permittivität liest NEXT 0,07 dB, FEXT 0,78 dB, S11 0,75 dB "
        "und Durchgang 1,36 dB bei 20 mm / 1 GHz — NEXT liegt innerhalb einer Zehntel dB, FEXT "
        "innerhalb 0,8 dB, und der Durchgang trägt dieselbe Quasi-TEM/MoM-Impedanzlücke wie die "
        "Ein-Material-Platine.")

    r.p("Das Durchkontakt-Tor war der Blocker, und es ist jetzt **ein Durchkontakt, verschweißt mit "
        "jeder Zeile des Streifenendes** — ein Kirchhoff-Knoten, `I_via = Σ I_k`, also ein Pad mit "
        "einem Kontakt darauf — statt eines Kontakts pro Zeile. Der Zaun wanderte um 6,5 dB unter "
        "Verfeinerung, weil er Metall hinzufügt; der Knoten wandert 1,0–1,5 dB: NEXT −66,08 → "
        "−65,02, FEXT −55,97 → −54,46, Durchlass 1,0256 → 1,0264 bei 6 mm. Das Lumped-Tor wandert "
        "−55,81 → −55,48 und −62,60 → −62,03. Zwei echte Einspeisungen, beide konvergiert, 10 dB "
        "auseinander bei NEXT, mit dem Durchlass auf 0,4 % — die Einspeisung ist Teil der Antwort. "
        "Ein nacktes Kontaktpaar im Abstand von 5 mm überträgt −41,95 dB, dieselbe Größenordnung wie "
        "die Leitungskopplung bei 6 mm, also addieren oder tilgen sich die beiden Pfade.")

    r.p("Tor der Wahl ist das **Lumped-Tor Streifen-zu-Masse**: ein Zweitor-Element vom Streifenende "
        "zur Masseebene, genau das, was die Toranforderung verlangt, und das treuere der beiden. "
        "Damit und mit beiden korrigierten Referenz-Durchläufen besteht G4 bei allen drei Längen "
        "(+1,17/+0,37/−0,02 dB, Tabelle oben); der absolute Rest sind 0,9–4,6 dB und wächst, je "
        "kürzer die Leitung ist — das ist Tor und Endbereich.")

    r.h2("13.15", "Das Z0-Tor öffnet sich wieder: das Querprofil war der Hebel")

    r.p("Der Bericht widersprach sich selbst. Das Abnahme-Register behauptete `+1,2 %` bei 8 Zellen "
        "pro Höhe *mit freiem Querprofil*, während `check_microstrip_z0.py` dieselben 96,5 Ω als "
        "\"nicht reproduzierbar\" bezeichnete und 3,3 % meldete, mit einem Rest, der sich nicht "
        "verfeinerte. Beides war ehrlich aufgeschrieben; nur eines war auf dem aktuellen Default "
        "gemessen.")

    r.p("Ein erneuter Lauf bei fester Breite von 0,4 mm entscheidet es. Eine **gerade** Zeilenzahl "
        "kann das Profil überhaupt nicht testen: bei einem symmetrischen Streifen ist ein gerades "
        "Profil auf `[a, a]` beschränkt, also auf das gleichförmige, und zwei Zeilen bewegen `C'` um "
        "0,07 %. Die erste echte Freiheit sind vier Zeilen, `[a, b, b, a]`, und sie heben `C'` von "
        "0,948 auf 0,971 von Hammerstad und `Z0` von 98,64 auf **96,54 Ω (+1,2 %)**. Die "
        "Rücknahme war unter `--uniform` gemessen, dem Default vor dem 30.10.2026.")

    r.p("Dass die restlichen 2,9 % Auflösung sind und kein Messartefakt, entscheidet der "
        "unabhängige Querschnitt: bei 60 Zellen über den Streifen liefert der "
        "Finite-Differenzen-Löser `C' = 60,88 pF/m` gegen Hammerstads 61,13 (−0,40 %) und die "
        "59,32 des Modells bei vier Zeilen (−2,9 %). Die Kosten der Schließung sind der Grund, "
        "warum sie offen bleibt: vier Zeilen kosten bereits 620 s für das Zwei-Längen-Paar, und "
        "für die 0,4 % des FD braucht es rund 15× so viele Unbekannte. Das Tor wird deshalb beim "
        "Vier-Zeilen-Netz zitiert, mit dem Rest ausdrücklich daneben.")

    r.h2("13.16", "Der FFT-Operator besteht G1, und der O(N²)-Aufbau verschwindet")

    r.p("Der FFT-Pfad lag bereits im Baum, war aber nur am Freiraum-Kern auf einer 6 × 5-Platine "
        "getestet. Gegen den geschichteten Mikrostreifen-Kern und das dichte Produkt:")

    r.table("ADR-0012-Gate G1: FFT-Matvec gegen das dichte Produkt, geschichteter Kern, 1 GHz.",
            ["Netz", "Unbekannte", "dichte Montage", "Tabellenaufbau", "Matvec dicht / FFT", "Fehler"],
            [["10 × 6", "104", "83,9 s", "1,2 s", "0,19 / 0,34 ms", "5,4e-16"],
             ["20 × 12", "448", "686,5 s", "3,8 s", "0,62 / 0,47 ms", "2,4e-15"]],
            [2.0, 2.2, 3.2, 3.0, 3.6, 2.4])

    r.p("**G1 hält exakt** — 5e-16, nicht die 0,1 %, die das Gate zuließ. Die entscheidende Zahl ist "
        "aber nicht der Matvec, sondern der **Tabellenaufbau: 180× billiger als die dichte Montage** "
        "bei 448 Unbekannten. Die Kosten einer Montage liegen im Aufbau von `Z`, den der FFT-Pfad "
        "nie macht. Zwischen den beiden Punkten wachsen die Unbekannten um 4,3×, die dichte Montage "
        "um 8,2× (`N²`), die Tabelle um 3,2× (`N`) und der FFT-Matvec um 1,4× (`N log N`); der "
        "Punkt, an dem der Matvec BLAS überholt, liegt zwischen 104 und 448 Unbekannten. Offen "
        "bleibt die Lösung — die Iteration und ihre Vorkonditionierung —, also die offene Hälfte "
        "von Gate 4.")

    r.p("Diese Hälfte ist jetzt gemessen, und sie schließt sich gegen die Vorkonditionierung. Bei "
        "**3 910 Unbekannten** (50 × 40 mm bei 1 mm Zellen) dauert der Tabellenaufbau 44,5 s und "
        "restartetes GMRES löst in **2,41 s** — 47 s insgesamt, gegen rund 46 h extrapolierter "
        "dichter Montage. Die Vorkonditionierung macht es in dieser Größe *schlechter*: GMRES mit "
        "einem 5 × 5-Nahfeldband braucht 11,1 s, mit 7 × 7 16,0 s, weil die Band-LU pro Iteration "
        "`O(N·band²)` kostet gegen einen `O(N log N)`-Matvec. Bei 104 Unbekannten senkte dasselbe "
        "Band BiCGStab von 563 auf 68 Iterationen (8,3×), das 2× des Gates war also erfüllt — aber "
        "die Iterationszahl war der falsche Maßstab und die Zeit der richtige. Zwei Fehler starben "
        "dabei: `build_tables` rief nie `prepare` auf, sodass eine 10 × 6-Tabelle 568,9 s statt "
        "14,3 s brauchte, und das als endgültig notierte „3 × 3 macht es schlechter“ war schlicht "
        "ein zu schmales Band.")

    r.p("Mehrlagig ist erledigt, und es trägt eine Falle, die einen Absatz verdient. `build_tables` "
        "füllt eine Offset-Tabelle für **jedes geordnete Ebenenpaar**, reziprok auf 1e-12; "
        "`FFTOperator` summiert jetzt eine Faltung pro Paar über Gitter pro Ebene und trifft die "
        "dichte Zwei-Ebenen-Matrix auf **5e-16 in allen vier Blöcken**. Die Falle: zwei Ebenen "
        "können eine Zelle teilen, also enthält das Zellindex-Array Duplikate, und "
        "`grid[zelle] = ...` ist ein Scatter, bei dem eine Ebene die andere überschreibt — gemessen "
        "6e-4 in den gleich-Ebenen-Blöcken, während die Kreuz-Blöcke exakt aussahen. Genau diese "
        "Asymmetrie schickt einen an die falsche Stelle. Die Lösung ist `np.add.at` für den "
        "Mehr-Ebenen-Pfad; der Ein-Ebenen-Pfad behält die direkte Zuweisung, weil er keine "
        "Duplikate hat.")

    r.p("Auch die Tore liegen auf dem Pfad. Mit dichten Kreuz- und Vertikalblöcken und der "
        "Schweißung darum herum trifft der FFT-Block-Matvec den dichten auf **8,7e-16**, und "
        "BiCGStab darauf trifft die direkte Lösung auf **4,2e-8** (Residuum 7,7e-12, `cond = 1,9e4`, "
        "811 Iterationen) bei einem Zwei-Ebenen-Patch mit zwei Vias. Der Lösungsfehler ist durch die "
        "Konditionierung begrenzt, nicht durch den Matvec; das Werkzeug prüft deshalb das Residuum "
        "und berichtet den Fehler, statt eine Toleranz zu justieren, bis es passt.")

    r.h2("13.17", "Der aktuelle Stand (2026-11-07)")
    r.p("Die Job-Datei (ADR 0013) ist jetzt die Integrationsgrenze: eine JSON-Aufgabe hinein, "
        "eine Touchstone-Datei und ein JSON-Bericht hinaus. Der Bericht trägt Zellgröße, "
        "Zellzahl, Unbekannte, GMRES-Residuum, Reziprozität und Spaltenleistung; eine "
        "Ablehnung ist ein `JobError` mit einem Grund vor der Assemblierung. Die Hülle "
        "akzeptiert rechteckiges Kupfer auf jeder Lage, auch innere Inseln (ein Hairpin-Arm, "
        "ein Resonator, ein offener Stich); Terminals entstehen nur dort, wo ein Tor sie "
        "braucht, sodass ein Band ohne Tor kein Terminal hat und sein fernes Ende ein "
        "Leerlauf ist. Ein Tor braucht ein Band an der Gebietskante und sein `x_mm` an dieser "
        "Kante; ein Tor ohne eines davon wird abgewiesen. `tests/test_job.py` fixiert den "
        "Vertrag in vierzehn Tests.")
    r.p("Der Coupon-Fluss ist in vier Phasen umgesetzt: ein Stackup-Rechner, ein Verlustmodell, "
        "ein Coupon-Frontend und ein Zwei-Linien-De-Embedding. Die Korrelation gegen "
        "`ems_msl.csv` benutzt die 19.9-mm-Struktur, die `validation/reference/README.md` "
        "herleitet (15-mm-Leitung plus ~2.4 mm Einspeisung an jedem Ende). Bei 1/2/5 GHz "
        "nach der Nested-Table-Änderung (Abschnitt 13.20): `|dS11|` = "
        "0.0299/0.0277/0.0298, `|dS21|` = -0.003/0.002/0.019 dB, `|dphase|` = "
        "0.68/1.48/2.88 Grad, alle innerhalb der Gates 0.05 / 0.5 dB / 5 Grad; der "
        "Phasenrest ist das `eps_eff` der Referenz (etwa 2.94) gegen das des Coupons (2.83). "
        "Der Multi-Frequenz-Job-Fehler ist behoben: `build(job, freq_hz=...)` baut bei jeder "
        "Frequenz neu zusammen, und `test_job.test_sweep_matches_a_single_frequency` fixiert "
        "den 2-GHz-Punkt.")
    r.p("Das offene Ende wird mit `tools/check_open_stub.py` an einem einportigen Stich "
        "gemessen, demselben konzentrierten Linientor, das der Coupon benutzt, bei 1 GHz: der "
        "15-mm-Stich liest `Zin = -95.6655j` Ohm gegen `-95.9890j` (effektive Verlängerung "
        "+0.042 mm); der 44.5-mm-Viertelwellenstich resoniert bei 0.99864 GHz gegen "
        "1.00073 GHz, -0.21 % (1-%-Gate). Der frühere 11.24-GHz-Punkt vom 2026-10-31 war ein "
        "`|Gamma|`-Scan auf der modalen Ebene, kein angepasstes S-Parameter-Tor; er ist nicht "
        "der Beleg für das Gate.")
    r.p("Die Via-Basis ist für `h/R >= 0.5` gültig und weist feinere Segmentierungen sowohl "
        "in `ZSegment` als auch im Job ab; der gültige Bereich stimmt auf 2 % überein. Ein "
        "Multi-Dielektrikum-Via ist zurückgestellt (ADR 0014), nicht angenähert: die vertikale "
        "Mixed-Potential-Matrix hebt sich noch bei etwa 1e4 auf. Der Via-Übergang mit lokaler "
        "Masseöffnung (dem Antipad) bleibt außerhalb des Kerns; die Via-Hälfte von Gate 7 ist "
        "aus diesem genannten Grund offen. Der Hairpin-Schritt 1 ist in Abschnitt 13.18 "
        "gemessen, der U-Bogen in Abschnitt 13.21 und die gekoppelte Speise in "
        "Abschnitt 13.22.")

    r.h2("13.18", "Der Hairpin-Schritt 1: gekoppeltes Paar mit offenen Enden (2026-11-07)")

    r.figure(f("fig12-hairpin.png"),
             "Der erste Hairpin-Schritt. (a) Zwei 0.5-mm-Leitungen, 0.5 mm Abstand, 15 mm "
             "lang, beide bei x = 0 gespeist und bei x = 15 mm offen. (b) Die gemessenen "
             "Gate-Abstände bei 1 GHz: |dS11| = 0.0368 (0.74 des 0.05-Gates), |dS21| = "
             "0.0046 (0.09), |dphase| = 2.11 Grad (0.42 des 5-Grad-Gates). Der volle "
             "U-Bogen ist nicht Teil dieses Schritts und wird nicht behauptet.", 16.4)

    r.p("Der Hairpin ist ein U-förmiger Resonator, der über eine gekoppelte Leitung "
        "gespeist wird. Vor dem U selbst mussten zwei Eigenschaften gelten: das ferne Ende "
        "eines inneren Streifens ist ein echter Leerlauf (ADR 0013), und zwei gekoppelte "
        "Leitungen mit offenen Enden reproduzieren die Kopplung. Das einportige offene Ende "
        "ist separat geprüft (0.99864 gegen 1.00073 GHz, -0.21 %, Abschnitt 13.17); dieser "
        "Abschnitt ist das zweite Gate.")

    r.p("Die Geometrie sind zwei 0.5-mm-Leitungen, 0.5 mm Abstand (Mitte-Mitte 1.0 mm), "
        "15 mm lang, auf 0.254 mm RO4350B (eps_r 3.66), Zelle 0.25 mm. Beide nahen Enden "
        "werden bei x = 0 vom Linien-Tor des Jobs gespeist; beide fernen Enden sind bei "
        "x = 15 mm offen. Der Job hat 360 Unbekannte und ein Residuum von 6.37e-10. Die "
        "unabhängige Referenz ist das 2-D-Modell in tools/coupled_line.py mit dem neuen "
        "s_open_2port: dieselbe Finite-Differenzen-Kapazitätsmatrix und Mehrleiterleitung, "
        "aber mit I(L) = 0 an beiden fernen Enden. Sie teilt keinen Code mit dem Löser. Die "
        "2-D-Matrix ist C11 105.053 pF/m, C12 -3.563 pF/m, Cm/C11 3.39e-2, ein stark "
        "gekoppeltes Paar.")

    r.table(
        "Gekoppeltes Paar mit offenen Enden bei 1 GHz. Die 2-D-Referenz ist quasi-TEM und "
        "hat einen idealen Leerlauf und keinen Einspeisepunkt; der Job hat die "
        "Leerlauf-Feldüberhöhung und die Einspeisung. Die Differenzen sind die gemessene "
        "Vergleichsgröße, kein angepasster Offset.",
        ["Größe", "2-D-Referenz", "Job", "Differenz"],
        [
            ["`S11`", "+0.539707 - 0.841520j", "+0.570378 - 0.821159j", "0.0368"],
            ["`S21`", "+0.019928 + 0.012781j", "+0.015738 + 0.010931j", "0.0046"],
            ["`S11`-Phase", "-57.34 Grad", "-55.23 Grad", "2.11 Grad"],
            ["gerade `S11+S21`", "1.000000, -55.97 Grad", "1.000000, -54.12 Grad",
             "Phase 1.85 Grad"],
            ["ungerade `S11-S21`", "1.000000, -58.68 Grad", "1.000000, -56.31 Grad",
             "Phase 2.37 Grad"],
        ],
        [3.2, 4.6, 4.6, 3.0],
        "Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 Grad`: BESTANDEN (0.0368, 0.0046, "
        "2.11 Grad). Die Gerade/Ungerade-Aufspaltung ist 2.71 Grad in der 2-D und 2.20 "
        "Grad im Job: die Kopplung wird reproduziert, während die gemeinsame Phase die "
        "Differenz trägt.")

    r.p("Der U-Bogen ist in Abschnitt 13.21 gemessen und die gekoppelte Speiseleitung "
        "in Abschnitt 13.22; eine gerundete/breitbandige Biegung und eine stärker "
        "koppelnde Geometrie bleiben der nächste Schritt und werden nicht behauptet. "
        "Werkzeug: `tools/check_open_coupled.py`; Entwurfsnotiz: "
        "`docs/notes/hairpin.md`.")

    r.h2("13.19", "Tempo, adaptives Sampling und die CLI-Schalter (2026-11-07)")

    r.p("Drei Ergänzungen machen den Löser billiger zu bedienen, ohne seine "
        "Standardantwort zu ändern. Die direkte kleine Lösung und der prozessparallele "
        "Sweep wurden zuerst gemessen; adaptives Sampling und die CLI-Schalter folgten. "
        "Alle drei sind optional: ein einfaches `run` löst weiterhin die explizite "
        "`sweep.f_hz`-Liste und schreibt denselben Bericht.")
    r.p("`FFTPortSolver` kann den belasteten Operator explizit aufbauen und "
        "LU-faktorisieren; die Faktorisierung wird für die Torantriebe wiederverwendet. "
        "`solver.direct_max` (Standard 256) wählt diesen Pfad. Die "
        "138-Unbekannte-Grundlinie liefert dasselbe S wie das neu gestartete GMRES auf "
        "**< 1e-9**. Die Schwelle ist gemessen: die Matrix des 534-Unbekannte-44.5-mm-"
        "Stichs braucht 534 Matvecs und dauerte länger als GMRES, daher bleiben dieser "
        "Fall und das 360-Unbekannte-Koppelpaar iterativ. Der direkte Pfad ist für kleine "
        "Systeme gedacht, kein Ersatz für den Krylow-Pfad.")
    r.p("`run_job(..., workers=N)` und `run ... --workers N` legen die unabhängigen "
        "Frequenzen in einen Prozesspool; jeder Arbeiter ist auf einen BLAS-Thread "
        "festgelegt. Die Ergebnisreihenfolge ist die Job-Reihenfolge, und die "
        "Zwei-Frequenz-S-Matrix stimmt mit dem sequenziellen Lauf auf **1e-12** überein "
        "(`test_job.test_parallel_sweep_matches_sequential`). CLI und CI bleiben "
        "standardmäßig bei einem Arbeiter.")
    r.p("Der adaptive Sweep behandelt `sweep.f_hz` als Startgitter: er löst jeden "
        "Mittelpunkt, vergleicht ihn mit der komplexen linearen Interpolation der "
        "Endpunkte, halbiert Intervalle über `tol` und halbiert ein Resonanzintervall über "
        "`Q = 50`; `max_points` (201) und `min_step_hz` beenden die Schleife. Das Ergebnis "
        "meldet `converged` und `max_error`; ein gedeckelter oder nicht konvergierter Lauf "
        "sagt das. Der glatte synthetische Fall konvergiert; der schmale Pol und der "
        "Maximalpunkt-Fall sind als nicht konvergiert geprüft, nicht versteckt "
        "(`tests/test_sweep.py`, 6 Tests). `run --adaptive` wählt das Verfahren; `sweep` "
        "ist immer adaptiv; ein `sweep.adaptive`-Block im Job liefert Vorgaben, CLI-Flags "
        "überschreiben sie.")

    r.table(
        "CLI-Schalter aus diesem Schnitt. Kein Schalter ändert den Standardpfad `run`; "
        "die Tabelle ist der Vertrag, den die Tests fixieren.",
        ["Schalter", "Verhalten"],
        [
            ["`--check` / `--dry-run`", "Job bauen/prüfen; Bericht drucken; kein "
             "Touchstone; Rückgabecode 2 bei Ablehnung"],
            ["`--quiet` / `--summary`", "Bericht-JSON unterdrücken / eine Zeile mit Toren, "
             "Frequenzen, maximalem Residuum und Adaptiv-Status"],
            ["`--f-min/--f-max/--n-points`, `--freqs`", "geometrischer oder expliziter "
             "Frequenz-Override"],
            ["`--z0`, `--direct-max`", "Override der Tor-Referenzimpedanz und der "
             "Direktlöser-Schwelle"],
            ["`--cache` / `--resume`", "S-Cache pro (Job, Frequenz); der Schlüssel "
             "schließt `sweep` aus und enthält das effektive `z0`/`direct_max`"],
            ["`--plot`", "S-Parameter-PNG nach dem Lauf schreiben"],
            ["`--batch`", "mehrere Job-Dateien; `--out-dir`, `--plot-dir`"],
            ["`--progress` / `--verbose`", "Zeilen pro Frequenz auf stderr"],
            ["`run --adaptive`, `--tol`, `--q-max`, `--max-points`, `--min-step`",
             "optionaler adaptiver Sweep und seine Regler"],
            ["`--version`", "Paketversion"],
        ],
        [4.8, 10.6],
        "`tests/test_cli.py` fixiert zehn Schalter/Kombinationen, einschließlich "
        "`batch --check` und der 75-Ohm-Cache-Isolation; "
        "`test_job.test_cli_adaptive_flag_and_sweep` fixiert den adaptiven CLI-Pfad.")

    r.p("Der Fehlerbericht gehört zum Ergebnis. Der erste Volllauf dieses Schnitts "
        "(391 Tests, 2277.6 s) scheiterte an `test_cli_adaptive_flag_and_sweep`: der "
        "CLI-Umbau las `run --adaptive`, verlor das Flag aber vor dem Aufruf, sodass der "
        "Lauf still nur die zwei Startfrequenzen benutzte; `sweep` akzeptierte `--tol` "
        "nicht. Dieselbe Durchsicht fand, dass `batch --check` ein fehlendes `args.job` "
        "dereferenzierte und dass der Cache-Schlüssel das effektive `z0` ignorierte, "
        "sodass `--z0 75 --resume` 50-Ohm-Daten hätte umetikettieren können. Alle drei "
        "sind behoben und geprüft; der Wiederholungslauf ist die 430-Test-Suite in "
        "Abschnitt 11.1. Das Standardergebnis hat sich nicht geändert, und der "
        "Hairpin-/U-Bogen-Status aus Abschnitt 13.18 ist unverändert.")

    r.h2("13.20", "Die verschachtelte Kerntabelle (2026-11-07)")

    r.p("Das Profil des 15/25-mm-Coupons bei 1 GHz legte **44.9 s der 49.3 s "
        "Assemblierung** in `prepare`, davon **34.9 s** in `plane_reflections`, einmal "
        "pro Radius. Die Interface-Schleife machte drei Reflexionsdurchläufe pro Radius, "
        "einer davon ein ungenutzter nicht-skalarer TM-Durchlauf. Die radiale Tabelle war "
        "nicht die Doppelung, die die frühere Notiz annahm: die 15- und 25-mm-Gitter "
        "unterscheiden sich, ein gemeinsamer Cache hätte höchstens ein Präfix der Radien "
        "getroffen.")
    r.p("`_spatial_interface_nested` legt den evaneszenten Schritt auf `_FAST_DS` fest "
        "und baut ein globales k-Gitter; jedes Radiusgitter ist ein Präfix, sodass TE und "
        "skalares TM einmal ausgewertet und geschnitten werden, und nur `J0(k r)` pro "
        "Radius bleibt. `spatial` und `_spatial_interface_loop` bleiben als "
        "Per-Radius-Referenz erhalten.")

    r.table(
        "Verschachtelte Interface-Tabelle gegen die Per-Radius-Referenz, 15/25-mm-Coupon "
        "bei 1 GHz, 0.25-mm-Zelle. Die Zeiten sind Wanduhr auf dem i9; die Kerne sind auf "
        "ihre eigene Skala normiert, damit Interferenznullen das Gate nicht setzen.",
        ["Größe", "Per-Radius", "Verschachtelt", "Gate"],
        [
            ["Tabellenaufbau, 25-mm-Domäne", "34.6 s", "2.4 s (14.6x)",
             "in CI nicht gemessen"],
            ["15-mm-Coupon-Lauf (Bau + Lösen)", "51.2 s", "18.8 s (2.7x)",
             "in CI nicht gemessen"],
            ["`GA` gegen Referenz", "-", "8e-12 der Skala", "1e-9"],
            ["`Gq` gegen Referenz", "-", "1.3e-4 der Skala", "5e-4"],
            ["6-mm-Viertor-Coupon, max. Betrag `dS`", "-", "< 5e-5", "5e-5"],
            ["volle Suite, 392 -> 448 Tests", "2695 s", "aktuelle Suite", "CI-Gate"],
        ],
        [4.6, 3.0, 4.2, 4.0],
        "Die Änderung ist eine Quadraturänderung, keine Identität; sie hat eigene Kern- "
        "und Ende-zu-Ende-Gates, statt in den exakten Referenzpfad gefaltet zu werden.")

    r.p("Die volle Coupon-Korrelation wurde bei 1/2/5 GHz wiederholt: `|dS11|` = "
        "0.0299/0.0277/0.0298, `|dS21|` = -0.003/0.002/0.019 dB, `|dphase|` = "
        "**0.68/1.48/2.88 Grad**, alle innerhalb 0.05 / 0.5 dB / 5 Grad. Die Phase "
        "verschob sich von 0.62/1.23/3.17 Grad: das Zwei-Linien-De-Embedding verstärkt "
        "die Kernänderung, daher werden die neuen Werte festgehalten statt übernommen. "
        "Das widerruft das frühere Urteil über `_spatial_interface_binned` (4.2x bei "
        "2e-4 war es nicht wert); 14.6x bei 1.3e-4 ist es, mit dem Ende-zu-Ende-Gate. "
        "Der exakte gemeinsame 15/25-Tabellencache wurde nicht ausgeführt: nach "
        "Radiuszahl sind es etwa 1.2x (6667 gegen 8000 Radien), daher ersetzt die "
        "verschachtelte Tabelle ihn. Der verschachtelte Pfad deckt das Interface-Paar "
        "ab; Innen- und beliebige Lagenpaare waren bereits pro Aufruf vektorisiert.")

    r.h2("13.21", "Der Hairpin-U-Bogen bei 1 GHz (2026-11-07)")

    r.figure(f("fig13-ubend.png"),
             "Der Hairpin-U-Bogen. (a) Zwei 0.5-mm-Arme, 0.5 mm Abstand, 15 mm lang, bei "
             "x = 15 mm durch einen rechten 0.5-mm-Steg verbunden; beide nahen Enden "
             "werden gespeist. (b) Die gemessenen Gate-Abstände bei 1 GHz: |dS11| = "
             "0.0369, |dS21| = 0.0312, |dphase| = 1.82 Grad gegen 0.05 / 0.05 / 5 Grad. "
             "Der Bogen ist rechtwinklig, nicht gerundet; nur 1 GHz ist geprüft.", 16.4)

    r.p("Das Paar aus Schritt 1 wird bei `x = L` durch einen vertikalen Kupfersteg der "
        "Breite `w = 0.5 mm` verbunden, sodass die beiden Arme und der Steg ein "
        "U-förmiger Leiter sind. Der Job hat 374 Unbekannte und ein Residuum von "
        "5.48e-10. Die unabhängige Referenz ist `s_connected_2port` in "
        "`tools/coupled_line.py`: dieselbe 2-D-Kapazitätsmatrix und Mehrleiterleitung, "
        "aber mit einem schwebenden Knoten an den fernen Enden (`V1 = V2`, "
        "`I1 + I2 = 0`), dem Grenzfall einer Biegung der Länge null. Sie teilt keinen "
        "Code mit dem Löser.")

    r.table(
        "U-Bogen gegen die Referenz mit schwebendem Knoten bei 1 GHz. Der rechte Winkel "
        "des Jobs hat eine endliche Breite, die die Referenz nicht modelliert; die "
        "Differenz ist die gemessene Vergleichsgröße, kein angepasster Offset.",
        ["Größe", "2-D-Referenz", "Job", "Differenz"],
        [
            ["`S11`", "+0.022151 + 0.014143j", "+0.054244 + 0.032255j", "0.0369"],
            ["`S21`", "+0.537472 - 0.842872j", "+0.510084 - 0.857806j", "0.0312"],
            ["`S11`-Phase", "+32.56 Grad", "+30.74 Grad", "1.82 Grad"],
            ["`S21`-Phase", "-57.47 Grad", "-59.26 Grad", "1.79 Grad"],
        ],
        [3.2, 4.6, 4.6, 3.0],
        "Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 Grad`: BESTANDEN (0.0369, 0.0312, "
        "1.82 Grad). Unitariät 4.6e-7, Reziprozität 1.4e-13, Spaltenleistung 1.000000.")

    r.p("Das Gate gilt bei 1 GHz. Bei 2 GHz liest der Job `|dS21|` 0.0549 und `dphase` "
        "3.15 Grad; bei 5 GHz `|dS11|` 0.0971, `|dS21|` 0.1102, `dphase` 6.36 Grad, "
        "außerhalb des 1-GHz-Gates. Der rechte Winkel ist nicht breitbandig "
        "beansprucht. Die gekoppelte Speiseleitung ist in Abschnitt 13.22 gemessen; "
        "eine gerundete/breitbandige Biegung und eine stärker koppelnde Geometrie "
        "bleiben offen. Der Knoten der Länge null ist die Referenz, die die "
        "1-GHz-Aussage trägt.")

    r.h2("13.22", "Die gekoppelte Speiseleitung bei 1 GHz (2026-11-07)")

    r.figure(f("fig14-feed.png"),
             "Der Hairpin mit gekoppelter Speise. (a) Drei koplanare 0.5-mm-Leiter, "
             "0.5 mm Abstand: eine Speise mit 50-Ohm-Toren an beiden Enden und zwei "
             "Arme, offen bei x = 0 und bei x = 15 mm durch einen rechten Steg "
             "verbunden. (b) Die Gate-Abstände bei 1 GHz: |dS11| = 0.0211, |dS21| = "
             "0.0012, |dphase| = 0.18 Grad gegen 0.05 / 0.05 / 5 Grad.", 16.4)

    r.p("Die 3-Leiter-Referenz erweitert `tools/coupled_line.py`: "
        "`capacitance_matrix(..., positions=[...])` löst den FD-Querschnitt für "
        "beliebig viele Masken (der Zwei-Leiter-Pfad ist der Standard und seine "
        "Kalibrierung unverändert) und liefert `C11` 105.049, `C12` -3.552, `C13` "
        "-0.440 pF/m, Speise-Arm1-Kopplung 3.38e-2. `s_feed_hairpin` löst das "
        "6-Tor-Leitungsmodell mit nahem Speisetor, offenen nahen Armen, fernem "
        "Speisetor und schwebendem fernen Knoten. Der Job hat 546 Unbekannte und ein "
        "Residuum von 9.34e-10.")

    r.table(
        "Gekoppelte Speise gegen die 3-Leiter-Referenz bei 1 GHz. Die Speise berührt "
        "die Arme nie; die einzige Kopplung ist die Kapazitätsmatrix.",
        ["Größe", "2-D-Referenz", "Job", "Differenz"],
        [
            ["`S11`", "+0.016833 + 0.029030j", "+0.027577 + 0.047225j", "0.0211"],
            ["`S21`", "+0.862503 - 0.504939j", "+0.861340 - 0.505076j", "0.0012"],
            ["`S11`-Phase", "+59.88 Grad", "+59.70 Grad", "0.18 Grad"],
            ["`S21`-Phase", "-30.35 Grad", "-30.39 Grad", "0.04 Grad"],
        ],
        [3.2, 4.6, 4.6, 3.0],
        "Gate `|dS11|, |dS21| < 0.05`, `|dphase| < 5 Grad`: BESTANDEN. Unitariät "
        "1.26e-6, Reziprozität 1.41e-13, Spaltenleistung 0.999999. 2 GHz besteht "
        "ebenfalls (0.0400, 0.0032, 0.35 Grad); bei 3 GHz liegt `|dS11|` = 0.0556 "
        "knapp außerhalb 0.05 und wird festgehalten, nicht beansprucht.")

    r.p("Dieser Schnitt fand einen **Polaritätsfehler des fernen Tores**, den die "
        "früheren Gates nicht sehen konnten. Ein Linientor am rechten Rand lieferte "
        "`S21 = -exp(-j beta L)`: eine gerade 15-mm-Leitung las bei 1 GHz +149.6 Grad "
        "statt -30.4 Grad. Der Coupon besteht, weil das De-Embedding Linienparameter "
        "extrahiert, die unter dem Vorzeichen invariant sind. `Port.sign` wendet jetzt "
        "`diag(1,-1)` auf Linientore am rechten Rand an, dieselbe Polarität, die das "
        "Via-S schon benutzte; `test_job.test_far_line_port_uses_standard_s21_sign` "
        "fixiert -30.4 Grad, und die Coupon-Korrelation ist unverändert "
        "(0.68/1.48/2.88 Grad). Eine gerundete/breitbandige Biegung und eine stärker "
        "koppelnde Geometrie bleiben offen.")

    r.h1("14", "Fahrplan und Definition von fertig")
    r.p("Das Projekt ist heute ein v0.95: der Kern und das Netz sind validiert, das Linientor "
        "und der Coupon-Fluss stimmen in Betrag und Phase mit einem externen Löser überein, "
        "das offene Ende ist gemessen, und der gekoppelte Hairpin-Schritt 1, der "
        "U-Bogen sowie die gekoppelte Speise sind gemessen. "
        "Zitierbar sind heute die S-Parameter des reinen Mikrostreifen-Coupons bei 1–5 GHz; "
        "der Via-Übergang nicht. Der Weg zu v1.0 ist spezifisch: der FFT-Mischblock und der "
        "Vorkonditionierer, der Via-Übergang und die fehlende Physik.")
    r.table(
        "Meilensteine. „Fertig“ heißt immer, dass das Gate besteht, nicht dass die Arbeit "
        "abgeschlossen ist.",
        ["Meilenstein", "Inhalt", "Austrittskriterium"],
        [
            ["aktuell (63c8e23, 2026-11-10)",
             "Gates 0–3 bestehen; 4–7 teilweise; Job-Schnittstelle, Coupon-Fluss, "
             "Tempo/Adaptiv/CLI und verschachtelte Kerntabelle umgesetzt; offenes Ende, "
             "Hairpin-Schritt 1, U-Bogen und gekoppelte Speise gemessen",
             "448 Tests grün; `Z0` innerhalb 2 % bei 8 Zellen/Höhe; Linien-Coupon gegen "
             "openEMS besteht bei 1/2/5 GHz"],
            ["v0.95 — nach Schritt 1 und 4",
             "Referenzen zertifiziert, Kernauflösung geklärt, Torüberschuss erklärt",
             "Richardson-`Z0` innerhalb 0.5 %; Via-`L` auf 1 % stabil; Tastkopf-Reaktanz "
             "innerhalb 20 %"],
            ["v0.97 — nach Schritt 2",
             "geschichteter Frill, Antipad im Metall, Entbettung, Abschluss",
             "entbettetes `|S11| < 0.02` bei 1–3 GHz; Resonanz des offenen Stichs gemessen"],
            ["v1.0 — nach Schritt 3, 5 und 6",
             "FFT-Mischblock, Verlust und Dicke, externe Validierung",
             "20 Zellen/Höhe bezahlbar; Dämpfung innerhalb 10 %; externe S-Parameter "
             "innerhalb 0.05"],
        ],
        [4.0, 7.6, 5.0],
        "Die Versionsnummern sind Etiketten für die Gates, keine Terminversprechen.")
    r.p("Ein v1.0-Löser ist einer, dessen S-Parameter mit einer Unsicherheit zitiert werden "
        "können: `|S11|` und `|S21|` innerhalb 0.05 im Betrag und 5° in der Phase über 1–10 GHz "
        "für die Strukturklasse aus Abschnitt 2, mit einem angegebenen Verlustmodell und "
        "mindestens einem externen Vergleich. Das ist ein bescheidenes Ziel, und es ist das, "
        "das das Werkzeug nützlich macht.")
    r.p("Die Risiken sind bekannt, und jedes hat einen Rückfallweg. Der FFT-Mischblock ist "
        "das höchste technische Risiko — dehnt sich die Toeplitz-Struktur nicht sauber aus, "
        "bleibt der dichte Pfad und man akzeptiert 8 Zellen pro Höhe, was heißt, mit 1.2 % auf "
        "`Z0` zu leben und das zu sagen. Die externe Referenz gibt es vielleicht nicht in "
        "reproduzierbarer Form; der Rückfallweg ist ein gemessener Coupon, langsamer, aber "
        "besser. Und die Tastkopf-Reaktanz erklärt die 14.3 Ω vielleicht nicht; das wäre das "
        "informativste Ergebnis des Plans, weil es hieße, dass das Einspeisemodell falsch "
        "ist, nicht seine Kalibrierung.")

# ===========================================================================
# 14 Nachtrag: 2026-11-08
# ===========================================================================
def addendum_2026_11_08(r: Report) -> None:
    r.h1("14", "Nachtrag: Innenlagen, R/L/C und die Testplatine")
    r.p("Dieser Nachtrag haelt die Arbeit nach der 1.6-Basis fest. Der Haupttext "
        "oben ist der 1.6-Text; die Zahlen hier gehoeren zur 430-Test-Suite bei "
        "Commit `b3d7711` (9. November 2026), die in 1595.7 s laeuft und in CI "
        "gruen ist. Fruehere Messungen werden nicht zurueckgenommen.")

    r.h2("14.1", "Innenlagen-Kupfer, Mehrflaechen-FFT und die GRV-Schweissnaht")
    r.p("`vias[].to_layer` beendet eine Signalvia auf einer inneren Kupferlage "
        "und verschweisst sie an beiden Enden. `copper_z_mm` legt eine Kupferlage "
        "auf ein beliebiges z innerhalb eines Dielektrikums; bei gleichem eps_r "
        "aller Lagen traegt eine equivalente Lage die Innenebenen ohne "
        "mehrdielektrische Via. Der FFT-Operator hatte bereits eine Tabelle fuer "
        "jedes geordnete Ebenenpaar; der Job-Pfad `horizontal=\"fft\"` nutzt sie "
        "jetzt. Eine Via, die eine innere Masse kreuzt, wird an ihrem "
        "Kettenknoten an die Ebene geschweisst, wenn dort Kupfer liegt; eine "
        "Freistellung laesst sie durch. Die Tor-Konstruktion waehlt das "
        "Kupferrechteck, das die Randkante erreicht, und ordnet ein Tor-y der "
        "Zelle zu, die es enthaelt (`floor`), nicht dem naechsten Index.")
    r.table(
        "Die neuen Verdrahtungs-Gates (jeweils ein `test_job`-Test).",
        ["Gate", "Messung"],
        [
            ["`test_single_layer_stripline_multiplane_fft`",
             "164 Unbekannte, 30.8 s; |S21| 0.9878 und -16.3 Grad, gleich der "
             "dichten Zweilagen-Stripline"],
            ["`test_single_layer_copper_z_inner_via`",
             "25 Unbekannte; S21 = 0.086319 + 0.168836j, der dichte Zweilagenwert "
             "auf 1e-5"],
            ["`test_grv_midplane_weld_matters`",
             "die Eingangsreflexion aendert sich um mehr als 1e-3, wenn die "
             "Via-Zelle eine Schweissnaht statt einer Freistellung ist"],
            ["`test_copper_z_validation`",
             "eine `copper_z_mm`-Lage ohne Kupfer oder ausserhalb des Stapels "
             "wird verweigert"],
        ],
        [5.4, 10.8])

    r.h2("14.2", "R/L/C auf der obersten Lage")
    r.p("Ein `lumped`-Eintrag ist ein Bauteil auf der obersten Lage. Ein "
        "**Shunt**-Bauteil hat einen Anschluss auf dem oberen Kupfer und den "
        "anderen an der Referenzmasse ueber eine interne Via; "
        "`Z(f) = R + j2pifL + 1/(j2pifC)` wird rang-eins auf den oberen "
        "Via-Zweigstrom gestempelt. Ein **Serien**-Bauteil ueberbrueckt eine "
        "absichtliche x- oder y-orientierte Luecke im oberen Kupfer: die beiden "
        "Lueckenkanten werden zu inneren Terminal-Rampen und zwei internen Toren, "
        "das Bauteil ist die 2x2-Admittanz `Y_c = (1/Z)[[1,-1],[-1,1]]` "
        "dazwischen, und `mom2d.multiport.s_matrix_y` eliminiert die internen "
        "Tore ueber eine Tor-Admittanz-Schur-Komplementierung. Das ferne interne "
        "Tor traegt dasselbe -1-Wellenvorzeichen wie ein rechtes Randtor. "
        "`basis.py` wurde fuer die Y-Terminal-Rampe korrigiert, die bisher nie "
        "ausgefuehrt wurde.")
    r.table(
        "Die neuen Lumped-Gates.",
        ["Gate", "Messung"],
        [
            ["`test_load.TestComponentImpedance`",
             "R + jwL + 1/(jwC); reine L/C; Null-, Negativ- und f=0-Abweisung"],
            ["`test_lumped_shunt_rlc_changes_s_and_is_passive`",
             "6-mm-Mikrostreifen; Shunt R = 50 Ohm, L = 1 nH, C = 1 pF; "
             "S21 = S12 auf 1e-9; L/C-Spaltensummen 1 auf 1e-3; R passiv"],
            ["`test_lumped_shunt_dense_and_fft_agree`", "dicht/FFT auf 1e-7"],
            ["`test_series_short_matches_no_gap`",
             "geteilte Leitung mit 1e-6-Ohm-Kurzschluss gleich der durchgehenden "
             "Leitung auf 0.03"],
            ["`test_series_y_oriented_short_matches_no_gap`",
             "vertikale Leitung, Via-Tore, y-Luecke; Gleichheit auf 0.05; "
             "dicht/FFT auf 1e-7; Report-Achse y"],
            ["`test_series_rlc_changes_s_and_is_passive`",
             "offene Luecke |S21| < 0.1; Serien-R/L/C aendern S; reziprok; passiv"],
            ["`test_series_validation`",
             "Lage 1, diagonale/nicht gemeinsame Luecke, x1 <= x0, "
             "Null-R/L/C und durchgehendes Kupfer verweigert"],
        ],
        [5.4, 10.8])

    r.h2("14.3", "Testplatine mit x- und y-orientierten Serienbauteilen")
    r.p("`tools/test_pcb_lumped.py` baut eine 5.5 x 3.5 mm grosse Platine auf "
        "0.5 mm Substrat (eps_r 3.66): eine 0.5 mm breite Eckenleitung, "
        "Linientore P1 bei (0, 3) und P2 bei (5.5, 1), Cx = 0.5 pF ueber eine "
        "x-Luecke bei x = 3.0..3.5 und Ly = 1 nH ueber eine y-Luecke bei "
        "y = 1.75..2.25. Das 0.25-mm-Netz hat 22 x 18 Zellen und 80 Unbekannte; "
        "die Mehrflaechen-FFT loest 1/2/5/10 GHz.")
    r.figure(
        f("test_pcb_lumped_3d.png"),
        "Testplatine. Cx (blau) ist der x-orientierte 0.5-pF-Serienkondensator; "
        "Ly (magenta) ist die y-orientierte 1-nH-Serieninduktivitaet. Das Inset "
        "ist die Draufsicht; beide Bauteile sind ueber dem Kupfer angehoben und "
        "beschriftet.",
        15.4)
    r.figure(
        f("test_pcb_lumped_s.png"),
        "S11/S21 der Testplatine. Der Tiefstfrequenz-Durchlass wird vom "
        "0.5-pF-Serienkondensator dominiert; 5 GHz ist der "
        "Kondensator/Induktivitaets-Abgleich.",
        12.6)
    r.table(
        "Der Testplatinen-Lauf bei 1/2/5/10 GHz (80 Unbekannte, Mehrflaechen-FFT).",
        ["f/GHz", "S11/dB", "S21/dB", "S22/dB"],
        [
            ["1", "-0.46", "-9.99", "-0.46"],
            ["2", "-2.12", "-4.13", "-2.12"],
            ["5", "-17.15", "-0.09", "-17.17"],
            ["10", "-6.95", "-0.98", "-6.98"],
        ],
        [3.0, 4.4, 4.4, 4.4],
        "5 GHz ist der Abgleichpunkt; der 1-GHz-Serienkondensator liegt bei "
        "etwa -318 Ohm.")

    r.h2("14.4", "Stand und Grenzen")
    r.p("Der GCPW-zu-Stripline-Vergleich aus dem oeffentlichen MathWorks-Beispiel "
        "wurde mit dem Job-`line`-Tor und dem aktuellen Via-Modell versucht; das "
        "Ergebnis war nicht akzeptabel, und hier oder in der Abnahmeakte wird "
        "kein Transitionsergebnis behauptet. Die Gruende sind strukturell: das "
        "`line`-Tor ist ein konzentriertes Streifen-Masse-Tor, kein GCPW-Modus "
        "oder Koax-Einspeisung mit koplanarer Rueckleitung, und das "
        "Einzelelement-Via-Modell reflektiert zu stark fuer einen angepassten "
        "Start. Ein echter Vergleich braucht ein GCPW-Modus-/Koax-Tor, ein "
        "konvergiertes Start-/Via-Modell, aufgeloeste Antipads und numerische "
        "Referenzdaten.")
    r.p("Die Bauteile dieses Nachtrags sind **Shunt- oder Serien-R/L/C**; "
        "Footprint, Gehaeusekapazitaet, ESL/ESR und Bauteil-zu-Bauteil-Kopplung "
        "sind nicht modelliert. Ein Serienbauteil braucht eine absichtliche x- "
        "oder y-orientierte Kupferluecke; eine diagonale Luecke wird verweigert. "
        "Das ausserplanare Via-Modell bleibt die Einzelelement-Basis aus "
        "Abschnitt 8; die Innenlagenarbeit aendert diese Grenze nicht.")


# ===========================================================================
# 15 Nachtrag: 2026-11-09
# ===========================================================================
def addendum_2026_11_09(r: Report) -> None:
    r.h1("15", "Nachtrag: Touchstone-Bauteile")
    r.p("Dieser 1.8-Nachtrag erweitert die Lumped-Option um eine "
        "Touchstone-Datei. Die 430-Test-Suite bei Commit `b3d7711` "
        "(9. November 2026) laeuft in 1595.7 s und ist in CI gruen. Der "
        "1.7-Nachtrag oben bleibt unveraendert.")

    r.h2("15.1", "Die beiden Dateiformen")
    r.p("Ein `lumped`-Eintrag `type: \"sparam\"` liest eine Bauteildatei. "
        "`kind: \"shunt\"` braucht eine 1-Tor-Datei: S11 liefert die "
        "Eingangsadmittanz `Y_in`, und `1/Y_in` ersetzt den R/L/C-Shunt am "
        "Via-Zweig. `kind: \"series\"` braucht eine 2-Tor-Datei: S wird zur "
        "2x2-Admittanz zwischen den beiden internen Toren an der "
        "Kupferluecke; das bestehende `s_matrix_y` eliminiert diese Tore und "
        "liefert nur das externe S. Die Platzierungsfelder sind dieselben wie "
        "beim R/L/C-Shunt bzw. -Serienbauteil. Der Pfad ist relativ zur "
        "Job-Datei; die SHA-256 der Datei ist Teil des Frequenz-Cache-Schluessels.")
    r.table(
        "Die 1.8-S-Parameter-Gates.",
        ["Gate", "Messung"],
        [
            ["`test_touchstone`",
             "1-Tor RI/Referenz, 2-Tor-Ordnung 12/21, Einheiten/MA/DB, "
             "Y-Parameter, Referenz pro Tor, Interpolation/Bereich, "
             "Passivitaet und die direkte S-nach-Y-Form"],
            ["`test_job.test_sparam_shunt_matches_resistor`",
             "eine 1-Tor-Datei S11 = 0 bei 50 Ohm gleicht dem 50-Ohm-R/L/C-"
             "Shunt, dicht und FFT"],
            ["`test_job.test_sparam_series_matches_resistor`",
             "eine 2-Tor-Serien-50-Ohm-Datei gleicht dem 50-Ohm-R/L/C-"
             "Serienbauteil, dicht und FFT"],
            ["`test_job.test_sparam_interpolation_and_validation`",
             "1.5 GHz zwischen Dateipunkten; 3 GHz ausserhalb, falsche "
             "Torzahl, nicht-passive Datei und fehlende Datei werden "
             "verweigert"],
        ],
        [5.4, 10.8])

    r.h2("15.2", "Leser und Umwandlung")
    r.p("Der Leser verarbeitet Touchstone 1.x/2.0 `[Version]`, "
        "`[Number of Ports]`, `[Two-Port Data Order]` 12/21, `[Reference]`, "
        "die Einheiten Hz/kHz/MHz/GHz, den S/Y/Z-Parameter und die Formate "
        "RI/MA/DB. Die direkte Admittanzform ist")
    r.p("    Y = Z0^-1/2 (I - S) (I + S)^-1 Z0^-1/2")
    r.p("statt `inv(s_to_z(S))`: ein Serien-Zweitor hat ein **singulaeres** "
        "Z (sein Gleichtakt ist offen), sodass der Inverse-Z-Weg scheitert, "
        "obwohl Y wohldefiniert ist. Der Touchstone-Export des Projekts wurde "
        "zudem auf die standardgemaesse v1.1-Zweitordnung 21 "
        "(`S11 S21 S12 S22`) korrigiert; `read_touchstone` liest dieselbe "
        "Ordnung.")
    r.p("Die Datei muss den gesamten Durchlauf abdecken; die Interpolation "
        "ist komponentenweise in S, Extrapolation wird verweigert. Eine "
        "nicht-passive Datei, eine falsche Torzahl, eine fehlende Datei und "
        "eine 1/2-Tor-Unvertraeglichkeit werden beim Laden verweigert.")

    r.h2("15.3", "Grenzen")
    r.p("Es werden einseitige 1- und 2-Tor-Daten mit gemeinsamer "
        "Referenzmasse angenommen. Eine differentielle oder Mixed-Mode-Datei "
        "braucht eine Torzuordnung; eine 3+-Tor-Datei wird gelesen, aber "
        "nicht in den Job verdrahtet. Die Datei ist eine Blackbox: keine "
        "interne Geometrie, kein Gehaeusemodell und keine Bauteil-zu-Bauteil-"
        "Kopplung ueber die Daten hinaus. Die R/L/C-Shunt-/Serienbauteile, "
        "die Innenlagen-/Mehrflaechenarbeit und die Testplatine aus dem "
        "1.7-Nachtrag bleiben unveraendert.")


# ===========================================================================
# 16 Nachtrag: 2026-11-09 Logging / Koppelleitungen
# ===========================================================================
def addendum_2026_11_09_logging(r: Report) -> None:
    r.h1("16", "Nachtrag: gestuftes Logging und die Koppelleitungsabschnitte")
    r.p("Der 1.9-Nachtrag dokumentiert den gestuften Lauf-Logger und die "
        "Koppelleitungsabschnitte des IEEE-EMC-Benchmarks 5.3.4.4. Die "
        "430-Test-Suite bei Commit `b3d7711` laeuft in 1595.7 s und ist lokal "
        "gruen; der 1.8-Nachtrag oben bleibt unveraendert.")

    r.h2("16.1", "Gestuftes Logging")
    r.p("`--log-level {off,normal,verbose,full}` und `--log-file` wurden fuer "
        "`run`, `sweep` und `batch` ergaenzt; `--progress`/`--verbose` bleiben "
        "Aliase. Ereignisse werden nur an Stufengrenzen ausgegeben und "
        "geflusht: Sweep-Start/Ende, Grid/Masken, Space, Vias, Ports, "
        "Assemblierung Start/Ende, Build fertig, Solve-Start und Frequenz "
        "fertig. `full` ergaenzt RSS; `off` ist Standard. Der gemessene "
        "Overhead beim 50-mm-Lauf mit 1.0 mm war 60.9 s aus gegen 60.6 s "
        "full (0.5 %, im Rauschen).")
    r.table(
        "Die Logging-Gates.",
        ["Gate", "Messung"],
        [
            ["`test_logging.TestProgress`",
             "off/normal/verbose/full-Filterung, Logdatei-Felder, ungueltige "
             "Stufe, CLI-Parse"],
            ["`test_logging.TestJobStageLogging`",
             "ein voller Job druckt Sweep-/Build-/Solve-/Frequenz-/Sweep-"
             "Zeilen"],
        ],
        [5.4, 10.8])

    r.h2("16.2", "50-mm-Koppelabschnitt")
    r.p("`tools/benchmark_coupled_50mm.py` reduziert den 5.3.4.4-Coupon auf "
        "einen 50-mm-Koppelabschnitt mit denselben 2.54-mm-Leitern, 5.08-mm-"
        "Spalt, 1.651-mm-FR-4 und vier Linientoren.")
    r.table(
        "Gemessener 50-mm-Abschnitt bei 1 GHz.",
        ["Zelle", "Unbekannte", "Build", "Solve", "Wand", "S11", "S21",
         "S31", "S41"],
        [
            ["0.5 mm", "2,875", "295.5 s", "502.7 s", "798.2 s",
             "0.2604", "0.9646", "0.0268", "0.0274"],
            ["1.0 mm", "621", "37.2 s", "23.4 s", "60.6 s",
             "0.1700", "0.9844", "0.0281", "0.0288"],
        ],
        [1.6, 2.0, 2.2, 2.2, 2.2, 1.6, 1.6, 1.6, 1.6])
    r.p("Der 0.5-mm-Vier-Tor-Abschnitt braucht 13.3 min. Der frueher stille "
        "200-mm-Fehler war eine lange `assemble`-Stufe ausserhalb des "
        "Testfensters, keine Solver-Ausnahme; der Stufenlogger macht das "
        "sichtbar.")

    r.h2("16.3", "200 mm mit 1 mm Zelle gegen OpenEMS")
    r.p("Der volle 200-mm-Coupon mit 1.0 mm (1,821 Unbekannte) schafft 1 GHz "
        "in 1022.8 s. Betraege in dB, mit den OpenEMS-Werten aus dem "
        "Benchmark-README:")
    r.table(
        "200 mm, 1 GHz, |S| in dB (20 log10|S|).",
        ["S", "OpenEMS", "MoM 1.0 mm", "Differenz"],
        [
            ["S11", "-27.66", "-24.65", "+3.01"],
            ["S21", "-0.15", "-0.13", "+0.02"],
            ["S31", "-28.71", "-22.35", "+6.36"],
            ["S41", "-15.10", "-16.88", "-1.78"],
        ],
        [3.0, 4.4, 4.4, 4.4],
        "Der Durchlass stimmt; S31 ist 6.4 dB zu hoch und S41 1.8 dB zu "
        "niedrig bei dieser groben Zelle (2.5 Zellen ueber 2.54 mm Leiter, "
        "5 Zellen ueber den Spalt).")
    r.p("OpenEMS liest bei 2 und 3 GHz S11/S21/S31/S41 von -35.14/-0.66/"
        "-40.36/-8.87 und -23.30/-1.56/-22.45/-5.53 dB; die entsprechenden "
        "MoM-Punkte wurden nicht fertig. Ein 0.7-mm-Lauf wurde fuer die "
        "naechste Verfeinerung gestartet.")


# ===========================================================================
# 17 Nachtrag: 2026-11-10 Desktop-GUI / Gerber
# ===========================================================================
def addendum_2026_11_10_gui(r: Report) -> None:
    r.h1("17", "Nachtrag: Desktop-GUI, Gerber-Import und Rasterkupfer")
    r.p("Der 1.10-Nachtrag dokumentiert die Tkinter-Anwendung in "
        "`src/mom2d/gui/`. Die 445-Test-Suite bei Commit `63c8e23` ist gruen; "
        "die GUI- und Importarbeit fuegt 15 Faelle zur 430-Test-Basis hinzu. "
        "Der 1.9-Nachtrag oben bleibt unveraendert.")

    r.h2("17.1", "Arbeitsablauf")
    r.p("Die GUI editiert Stackup, Grid, Rechteckkupfer, Rasterlagen, Ports, "
        "Vias, Frequenzsweep und Solver. Die Layoutvorschau zeigt die exakte "
        "Zellmaske, die der Solver benutzt, und erlaubt einen Linienport an "
        "der linken oder rechten Kante zu setzen. Run startet einen Kind-"
        "prozess `python -m mom2d.cli`, damit das Fenster bedienbar bleibt und "
        "ein Solverabsturz den Editor nicht mitnimmt. Der Layout-Tab kann das "
        "Solver-Zellgitter einblenden und meldet die Zellspalte/-zeile unter "
        "einem Klick. Der Results-Tab laedt die Touchstone-Datei, waehlt "
        "beliebige Sij-Spuren und schaltet zwischen dB und linear; Matplotlib "
        "liefert Zoom und PNG/PDF-Export.")
    r.table(
        "Die GUI-Tabs und die editierten Job-Felder.",
        ["Tab", "Editiert", "Gate"],
        [
            ["Stackup", "Dielektrika, obere/untere Referenz", "job stackup"],
            ["Grid & sweep", "Zelle, Extent, Frequenzen, Z0, Worker, Solver",
             "job grid/sweep/solver"],
            ["Layout", "Rechtecke, Gerber-Masken, STEP-Umriss",
             "copper, copper_masks"],
            ["Ports", "Linien-/Via-Ports und Via-Tabelle", "ports, vias"],
            ["Run", "Kindprozess, Log, Check/Run/Cancel", "CLI"],
            ["Results", "Touchstone-Plot und Tabelle", "Touchstone-Reader"],
        ], [2.6, 8.4, 5.6])

    r.h2("17.2", "Gerber-Import und Rasterkupfer")
    r.p("`src/mom2d/gerber.py` liest die RS-274X-Kupfer-Teilmenge: C/R/O/P-"
        "Aperturen, D01/D02/D03, G36/G37-Regionen, G02/G03-Boegen, dunkle/"
        "klare Polaritaet, metrische/Zoll- und absolute/inkrementelle "
        "Koordinaten. Apertur-Makros und Step-and-Repeat werden im "
        "Importdialog gemeldet und uebersprungen; sie werden nicht still "
        "ersetzt. Das Raster wird als `mask[iy, ix]` (Zeile 0 an der unteren "
        "y-Kante) in einer komprimierten `.npz` gespeichert und ueber "
        "`copper_masks` referenziert. Das Jobformat akzeptiert ausserdem "
        "`grid.extent_mm`; Raster- und Rechteckkupfer werden ODER-verknuepft, "
        "und dieselben Kantenport- und Duennheits-Verweigerungen gelten.")
    r.table(
        "Die neuen Import- und GUI-Gates.",
        ["Modul", "Tests", "Was fixiert wird"],
        [
            ["`test_gerber`", "5",
             "Draws, Einheiten, klare Polaritaet, Regionen, Makro-Warnung"],
            ["`test_layout_masks`", "4",
             "Masken-Roundtrip, Extent-Snap, Maskenjob-Build/Solve, "
             "Form-Verweigerung"],
            ["`test_gui_state`", "6",
             "CLI-Hook, Job-Roundtrip, ueberstehendes Rechteck, Gerber-"
             "Import/Auto-Ports, Port-Picking, STEP-Umriss"],
        ], [4.2, 1.4, 11.0])
    r.p("Ein direkt oeffnendes Beispiel liegt in "
        "`examples/gui/coupled_200mm/`: das Top-Gerber des IEEE-EMC 5.3.4.4 "
        "bei 1.0 mm Zelle (206 x 16 Zellen, 1.821 Unbekannte), vier "
        "Launch-Pad-Ports und der 1.651-mm-/eps_r-4.7-Stackup. Der Check-Build "
        "dauert 95.4 s; der volle 1-GHz-Lauf ist derselbe 1.022,8-s-Lauf wie "
        "in Abschnitt 16.3. Die untere PEC ist die Solver-Grenze; Bottom-, "
        "Outline- und Drill-Gerber sind Referenzdateien. Derselbe Generator "
        "erzeugt 100-mm- und 50-mm-Varianten bei 1 mm (106 x 16 / 1.021 "
        "Unbekannte und 56 x 16 / 621 Unbekannte); die READMEs nennen die "
        "gemessenen 1-GHz-Werte. Die Beispiel-README zeigt den Neuaufbau des "
        "200-mm-Falls mit 0.5 mm.")

    r.h2("17.3", "Grenzen")
    r.p("Der STEP-Import liest nur die XY/Z-Bounding-Box; er ist kein "
        "B-Rep-Kupferimporter. Bohrdaten und Apertur-Makros werden "
        "uebersprungen. Ein Linienport muss auf der linken/rechten "
        "Gebietskante liegen; eine Rasterzelle muss die schmalste Leiterbahn "
        "aufloesen, sonst kann eine 0.25-mm-Bahn bei 0.5 mm Zelle "
        "verschwinden. Die GUI editiert die grundlegenden Jobfelder; "
        "`lumped`-Bauteile und `copper_z_mm` bleiben JSON-only. Der 0.7-mm-"
        "Koppelleitungslauf fuer Abschnitt 16.3 blieb im `solve` ohne Ergebnis "
        "stehen und wird nicht behauptet.")


# ===========================================================================
# 18 Nachtrag: 2026-11-10 aggregierte Subgrid-Basis
# ===========================================================================
def addendum_2026_11_10_subgrid(r: Report) -> None:
    r.h1("18", "Nachtrag: aggregierte Subgrid-Basis")
    r.p("Der 1.11-Nachtrag dokumentiert die erste optionale Meshing-"
        "Verbesserung, die aggregierte Subgrid-Basis in "
        "`src/mom2d/subgrid.py`. Die 448-Test-Suite bei Commit `9c74deb` ist "
        "gruen; die drei Subgrid-Gates stehen unten. Der 1.10-Nachtrag oben "
        "bleibt unveraendert.")

    r.h2("18.1", "Warum ein Subgrid")
    r.p("Der Solver hat ein `GridSpec.cell_m` und einen Toeplitz-FFT-Kern. "
        "Ein 0.25-mm-Spalt zwingt damit das ganze 200-mm-Board auf ein "
        "0.25-mm-Gitter, obwohl die lange gleichmaessige Leiterbahn mit 1-mm-"
        "Zellen auskaeme. Eine Zellgroessenkarte pro Region reicht nicht: "
        "Basis, Portbaender, Kerntabelle und FFT setzen eine Zellgroesse "
        "voraus. Die praktischen Wege sind lokales Block-Subgridding mit "
        "Schur-Komplement, ein balancierter Quadtree mit pFFT/NUFFT oder "
        "H-Matrix, unstrukturiertes RWG mit FMM oder ein Multiskalen-"
        "Ersatzmodell.")

    r.h2("18.2", "Die erste Umsetzung")
    r.p("Der Prototyp behaelt das feine Raster und vergroebert die "
        "*Unbekanntenbasis* in glatten Innenbereichen. Terminal-Rampen und "
        "jede Rooftop, die eine Metallkante oder einen Spalt in ihrer eigenen "
        "Richtung beruehrt, bleiben fein; fehlende Rooftops brechen eine "
        "Gruppe. Eine Prolongationsmatrix `P` bildet feine auf reduzierte "
        "Unbekannte ab, geloest wird `A_r = P^T A P`. Der dense Block wird "
        "direkt reduziert; der FFT-Pfad nutzt einen Reduced-Basis-Wrapper um "
        "den vorhandenen Operator. Die Option ist standardmaessig aus:")
    r.code("python -m mom2d.cli run job.json --mesh subgrid --subgrid-factor 2\n"
           "# oder: \"solver\": {\"subgrid\": {\"factor\": 2}}\n"
           "# --mesh uniform stellt den Standard wieder her")
    r.table(
        "Die Subgrid-Gates.",
        ["Gate", "Messung"],
        [
            ["`test_subgrid` reduzierte Basis",
             "138 -> 102 Unbekannte auf der 6-mm-Leitung; Passivitaet und ein "
             "sinnvoller Durchlass bleiben erhalten"],
            ["`test_subgrid` CLI",
             "`--mesh subgrid --subgrid-factor 2` wird auf einem FFT-Job "
             "akzeptiert"],
            ["`test_subgrid` FFT-Wrapper",
             "reduzierter Solve auf dem FFT-Pfad; Residuum < 1e-6"],
        ], [5.2, 11.0])

    r.h2("18.3", "Grenzen und naechster Schritt")
    r.p("Das ist noch kein Local-Raster-Solver. Feines Raster und FFT-"
        "Kerntabelle bleiben global; nur der Loesungsraum wird reduziert. Der "
        "Prototyp verweigert Vias und Lumped-/Serienbauteile. Auf der 6-mm-"
        "Validierungsleitung aendert Faktor 2 das S um etwa 0.03 in linearem "
        "Betrag. Ein 50-mm-Koppelbeispiel bei 1 mm reduziert 621 auf 453 "
        "Unbekannte mit einem 36-s-Check. Der naechste Schritt sind explizite "
        "lokale Patches mit Schur-Komplement-Schnittstelle und einer pFFT/"
        "NUFFT- oder H-Matrix-Darstellung des nichtuniformen Teils; das "
        "vollstaendige Design steht in `docs/adaptive-meshing.md`.")


# ===========================================================================
# Anhang A
# ===========================================================================


# ===========================================================================
# 19 Nachtrag 2026-12-14: Gate 7 geschlossen
# ===========================================================================
G7_ROWS_DE = [
    ["1", "0,0072", "0,0171", "+0,005", "−0,5", "PASS"],
    ["2", "0,0062", "0,0157", "+0,001", "−1,0", "PASS"],
    ["3", "0,0080", "0,0157", "−0,000", "−1,4", "PASS"],
    ["4", "0,0113", "0,0183", "−0,007", "−2,0", "PASS"],
    ["5", "0,0152", "0,0222", "−0,013", "−2,6", "PASS"],
    ["6", "0,0182", "0,0263", "−0,020", "−3,0", "PASS"],
    ["8", "0,0189", "0,0349", "−0,039", "−3,8", "PASS"],
    ["10", "0,0325", "0,0576", "−0,060", "−4,6", "PASS"],
]


def nachtrag_2026_12_14_gate7(r: Report) -> None:
    r.h1("19", "Nachtrag: Gate 7 geschlossen — ladungsneutrale Via-Anschlüsse")
    r.p("Der Nachtrag 1.12 schließt Gate 7.  Der Übergang Stripline → Via → "
        "Microstrip aus dem openEMS-Tutorial stimmt jetzt bei allen Frequenzen "
        "von 1 bis 10 GHz mit der openEMS-Referenz überein.  Ursache der "
        "wochenlangen Abweichung waren weder Via-Körper, Kontakt, Antipad, "
        "Rückweg noch Leitung, sondern die Art, wie ein Via an eine Leiterbahn "
        "oder Fläche angeschlossen wird.  Zwei Messfehler haben das verdeckt.  "
        "Alles Folgende ist in `docs/adr/0016-neutral-welds.md`, "
        "`validation/acceptance.md` (Gate 7) und `validation/gate7/` belegt.")

    r.h2("19.1", "Ergebnis")
    r.table(
        "Gate 7 gegen `ems_strip2msl_5mm.csv` (openEMS, Bezugsebenen ±5 mm). "
        "Kriterium: |ΔS11| < 0,05, |ΔS21| < 0,5 dB.",
        ["f / GHz", "MoM |S11|", "openEMS |S11|", "ΔS21 / dB",
         "Δ arg S21 / °", "Gate 7"],
        G7_ROWS_DE, [2.0, 2.6, 2.9, 2.6, 3.2, 2.2],
        "`tools/check_gate7_waves.py`; Zellen 0,25 mm, mittlere Massefläche "
        "6,5 mm (margin 12), nseg 2, Quadraturordnung 5, 40 Zellen je Leitung. "
        "JSON-Ergebnisse in `validation/gate7/waves/`.")
    r.p("Die größten Abweichungen sind 0,025 in |S11| und 0,06 dB in |S21|, "
        "beide bei 10 GHz.  Die Phase weicht um 0,5° bis 4,6° ab; die "
        "openEMS-Referenz selbst verschiebt sich bei 10 GHz zwischen 250-µm- "
        "und 125-µm-Gitter um 5,44°.  Mit den alten Anschlüssen liefert "
        "dieselbe Messung |S11| = 0,105 bei 1 GHz und 0,58 bei 5 GHz — eine "
        "Reiheninduktivität von etwa 1,8 nH, gegenüber 0,32 nH in CST.")

    r.h2("19.2", "Ursache: eine Anschluss-Spalte darf keine Netto-Ladung tragen")
    r.p("`_merge_transform` verbindet ein vertikales Element `v` mit einer "
        "horizontalen Unbekannten `h` zu einer Spalte `h + w v`.  Diese Spalte "
        "ist nur dann ein „gebogener Rooftop“ — ein Strom, der von der "
        "Leiterbahn um die Ecke in das Via fließt —, wenn ihre Netto-Ladung "
        "null ist:")
    r.code("q(h) + w q(v) = 0\n\n"
           "q(voller Rooftop)          = 0\n"
           "q(Halbrampe am Rand)       = ihr Vorzeichen, +1 oder -1\n"
           "q(vertikale End-Rampe)     = +-1 (Z_SEGMENT_SIGN)\n"
           "q(inneres vertikales Zelt) = 0")
    r.p("Eine Spalte mit q ≠ 0 ist ein Strom, der im Nichts beginnt oder "
        "endet.  Die diskrete EFIE hat dafür keine Gegenladung; die Spalte "
        "wirkt wie eine Quelle oder Senke gegen das Nullpotential.  Zwei "
        "Anschlussarten im Solver verletzten die Regel:")
    r.bullets([
        "**Leiterbahn-Ende + Via mit Gewicht +1** (der Standard).  Am "
        "Microstrip-Ende des Signal-Vias ergeben Halbrampe (−1) und oberste "
        "Rampe der Via-Kette (−1) q = −2.  Das ist die am 13.12.2026 gemessene "
        "„Eckladung ×2,73“ und der „~42-fF-Reihenkondensator“ aus ADR 0015.",
        "**Ein Via auf einem vollen Rooftop** (alle Randvias und Pad-Vias, "
        "platziert mit `nearest_rooftop`).  Ein voller Rooftop hat q = 0, die "
        "Spalte also q = ±1 für jedes Gewicht.  Ins Innere einer Fläche lässt "
        "sich ein Via so überhaupt nicht korrekt anschließen."])
    r.table(
        "Gemessene Folgen der nicht neutralen Anschlüsse.",
        ["Struktur", "Alte Anschlüsse", "Neutrale Anschlüsse", "Physik"],
        [
            ["Platte über PEC, ein Via unter der Mitte", "0,37 nH „Kurzschluss“",
             "—", "offen, ≈ 0,3 pF"],
            ["Platte an beiden Enden mit PEC kurzgeschlossen",
             "1,18 pF (kapazitiv)", "1,40 nH", "induktiv, ≈ 1,6–2 nH"],
            ["Gate-7-Massefläche, Nettostrom / Leiterbahn, Stripline-Bereich",
             "+0,03", "−0,49", "−0,5"],
            ["Dasselbe, Microstrip-Bereich", "+0,05", "−0,81", "≈ −1"],
            ["Gate 7, |S11| bei 1 / 5 GHz", "0,105 / 0,58", "0,0072 / 0,0152",
             "openEMS 0,0171 / 0,0222"],
        ], [6.6, 3.4, 3.2, 3.4],
        "`tests/test_neutral_weld.py`; ADR 0016.")
    r.p("Mit den alten Anschlüssen trug die mittlere Massefläche keinen "
        "Netto-Rückstrom: Ihre Randreihen, an denen die Randvias angeschlossen "
        "sind, speisten Strom ein und aus, und der Rückstrom beider Leitungen "
        "floss im unteren PEC.  Der Übergang sah die gesamte Rückstromschleife "
        "als Reiheninduktivität.")
    r.p("Die Korrektur steht in `src/mom2d/weld.py`: `neutral_weight(space, k, "
        "seg)` liefert `w = −q(h)/q(v)` und lehnt volle Rooftops ab; "
        "`weld_charge_error` prüft einen ganzen Satz von Anschlüssen.  "
        "`_merge_transform` akzeptiert jetzt vorzeichenbehaftete Gewichte.  "
        "`transition_ground_plane(neutral_welds=True)` schließt das Signal-Via "
        "neutral an und setzt jedes Randvia auf eine Halbrampe am Rand der "
        "mittleren Massefläche.  `Z_SEGMENT_SIGN` bleibt +1; die Orientierung "
        "trägt das Gewicht.")

    r.h2("19.3", "Zwei Messfehler, die die Ursache verdeckt haben")
    r.p("**Eine freie Halbrampe ist ein Kurzschluss gegen das Nullpotential.**  "
        "Eine nicht angeschlossene Halbrampe — die End-Rampe eines Leitungsports, "
        "die Rampe des Pads, eine an einer solchen Rampe „offene“ Leiterbahn — "
        "führt Strom an eine Kante ohne Gegenladung.  Eine so beendete "
        "Stripline ergab `Γ_V` = −1, einen Kurzschluss mit 0,05 nH.  Die lokalen "
        "Pad-Ports führten ihren Rückstrom daher nie über das Pad: Das Pad trug "
        "etwa 1 % des Portstroms (1,2·10⁻⁴ A gegenüber 4,9·10⁻³ A) und wirkte "
        "als schwebender 0,11-pF-Kondensator.  Das frühere „PASS“ des "
        "Pad-Modells bei 1–2 GHz war dieser Kondensator, der den Via-Fehler "
        "teilweise ausglich.")
    r.p("**current_profile summierte über alle Lagen.**  Bei einer vernetzten "
        "Massefläche wurde deren Rückstrom zum Strom der Leiterbahn addiert.  "
        "Test 1 des Reviews (Stripline über vernetzter Masse) ergab so "
        "`ε_eff` = 4,61 / 4,83 / 6,63.  Nur die Leiterbahn ergibt **3,6619** "
        "(exakt 3,66), die Microstrip-Leitung **2,78** (CST 2,85, openEMS 2,90). "
        "`current_profile(..., layer=...)` begrenzt die Summe jetzt; der "
        "Exakt-Test `test_stripline_returns_eps_r` besteht und ist kein "
        "`xfail` mehr.  Der Befund „die Leitung ist 22–32 % zu dicht“ ist "
        "zurückgezogen: Die Leitung war nie das Problem.")

    r.h2("19.4", "Gate 7 ohne Port-Bezug messen")
    r.p("`tools/check_gate7_waves.py` speist jede Leitung über einen "
        "Serienspalt weit entfernt vom Via.  Auf jeder Leitung wird der Strom "
        "der Leiterbahn-Lage zwischen Spalt und Via an "
        "I = p e^(−jβξ) + q e^(+jβξ) angepasst, mit ξ in Richtung Via und ξ = 0 "
        "auf der openEMS-Bezugsebene.  Der Restfehler der Anpassung liegt bei "
        "10⁻⁵–10⁻³.  Die Leistungswellen sind a = √Z p und b = −√Z q; zwei "
        "Anregungen ergeben S = B A⁻¹.  |S11| und |S22| brauchen keine "
        "Impedanz; S21 enthält `√(Z_msl/Z_sl)`, das aus der Reziprozität der "
        "MoM-eigenen S-Matrix bestimmt wird.  Kein Pad, kein Pad-Via und kein "
        "Leitungsport geht in das Ergebnis ein; jedes Via im Modell ist neutral "
        "angeschlossen, sonst verweigert das Werkzeug den Lauf.")
    r.code("python tools/check_gate7_waves.py 5e9\n"
           "python tools/check_gate7_waves.py 10e9 --nside 48\n"
           "python tools/check_gate7_waves.py 5e9 --legacy-welds   # alte Anschlüsse")

    r.h2("19.5", "Kontrollen und Grenzen")
    r.bullets([
        "Längere Leitungen (`--nside 48`, andere Anpassungsfenster) bei "
        "10 GHz: |S11| = 0,0316 gegenüber 0,0325.",
        "Breitere Massefläche (`--margin 16`, 8,5 mm) bei 5 GHz: 0,0178 "
        "gegenüber 0,0152, beide PASS.",
        "Bei 10 GHz fällt die 8,5-mm-Fläche durch (0,169, Leistung 0,917).  "
        "Das ist Physik, kein Konvergenzproblem: Der von Randvias begrenzte "
        "Kanal zwischen Massefläche und unterem PEC hat bei 8,5 mm Breite "
        "seine erste Grenzfrequenz bei etwa 9,2 GHz (12,1 GHz bei 6,5 mm).  "
        "Die Flächenbreite muss zur Referenz-Box passen; die genaue Breite der "
        "openEMS-Box ist noch zu bestätigen.",
        "Die neuen und die direkt betroffenen Tests bestehen (39); die "
        "vollständige Suite wurde mit der Änderung noch nicht neu gerechnet."])

    r.h2("19.6", "Folgen")
    r.bullets([
        "Jedes Ergebnis, das ein Via an einen vollen Rooftop anschließt oder "
        "eine nicht angeschlossene Halbrampe als Port-Rückweg nutzt, ist neu "
        "zu prüfen: der Blindwiderstand des Massevias (`check_ground_via.py`), "
        "die Pad-Fixture, `check_two_planes`, `check_multilayer`, die "
        "Apertur- und Via-Port-Prüfungen und die Modelle mit Abschluss-Vias "
        "je Reihe.",
        "Die Leitungsports bleiben konstruktionsbedingt auf das Nullpotential "
        "bezogen.  Wo der Bezugsleiter nicht der untere PEC ist, braucht es "
        "einen Port mit echtem Rückweg oder die Wellenauswertung.",
        "Die Diagnose aus ADR 0015 (Ladungstopologie des Serien-Vias, "
        "Eckbasis, Kontaktmodell) ist durch ADR 0016 abgelöst; der "
        "Vorzeichentest vom 13.12.2026 (`Z_SEGMENT_SIGN = −1`) war für die "
        "Leiterbahn-Enden richtig, wurde aber mit den Pad-Ports gemessen und "
        "ließ die Randvias nicht neutral."])


def appendix_a(r: Report) -> None:
    r.h1("A", "Formelzeichen und Einheiten")
    r.table(
        "Im Bericht verwendete Formelzeichen. Durchgehend SI; die einzigen Nicht-SI-Einheiten "
        "sind die, die die Interconnect-Literatur benutzt (dB, mm, pF, nH).",
        ["Zeichen", "Bedeutung", "Einheit"],
        [
            ["`Z0`", "Wellenwiderstand der Leitung", "Ω"],
            ["`L'`, `C'`", "Induktivität und Kapazität pro Längeneinheit", "H/m, F/m"],
            ["`ε_eff`", "effektive Permittivität der Leitung", "—"],
            ["`ε_r`, `tan δ`", "relative Permittivität und Verlustfaktor", "—, —"],
            ["`β`, `k0`, `k_d`", "Ausbreitungskonstante, Freiraum- und "
                                 "Dielektrikum-Wellenzahl", "rad/m"],
            ["`η0`", "Freiraumwellenwiderstand, 376.73 Ω", "Ω"],
            ["`h`, `t`", "Substrathöhe, Tiefe der Massefläche", "m"],
            ["`w`, `ℓ`", "Streifenbreite und -länge", "m"],
            ["`a`, `b`", "Via-Radius und Antipad-Radius", "m"],
            ["`h_g`", "Höhe des elektrischen Testspalts", "m"],
            ["`ncell`, `nseg`, `n_z`", "Zellen pro Substrathöhe, Via-Segmente, spektrale "
                                       "Ebenen", "—"],
            ["`Z`, `Y`, `P`", "Impedanz-, Admittanz- und Skalarpotentialmatrix", "Ω, S, V/C"],
            ["`u`, `S`", "Lösungsvektor und die Umskalierung auf Gesamtströme", "—"],
            ["`Γ`, `S11`, `S21`", "Reflexionsfaktor und Streuparameter", "—"],
        ],
        [4.4, 9.6, 2.6],
        "Die Konventionen selbst — die z-Achse, die Zeitabhängigkeit, die Spiegelebene — "
        "stehen in Abschnitt 3.2.")


# ===========================================================================
# Anhang B
# ===========================================================================
def appendix_b(r: Report) -> None:
    r.h1("B", "Reproduzierbarkeit")
    r.p("Jede Zahl in den Abschnitten 7–10 erzeugt ein Skript im Repository, und jede "
        "Abbildung `examples/report_figures.py`. Die Befehle unten bauen die Evidenz und "
        "dieses Dokument aus einem sauberen Checkout neu.")
    r.code("# Umgebung: CPython 3.11, numpy, matplotlib, Pillow\n"
           "# Windows PowerShell; aus dem Projektwurzelverzeichnis\n"
           "$env:PYTHONPATH='src'\n"
           "python -m unittest discover -s tests        # 448 Tests\n"
           "\n"
           "python examples/report_sweep.py            # schreibt docs/figures/report/data/sweep.csv\n"
           "python examples/report_figures.py          # schreibt fig01..fig11 (englisch)\n"
           "python examples/report_figures.py de       # schreibt fig01..fig11 nach de/\n"
           "python tools/build_report_de.py            # schreibt docs/PCB_EM_Implementierungsbericht.odt\n"
           "python tools/toc_pages.py de               # optional: Seitenzahlen im Inhalt")
    r.p("Die ODT ist das Ergebnis; die PDF entsteht zur Durchsicht in LibreOffice:")
    r.code("\"C:\\Program Files\\LibreOffice\\program\\soffice.exe\" --headless \\\n"
           "  --convert-to pdf --outdir docs \\\n"
           "  docs\\PCB_EM_Implementierungsbericht.odt")
    r.h2("B.1", "Was im Repository ist und was nicht")
    r.p("Die Durchlaufdaten (`docs/figures/report/data/sweep.csv`) und die Abbildungen sind "
        "eingecheckt, der Bericht baut also, ohne einen Löser erneut zu starten. Der "
        "Zweitor-Aufbau hinter dem Durchlauf kostet etwa 18 s pro Punkt bei `ncell = 10`, "
        "`nseg = 8`, `n_z = 9`; die `Z0`-Messung bei 8 Zellen pro Höhe kostet 485 s. Die "
        "Abbildungen werden neu erzeugt, nicht von Hand abgelegt, weshalb eine Änderung an "
        "einer Messzahl das Dokument im selben Commit ändert.")
    r.p("Der PDF-Seitenrenderer, mit dem während des Baus das Layout geprüft wurde, gehört "
        "nicht zum Repository: er ist ein lokales Werkzeug, und der Bericht hängt nicht von "
        "ihm ab.")
    r.p("Das Inhaltsverzeichnis ist ein statischer, klickbarer Index und kann deshalb seine "
        "eigenen Seitenzahlen nicht kennen. Sie werden von `tools/toc_pages.py` aus einer "
        "gerenderten PDF gemessen und neben den Abbildungen in `data/pages_de.json` "
        "zwischengespeichert; der Build liest die Datei und meldet, wie viele Überschriften "
        "keine Zahl haben, statt zu raten. Das Skript braucht `pypdf` und LibreOffice. Ohne "
        "es baut der Bericht trotzdem, dann hat das Inhaltsverzeichnis einfach keine "
        "Seitenzahlen.")


# ===========================================================================
# Anhang C
# ===========================================================================
def appendix_c(r: Report) -> None:
    r.h1("C", "Architekturentscheidungen")
    r.table(
        "Die sechzehn ADRs. „Durch Rücknahme geschlossen“ heißt, dass die Prämisse der "
        "Entscheidung widerlegt wurde und das Protokoll es sagt; das ist ein geschlossener "
        "ADR, kein versteckter.",
        ["ADR", "Gegenstand", "Status"],
        [
            ["0001", "Gleichmäßiges Zellgitter + Dachfunktionsbasis + FFT statt RWG + "
                     "hierarchischer Matrizen", "angenommen"],
            ["0002", "Vertikale Tore: ein Mikrostreifentor ist ein Strom durch das Substrat",
             "angenommen; Schritt 1 in Arbeit"],
            ["0003", "Der gemischte Vektorkern `GAzx`",
             "geschlossen durch Rücknahme der Prämisse — der Kreuzblock ist reine Ladung"],
            ["0004", "Sommerfeld-Auswertung im Inneren (Quelle und Beobachter auf "
                     "verschiedenen Ebenen)",
             "gelöst: Vier-Spiegel-Transfer, alle Gates bestehen"],
            ["0005", "Ein vertikales Stromelement braucht einen Radius",
             "offen — die Basis lässt sich auf `ρ = 0` nicht bauen"],
            ["0006", "Die Streifen/Via-Nahtstelle",
             "für die Nahtstelle geschlossen; `Z0` innerhalb 2 % bei 8 Zellen/Höhe"],
            ["0007", "Das Tor ist ein magnetischer Frill, und es konvergiert",
             "offen — der qualitative Defekt ist behoben; die 2.3-nH-Behauptung ist "
             "zurückgezogen (es ist die Leitung); die Basis für `h/R` < 0.5 bleibt, der "
             "gültige Bereich ist konvergiert"],
            ["0008", "Die Aperturbasis (das Antipad), gestaffelt",
             "offen — der gekoppelte Löser und die Zwei-Bereichs-Apertur bleiben"],
            ["0009", "STL- und STEP-Export ohne CAD-Kern", "angenommen (2026-11-02)"],
            ["0010", "Vier Tore jetzt, platinengroße Assemblierung als Nächstes",
             "angenommen (2026-11-02)"],
            ["0011", "Assemblierungsleistung: die Kerntabelle, nicht die Matrix",
             "angenommen (2026-11-02)"],
            ["0012", "CG-FFT für den horizontalen Block",
             "G1 auf dem geschichteten Kern bestanden (2026-11-03); Löser/Vorkonditionierer "
             "offen"],
            ["0013", "Eine Job-Datei als Integrationsgrenze",
             "angenommen; P0/P1 umgesetzt (`mom2d run`)"],
            ["0014", "Multi-Dielektrikum-Vias sind zurückgestellt",
             "zurückgestellt — das Ein-Epsilon-Via und der Mehrlagenstapel bleiben"],
            ["0015", "Das Serien-Via: ladungsneutrale Basis und der Gate-7-Blocker",
             "abgelöst durch 0016 — die Diagnose der Ladungstopologie war der "
             "nicht neutrale Anschluss"],
            ["0016", "Ladungsneutrale Via-Anschlüsse; Gate 7 ohne Port-Bezug",
             "angenommen (14.12.2026) — Gate 7 besteht 1-10 GHz (Abschnitt 19)"],
        ],
        [1.6, 10.4, 5.4],
        "`docs/adr/`. Jedes Protokoll nennt Kontext, Entscheidung, Evidenz und Restrisiko.")


# ===========================================================================
# Anhang D
# ===========================================================================
def appendix_d(r: Report) -> None:
    r.h1("D", "Bestandsaufnahme des Repositories")
    r.table(
        "Was eine Leserin findet, und wo. Zeilenzahlen sind Quellzeilen, keine Leerzeilen.",
        ["Pfad", "Inhalt"],
        [
            ["`src/mom2d/` (45 Module, ~8,500 Zeilen)",
             "Geometrie, Basis, Kernpaket (`greens/`), Assemblierung, vertikale und gemischte "
             "Assemblierung, Löser, FFT, Leitungsparameter, Tore, S-Parameter, Frill, Monopol, "
             "Coupon-/Job-Pfad"],
            ["`tests/` (54 Module, 448 Tests)",
             "die Gates aus Abschnitt 11.1; das Commit-Gate für jede Änderung an `src/`"],
            ["`validation/acceptance.md`",
             "die primäre Evidenzakte: Gates, Schwellen, Messwerte, Rücknahmen und die "
             "aktuellen Nachträge"],
            ["`docs/adr/`", "vierzehn Entscheidungsprotokolle, darunter die durch Rücknahme "
                            "geschlossenen"],
            ["`docs/planning-assumptions.md`",
             "Annahmen A1–A6, B1–B8, C1–C4, D1–D8, mit den widerlegten markiert"],
            ["`examples/`", "die Vierschicht-Demo, das 3-D-Rendering, die Studie zu den "
                            "Toroptionen, der Durchlauf und der Abbildungsgenerator"],
            ["`tools/`", "die Prüfskripte hinter den Zahlen (`check_microstrip_z0`, "
                         "`check_via_line_sparams`, …), der ODT-Schreiber, der "
                         "Inhaltsverzeichnis-Paginierer und der Bau dieses Berichts"],
        ],
        [5.4, 11.2],
        "`24PM1B_05.pdf` ist ein Herstellerdatenblatt, das als nicht versionierte Referenz "
        "gehalten wird und nicht Teil des Ergebnisses ist.")


def main() -> None:
    r = Report("2.5D-Planar-MoM-Simulator für Mehrlagen-PCBs",
               "PCB-EM-Projekt",
               "Umsetzungsbericht: gemessenes Verhalten, offene Gates und der "
               "Genauigkeitsplan",
               header="2.5D-Planar-MoM für Mehrlagen-PCBs — Umsetzungsbericht",
               toc_title="Inhalt")
    cover(r)
    control(r)
    summary(r)
    scope(r)
    architecture(r)
    discretisation(r)
    kernel(r)
    assembly(r)
    line_params(r)
    vertical_structures(r)
    port(r)
    sparams(r)
    validation(r)
    limitations(r)
    plan(r)
    roadmap(r)
    addendum_2026_11_08(r)
    addendum_2026_11_09(r)
    addendum_2026_11_09_logging(r)
    addendum_2026_11_10_gui(r)
    addendum_2026_11_10_subgrid(r)
    nachtrag_2026_12_14_gate7(r)
    appendix_a(r)
    appendix_b(r)
    appendix_c(r)
    appendix_d(r)

    labels = [f"{n}  {t}" if n else t for _lvl, n, t, _a in r.headings]
    if os.path.exists(PAGES):
        with open(PAGES, encoding="utf-8") as fh:
            by_label = json.load(fh)
        r.pages = {lab: by_label[lab] for lab in labels if lab in by_label}
        missing = len(labels) - len(r.pages)
        if missing:
            print(f"Warnung: {missing} Überschrift(en) ohne Seitenzahl")
    os.makedirs(DATA, exist_ok=True)
    with open(HEADINGS, "w", encoding="utf-8") as fh:
        json.dump(labels, fh, indent=1, ensure_ascii=False)
    r.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
