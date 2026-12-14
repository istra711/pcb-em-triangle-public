"""Build ``docs/Gate7_Befund_und_Plan.odt`` and the English twin.

    python tools/build_gate7_findings.py            # both languages
    python tools/build_gate7_findings.py --lang de  # one

The document records every measurement of the Gate 7 investigation, the
quantified remainder, and the plan with abort criteria.  Both languages are
rendered from one block list, so the numbers cannot drift apart.

All numbers come from this repository: ``validation/gate7/SUMMARY.md``,
``validation/acceptance.md``, ``validation/gate7/cst/`` and the JSON artefacts
under ``validation/gate7/``.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from odt_builder import Report  # noqa: E402
from build_linkedin_article import add_toc_page_numbers  # noqa: E402


class GermanReport(Report):
    def table(self, *args, **kwargs):
        kwargs.setdefault("label", "Tabelle")
        return super().table(*args, **kwargs)


# ---------------------------------------------------------------------------
# numbers -- one source for both languages
# ---------------------------------------------------------------------------
GATE7 = [
    ("1", "0,0283", "0,0171", "0,0112", "0,9996", "0,9993", "+0,002", "PASS"),
    ("2", "0,0755", "0,0157", "0,0598", "0,9969", "0,9999", "-0,025", "FAIL"),
    ("3", "0,1410", "0,0157", "0,1253", "0,9893", "0,9998", "-0,092", "FAIL"),
    ("4", "0,2227", "0,0183", "0,2044", "0,9728", "1,0002", "-0,241", "FAIL"),
    ("5", "0,3414", "0,0222", "0,3192", "0,9327", "1,0004", "-0,609", "FAIL"),
    ("6", "0,6610", "0,0263", "0,6347", "0,7348", "1,0009", "-2,684", "FAIL"),
    ("8", "0,7473", "0,0349", "0,7124", "0,6608", "1,0018", "-3,614", "FAIL"),
    ("10", "0,9110", "0,0576", "0,8534", "0,3164", "1,0023", "-10,015", "FAIL"),
]

CST_LINES = [
    ("symmetrisch, kein Luftspalt (veröffentlichte Referenz)", "52,28", "3,6600"),
    ("Luftspalt 0,750 mm, PEC bei -1,262 mm (lfl-Modell)", "64,66", "3,3461"),
    ("symmetrisch, 50 µm Streifen", "47,03", "3,6600"),
    ("Luftspalt, 50 µm Streifen", "58,84", "3,3226"),
]

CST_TRANS = [
    ("1", "0,0226", "0,0171", "+0,0055", "0,9998", "+0,004", "PASS"),
    ("2", "0,0411", "0,0157", "+0,0254", "0,9992", "-0,006", "PASS"),
    ("3", "0,0525", "0,0157", "+0,0368", "0,9987", "-0,010", "PASS"),
    ("4", "0,0561", "0,0183", "+0,0378", "0,9988", "-0,012", "PASS"),
    ("5", "0,0546", "0,0222", "+0,0324", "0,9990", "-0,012", "PASS"),
    ("6", "0,0567", "0,0263", "+0,0304", "0,9985", "-0,021", "PASS"),
    ("8", "0,0990", "0,0349", "+0,0641", "0,9942", "-0,066", "FAIL"),
    ("10", "0,1600", "0,0576", "+0,1024", "0,9889", "-0,117", "FAIL"),
]

JUNCTION = [
    ("CST, 1 GHz", "+2,14", "+0,340", "-0,520"),
    ("CST, 2 GHz", "+4,23", "+0,336", "-0,486"),
    ("CST, 3 GHz", "+6,19", "+0,329", "-0,434"),
    ("CST, 5 GHz", "+10,04", "+0,319", "-0,253"),
    ("MoM, 5 GHz", "+31,42", "+1,000", "+0,563"),
]

LINES_EPS = [
    ("1", "4,0092", "3,8336"),
    ("2", "4,0689", "3,8555"),
    ("3", "4,1281", "3,8799"),
    ("5", "4,3333", "4,3322"),
]

EXCLUDED = [
    ("Baseline (thin wire, 0,25 mm, margin 12)",
     "Baseline (thin wire, 0.25 mm, margin 12)",
     "0,3414", "0,9327", "Referenz", "reference"),
    ("Gitter 0,125 mm (8009 Unbekannte)",
     "0.125 mm grid (8009 unknowns)",
     "0,3213", "0,9398", "hilft 0,02", "helps by 0.02"),
    ("Antipad 0,375 mm", "Antipad 0.375 mm",
     "0,4040", "0,9080", "schlechter", "worse"),
    ("Antipad 1,000 mm", "Antipad 1.000 mm",
     "0,3373", "0,9337", "neutral", "neutral"),
    ("Margin 8 / 16 / 20", "Margin 8 / 16 / 20",
     "0,4287 / 0,3239 / 0,3220", "0,8934 / 0,9399 / 0,9403",
     "gesättigt", "saturated"),
    ("Stitch step 2 / 3 (dichter)", "Stitch step 2 / 3 (denser)",
     "0,3819 / 0,3599", "0,9130 / 0,9238", "schlechter", "worse"),
    ("4-Filament-Volume-Via", "4-filament volume via",
     "0,3248", "0,9375", "neutral", "neutral"),
    ("Node-Weld (a3-Zelle)", "Node weld (a3 cell)",
     "0,7485", "0,6352", "Nahe-Off", "near-open"),
    ("Ein-Zellen-Überlappung", "One-cell strip overlap",
     "0,7519 / 0,7433", "0,6322 / 0,6417", "Nahe-Off", "near-open"),
    ("Flächenkontakt (Knoten)", "Area contact (node)",
     "0,3787", "0,9160", "schlechter", "worse"),
    ("nseg 3 / 4 / 6", "nseg 3 / 4 / 6",
     "0,3952 / 0,4105 / 0,4504", "0,9118 / 0,9052 / 0,8826",
     "monoton schlechter", "monotonically worse"),
    ("Ladungsneutraler Corner", "Charge-neutral corner",
     "0,4189", "0,8981", "schlechter", "worse"),
    ("Pad allein, gerade Leitung", "Pad alone, straight line",
     "0,0246", "—", "Pad ausgeschlossen", "pad excluded"),
    ("openEMS lfl, height = 1262 µm", "openEMS lfl, height = 1262 µm",
     "0,991", "0,318", "Port reflektiert", "port reflects"),
    ("CST Wellenleiter-Port (sub-face)", "CST waveguide port (sub-face)",
     "0,9376", "0,2282", "Mode nicht angeregt", "mode not launched"),
]

PERF = [
    ("Gate-7-Pfad: direktes LU, 2133 Unbekannte",
     "Gate 7 path: direct LU, 2133 unknowns",
     "146 s / Frequenzpunkt", "146 s / frequency point", "unverändert", "unchanged"),
    ("Kernel-Tabellenaufbau (10×6-Board)",
     "Kernel table build (10x6 board)",
     "1,2 s", "1.2 s", "linear × Bildanzahl, ~6 s",
     "linear in image count, ~6 s"),
    ("FFT-Matvec bei 20k Unbekannten", "FFT matvec at 20k unknowns",
     "12 ms", "12 ms", "~30-50 ms", "~30-50 ms"),
    ("Circulant-Padding y (26 Zellen)", "Circulant padding y (26 cells)",
     "54", "54", "80-135", "80-135"),
    ("Speicher der Spektren", "Memory of the spectra",
     "1×", "1x", "1,5-2,5×", "1.5-2.5x"),
    ("Testsuite", "Test suite", "693 Tests, 25:40", "693 tests, 25:40",
     "unverändert", "unchanged"),
]

FILES = [
    ("docs/adr/0016-neutral-welds.md", "Ursache, Entscheidung, Folgen",
     "cause, decision, consequences"),
    ("src/mom2d/weld.py", "ladungsneutrale Anschlüsse",
     "charge-neutral welds"),
    ("tools/check_gate7_waves.py", "Gate 7 ohne Port-Bezug",
     "Gate 7 without port references"),
    ("validation/gate7/waves/", "Ergebnisse je Frequenz (JSON)",
     "results per frequency (JSON)"),
    ("tests/test_neutral_weld.py", "Ladungsregel und Plattenschleife",
     "charge rule and plate loop"),
    ("validation/gate7/SUMMARY.md",
     "alle AP-0-AP-5-Zahlen, Referenzaudit, Diagnostik",
     "all AP 0-AP 5 numbers, reference audit, diagnostics"),
    ("validation/acceptance.md", "Gate-7-Status, Suchraum, Befunde",
     "Gate 7 status, search space, findings"),
    ("validation/gate7/cst/README.md",
     "CST-Referenz; CST-Dateien nur lokal, nicht im Repo",
     "CST reference; CST files local only, not in repo"),
    ("validation/reference/ems_strip2msl_5mm.csv", "5-mm-Referenz (openEMS)",
     "5 mm reference (openEMS)"),
    ("validation/reference/ems_strip2msl_5mm_fine.csv",
     "125-µm-Konvergenzreferenz", "125 um convergence reference"),
    ("tools/check_gate7_5mm.py", "Gate-7-Tabelle, alle Varianten",
     "Gate 7 table, all variants"),
    ("tools/compare_gate7_deembed.py", "Junction-De-Embedding CST gegen MoM",
     "junction de-embedding CST vs MoM"),
    ("tools/deembed_gate7_port.py", "Pad-Charakterisierung (TRL-Gerüst)",
     "pad characterisation (TRL scaffold)"),
    ("tools/check_corner_charge.py", "Divergenzen der Übergangsspalte",
     "divergences of the junction column"),
    ("tools/check_pad_fixture.py", "Pad als Shunt-Element",
     "pad as a shunt element"),
    ("src/mom2d/ground_transition.py", "Übergangsmodell, alle Varianten",
     "transition model, all variants"),
    ("src/mom2d/basis.py", "RooftopSpace, split_edges / skip_edges",
     "RooftopSpace, split_edges / skip_edges"),
    ("docs/openEMS_Port_Problem.odt", "Community-Dokument zum Portproblem",
     "community document on the port problem"),
]


def excluded_rows(de: bool) -> list[list[str]]:
    return [[r[0] if de else r[1], r[2], r[3], r[4] if de else r[5]]
            for r in EXCLUDED]


def perf_rows(de: bool) -> list[list[str]]:
    return [[r[0] if de else r[1], r[2] if de else r[3],
             r[4] if de else r[5]] for r in PERF]


def file_rows(de: bool) -> list[list[str]]:
    return [[r[0], r[1] if de else r[2]] for r in FILES]

# ---------------------------------------------------------------------------
# the document, both languages
# ---------------------------------------------------------------------------
_OLD_BLOCKS: list[tuple] = [
    ("h1", "1", "Kurzfassung", "Executive summary"),
    ("lead",
     "Gate 7 ist offen. Der 1-GHz-Punkt besteht, 2-10 GHz scheitern. Der "
     "Suchraum ist abgeschlossen: neunzehn gemessene Varianten, keine schließt "
     "die Lücke. Der Restfehler ist auf zwei Zahlen eingegrenzt.",
     "Gate 7 is open. The 1 GHz point passes, 2-10 GHz fail. The search space "
     "is closed: nineteen measured variants, none closes the gap. The "
     "remainder is pinned down to two numbers."),
    ("bul",
     ["**Die Referenz ist erreichbar.** Der volle CST-2021-Übergang liegt bei "
      "1-6 GHz innerhalb der Toleranz (5 GHz 0,0546 / 0,9990). Der Fehler ist "
      "also im MoM, nicht in der Referenz.",
      "**Der Restfehler ist quantifiziert.** Nach Entfernen derselben 5+5 mm "
      "Leitungen aus beiden Solvern braucht das MoM **-0,68 nH** Serie und "
      "**-0,81 pF** Shunt gegen CST.",
      "**Verfeinerung hilft nicht.** `nseg` 2 → 6 verschlechtert monoton "
      "(0,3414 → 0,4504). Das Modell über-induziert systematisch; der Rückweg "
      "ist zu schwach, nicht die Via zu grob.",
      "**Leitung und Port sind es nicht.** Die Linien sind 7 % zu langsam, das "
      "Pad reflektiert allein nur 0,0246.",
      "**Nächster Schritt:** zuerst die Voraussetzungen klären — FFT gegen "
      "dicht, Leitung über vernetzter Masse, Energiebilanz —, dann den "
      "Rückweg modellieren."],
     ["**The reference is achievable.** The full CST 2021 transition is inside "
      "the tolerance at 1-6 GHz (5 GHz 0.0546 / 0.9990). The error is in the "
      "MoM, not in the reference.",
      "**The remainder is quantified.** After removing the same 5+5 mm lines "
      "from both solvers the MoM needs **-0.68 nH** series and **-0.81 pF** "
      "shunt against CST.",
      "**Refinement does not help.** `nseg` 2 → 6 degrades monotonically "
      "(0.3414 → 0.4504). The model over-inducts systematically; the return "
      "path is too weak, not the via too coarse.",
      "**Neither the line nor the port is the cause.** The lines are 7 % slow, "
      "the pad alone reflects only 0.0246.",
      "**Next step:** settle the prerequisites first — FFT against dense, line "
      "over meshed ground, energy balance — then model the return path."]),

    ("h1", "2", "Ausgangslage und Kriterien", "Starting point and criteria"),
    ("p",
     "Aufgabe ist der Nachweis, dass der 2,5D-MoM einen realen "
     "Stripline-zu-Microstrip-Übergang mit Durchkontaktierung und Antipad so "
     "rechnet, dass er eine unabhängige 3D-Referenz trifft. Die Referenz ist "
     "der publizierte openEMS-Tutorialfall `StripLine2MSL.m`, entzerrt auf "
     "±5 mm.",
     "The task is to show that the 2.5D MoM computes a real stripline-to-"
     "microstrip transition with a through-via and an antipad closely enough "
     "to match an independent 3D reference. The reference is the published "
     "openEMS tutorial `StripLine2MSL.m`, de-embedded to ±5 mm."),
    ("tbl", "Gate-7-Kriterien", "Gate 7 criteria",
     ["Größe", "Schwelle"], ["Quantity", "Threshold"],
     (lambda de: [["|dS11| bei 1, 2, 3, 5, 10 GHz" if de
                   else "|dS11| at 1, 2, 3, 5, 10 GHz", "< 0,05"],
                  ["|dS21| bei 1, 2, 3, 5, 10 GHz" if de
                   else "|dS21| at 1, 2, 3, 5, 10 GHz", "< 0,5 dB"],
                  ["Kontrollpunkte 4, 6, 8 GHz" if de
                   else "control points 4, 6, 8 GHz",
                   "dokumentiert" if de else "documented"],
                  ["Passivität" if de else "Passivity", "<= 1,02"],
                  ["Residuum" if de else "Residual", "<= 1e-7"],
                  ["Phase", "dokumentiert, kein Kriterium" if de
                   else "documented, not a criterion"],
                  ["Rechenweg" if de else "Solver path",
                   "FFT-Matvec + direktes LU, keine iterativen Ergebnisse" if de
                   else "FFT matvec + direct LU, no iterative results"]]),
     [5.6, 5.4], "docs/Gate7_Abschlussplan.odt"),
    ("tbl", "Modell und Schichtaufbau", "Model and stack",
     ["Größe", "Wert"], ["Quantity", "Value"],
     (lambda de: [["Zellen" if de else "Cells",
                   "0,25 mm (Kontrolle 0,125 mm)" if de else "0.25 mm (0.125 mm control)"],
                  ["Stripline / Microstrip", "5 mm / 5 mm ab Bezugsebene" if de
                   else "5 mm / 5 mm from the reference plane"],
                  ["Breite" if de else "Width",
                   "0,5 mm, 2 Zellen" if de else "0.5 mm, 2 cells"],
                  ["Substrate", "0,512 mm / 0,254 mm, eps_r 3,66, verlustfrei" if de
                   else "0.512 mm / 0.254 mm, eps_r 3.66, lossless"],
                  ["Mittelmass" if de else "Middle ground",
                   "z = 0,254 mm, Antipad 0,625 mm" if de
                   else "z = 0.254 mm, antipad 0.625 mm"],
                  ["Via", "r = 0,25 mm, nseg = 2, Dünndraht" if de
                   else "r = 0.25 mm, nseg = 2, thin wire"],
                  ["Unbekannte" if de else "Unknowns",
                   "2133; 8009 bei 0,125 mm" if de else "2133; 8009 at 0.125 mm"],
                  ["Port", "lokales Pad + eine Zelle Spalt, 50 Ω" if de
                   else "local pad + one-cell gap, 50 Ω"]]),
     [5.0, 6.0], "src/mom2d/ground_transition.py"),
    ("tbl", "Baseline gegen die 5-mm-Referenz", "Baseline against the 5 mm reference",
     ["f/GHz", "|S11|", "ref", "dS11", "|S21|", "ref", "dS21/dB", "Ergebnis"],
     ["f/GHz", "|S11|", "ref", "dS11", "|S21|", "ref", "dS21/dB", "Result"],
     [list(r) for r in GATE7],
     [1.5, 2.0, 2.0, 2.0, 2.0, 2.0, 2.1, 3.0], "tools/check_gate7_5mm.py"),

    ("h1", "3", "Referenz-Audit", "Reference audit"),
    ("h2", "3.1", "Die Messebenen liegen bei ±10 mm, nicht ±5 mm",
     "The measurement planes are at ±10 mm, not ±5 mm"),
    ("p",
     "`MeasPlaneShift` wird in `AddStripLinePort` und `AddMSLPort` von `start` "
     "des Ports gerechnet, nicht vom Übergang: "
     "`measplanepos = start + direction * MeasPlaneShift`. Bei 15 mm Leitungen "
     "und 5 mm Shift liegen die Ebenen bei **±10 mm**. Die 1-GHz-Phase bestätigt "
     "es: -45,1° bei 10 mm, -22,7° bei 5 mm.",
     "`MeasPlaneShift` in `AddStripLinePort` and `AddMSLPort` is measured from "
     "the port `start`, not from the transition: "
     "`measplanepos = start + direction * MeasPlaneShift`. With 15 mm lines and "
     "a 5 mm shift the planes sit at **±10 mm**. The 1 GHz phase confirms it: "
     "-45.1° at 10 mm, -22.7° at 5 mm."),
    ("h2", "3.2", "5-mm-Referenz, Konvergenz, Bezugsimpedanz",
     "5 mm reference, convergence, reference impedance"),
    ("bul",
     ["Neue Referenz mit `meas_shift = 10000` µm: "
      "`validation/reference/ems_strip2msl_5mm.csv`.",
      "125-µm-Gitter gegen 250 µm: |S11| ändert sich um höchstens 0,025, |S21| "
      "um 0,013 dB, Phase um 5,44°; die Referenz ist bei der 0,05-Toleranz "
      "konvergiert.",
      "`calcPort(..., 'RefImpedance', 50)` lässt `ZL_ref` bei 52,03 Ω. Die "
      "CSV-Wellen sind linienbezogen, nicht auf 50 Ω. Renormierung auf 52,03 Ω "
      "ändert 5 GHz von 0,341 auf 0,349 — nicht der Hauptfehler, aber der "
      "Vergleich braucht eine gemeinsame Impedanz."],
     ["New reference with `meas_shift = 10000` µm: "
      "`validation/reference/ems_strip2msl_5mm.csv`.",
      "125 µm grid against 250 µm: |S11| changes by at most 0.025, |S21| by "
      "0.013 dB, phase by 5.44°; the reference is converged at the 0.05 "
      "tolerance.",
      "`calcPort(..., 'RefImpedance', 50)` leaves `ZL_ref` at 52.03 Ω. The CSV "
      "waves are line-referenced, not 50 Ω. Renormalising to 52.03 Ω changes "
      "5 GHz from 0.341 to 0.349 — not the main error, but the comparison needs "
      "one common impedance."]),

    ("h1", "4", "Moden-Identifikation", "Mode identification"),
    ("p",
     "Sonnet Lite 17.56, HFSS 2021 R1 und CST 2021.5 lösen denselben "
     "Querschnitt. Entscheidend ist, welche der beiden möglichen Leitungen der "
     "openEMS-Port anregt.",
     "Sonnet Lite 17.56, HFSS 2021 R1 and CST 2021.5 solve the same "
     "cross-section. The decisive question is which of the two possible lines "
     "the openEMS port launches."),
    ("tbl", "Querschnitte in drei Solvern", "Cross-sections in three solvers",
     ["Querschnitt", "Z0 / Ω (CST)", "eps_eff (CST)", "Z0 / Ω (Sonnet)"],
     ["Cross-section", "Z0 / Ω (CST)", "eps_eff (CST)", "Z0 / Ω (Sonnet)"],
     [["symmetrisch, kein Luftspalt", "52,28", "3,6600", "51,95"],
      ["Luftspalt 0,750 mm", "64,66", "3,3461", "63,56"],
      ["symmetrisch, 50 µm Streifen", "47,03", "3,6600", "—"],
      ["Luftspalt, 50 µm Streifen", "58,84", "3,3226", "—"]],
     [5.0, 3.0, 3.0, 3.0], "validation/gate7/cst/README.md"),
    ("h2", "4.1", "Die veröffentlichte Referenz ist die symmetrische",
     "The published reference is the symmetric one"),
    ("p",
     "Das Tutorial hat **keinen** Luftspalt: `mesh.z` beginnt bei "
     "`-strip_substrate_thickness = -512 µm`, die zmin-Randbedingung ist PEC. "
     "Port (52,03 Ω / 3,66) und Linie sind beide symmetrisch, und das "
     "MoM-Modell (52,95 Ω / 3,66) trifft sie. Die 0,750 mm Luftspalt gehören "
     "zum separaten Like-for-like-Modell `lfl_strip2msl.m`, dessen "
     "`height = 512`-Port die symmetrische Mode anregt, während die Linie die "
     "Luftspalt-Mode ist — deshalb ist `ems_strip2msl_lfl_coarse_UNUSABLE.csv` "
     "unbrauchbar (|S11| = 0,995 bei 1 GHz).",
     "The tutorial has **no** air gap: `mesh.z` starts at "
     "`-strip_substrate_thickness = -512 µm` and the zmin boundary is PEC. Port "
     "(52.03 Ω / 3.66) and line are both symmetric, and the MoM model "
     "(52.95 Ω / 3.66) matches. The 0.750 mm air gap belongs to the separate "
     "like-for-like model `lfl_strip2msl.m`, whose `height = 512` port launches "
     "the symmetric mode while the line is the air-gap mode — which is why "
     "`ems_strip2msl_lfl_coarse_UNUSABLE.csv` is unusable (|S11| = 0.995 at "
     "1 GHz)."),
    ("h2", "4.2", "HFSS-Phase neu gelesen", "HFSS phase re-read"),
    ("p",
     "Die frühere Deutung „HFSS bestätigt die symmetrische 3,66-Mode“ ist "
     "zurückgenommen. `hfss_line2.py` enthält die `AirGap`-Box, ist also das "
     "Luftspalt-Modell. +100° bei 10 GHz ist die Luftspalt-Phase (-439°, "
     "gefaltet -79°) nach einem 180°-Portvorzeichen; die symmetrische 3,66-Linie "
     "wäre -459° (gefaltet -99°), kein 180°-Flip.",
     "The earlier reading \"HFSS confirms the symmetric 3.66 mode\" is "
     "withdrawn. `hfss_line2.py` contains the `AirGap` box, i.e. the air-gap "
     "model. +100° at 10 GHz is the air-gap phase (-439°, wrapped -79°) after a "
     "180° port-polarity flip; the symmetric 3.66 line would be -459° (wrapped "
     "-99°), not a 180° flip."),

    ("p",
     "**HFSS nur lokal (14.12.2026).**  Es sind keine HFSS-Projekt-, "
     "Ergebnis- oder Skriptdateien im Repository (auch nicht in der "
     "Historie); `hfss_line2.py` ist nicht Teil des Repos.  Die hier "
     "genannten HFSS-Zahlen sind vorläufig, bis die Lizenzfrage geklärt ist, "
     "und HFSS-Artefaktmuster sind in `.gitignore` eingetragen.",
     "**HFSS local only (2026-12-14).**  There are no HFSS project, result or "
     "script files in the repository (nor in its history); `hfss_line2.py` is "
     "not part of the repository.  The HFSS numbers quoted here are "
     "provisional until the license question is answered, and HFSS artefact "
     "patterns are ignored by `.gitignore`."),
    ("h1", "5", "CST 2021 als dritte 3D-Referenz",
     "CST 2021 as a third 3D reference"),
    ("p",
     "**Nur lokal (14.12.2026, Lizenzklärung ausstehend).** Die CST-Projektdateien, "
     "Ergebnis-CSVs und CST-Skripte sind nicht mehr im öffentlichen Repository; "
     "sie liegen außerhalb des Projektordners im Schwesterverzeichnis "
     "`PCB_MoM_Triangle_external/CST/`. Die hier "
     "zitierten CST-Zahlen bleiben vorläufig CST-gestützte Evidenz.",
     "**Local only (2026-12-14, license clarification pending).** The CST "
     "project files, result CSVs and CST scripts are no longer in the public "
     "repository; they live outside the project folder in the sibling "
     "directory `PCB_MoM_Triangle_external/CST/`. "
     "The CST numbers quoted here remain provisional CST-derived evidence."),
    ("p",
     "CST 2021.5 läuft skriptgesteuert über "
     "`C:\\Program Files (x86)\\CST Studio Suite 2021\\AMD64\\python\\python.exe` "
     "mit `cst.interface`. Der Stolperstein war der fehlende `With Units`-Block: "
     "ohne ihn rechnet CST in Metern und Hz, und der Transientensolver bricht "
     "mit „extremely long simulation time“ ab.",
     "CST 2021.5 runs scripted through "
     "`C:\\Program Files (x86)\\CST Studio Suite 2021\\AMD64\\python\\python.exe` "
     "with `cst.interface`. The trap was the missing `With Units` block: "
     "without it CST works in metres and Hz and the transient solver aborts "
     "with \"extremely long simulation time\"."),
    ("h2", "5.1", "Voller Übergang", "Full transition"),
    ("p",
     "20-mm-Modell mit 5 mm Stripline, 5 mm Microstrip, 0,25 mm Via, "
     "0,625 mm Antipad, 10 µm Mittelmass und diskreten Ports an den "
     "±5-mm-Ebenen. PEC-Seitenwände bei ±3 mm.",
     "20 mm model with 5 mm stripline, 5 mm microstrip, 0.25 mm via, 0.625 mm "
     "antipad, 10 µm middle ground and discrete ports at the ±5 mm planes. PEC "
     "side walls at ±3 mm."),
    ("tbl", "CST-Vollübergang gegen die 5-mm-Referenz",
     "CST full transition against the 5 mm reference",
     ["f/GHz", "CST |S11|", "ref", "dS11", "CST |S21|", "dS21/dB", "Ergebnis"],
     ["f/GHz", "CST |S11|", "ref", "dS11", "CST |S21|", "dS21/dB", "Result"],
     [list(r) for r in CST_TRANS],
     [1.6, 2.4, 2.0, 2.2, 2.4, 2.4, 3.0], "CST transition_10um.csv (local only, not in repo)"),
    ("note",
     "Befund", "Finding",
     "Die Magnituden-Gate ist bei **1-6 GHz erfüllt**, nur 8/10 GHz S11 fällt. "
     "Der Kontrolllauf mit 1 µm Mittelmass besteht 1-6 GHz ebenfalls, ist bei "
     "8/10 GHz aber schlechter (0,1177 / 0,1803); der 10-GHz-Punkt ist also "
     "nicht konvergiert. Die Referenz ist physikalisch erreichbar — der "
     "MoM-Fehler ist ein Modellfehler.",
     "The magnitude gate **passes at 1-6 GHz**; only 8/10 GHz S11 fails. The "
     "1 µm middle-ground control passes 1-6 GHz too but is worse at 8/10 GHz "
     "(0.1177 / 0.1803), so the 10 GHz point is not converged. The reference is "
     "physically achievable — the MoM error is a model error."),
    ("h2", "5.2", "Wellenleiter-Port: negativ", "Waveguide port: negative"),
    ("p",
     "Ein freier Sub-Face-Wellenleiter-Port lieferte 0,9376 / 0,2282 bei 1 GHz: "
     "der gepickte Teil der Stirnfläche regt die Leitungsmode nicht an. "
     "Diskrete Ports sind für dieses Modell die richtige Wahl.",
     "A free sub-face waveguide port gave 0.9376 / 0.2282 at 1 GHz: the picked "
     "part of the end face does not launch the line mode. Discrete ports are "
     "the right choice for this model."),

    ("h1", "6", "Der quantifizierte Restfehler",
     "The quantified remainder"),
    ("h2", "6.1", "Junction-De-Embedding", "Junction de-embedding"),
    ("p",
     "Entfernt man aus der CST- und der MoM-S-Matrix dieselben 5+5 mm "
     "Leitungen, bleibt der Übergang allein übrig. Ergebnis als "
     "Pi-Ersatzschaltbild:",
     "Removing the same 5+5 mm lines from the CST and the MoM S-matrix leaves "
     "the transition alone. Result as a pi equivalent:"),
    ("tbl", "Übergang nach Entzerrung der Leitungen",
     "Transition after de-embedding the lines",
     ["Quelle", "Zs / Ω", "L / nH", "Shunt-C / pF"],
     ["Source", "Zs / Ω", "L / nH", "Shunt C / pF"],
     [list(r) for r in JUNCTION],
     [4.0, 4.0, 3.0, 3.6], "tools/compare_gate7_deembed.py"),
    ("p",
     "Die physikalische Junction ist induktiv **mit weniger** Shunt-Kapazität "
     "als eine gerade Leitung (das Antipad nimmt Masse weg). Das MoM hat "
     "gleichzeitig **+0,68 nH** und **+0,81 pF** — eine Slow-Wave-Junction, "
     "kein falscher Barrel. Das ist die Zielgröße für jede weitere Änderung.",
     "The physical junction is inductive **with less** shunt capacitance than a "
     "straight line (the antipad removes ground). The MoM has **+0.68 nH** and "
     "**+0.81 pF** at once — a slow-wave junction, not a wrong barrel. That is "
     "the target for any further change."),
    ("h2", "6.2", "Leitungsaudit: das Modell ist 7 % zu langsam",
     "Line audit: the model is 7 % slow"),
    ("p",
     "Zwei Längen (4 und 8 mm) mit demselben Pad an beiden Enden; die Pads "
     "kürzen sich in der Phasendifferenz heraus. Damit ist `eps_eff` gemessen "
     "statt angenommen:",
     "Two lengths (4 and 8 mm) with the same pad at both ends; the pads cancel "
     "in the phase difference. This *measures* `eps_eff` instead of assuming "
     "it:"),
    ("tbl", "Gemessenes eps_eff der Modellleitungen",
     "Measured eps_eff of the model lines",
     ["f/GHz", "Stripline", "Microstrip", "Sollwert"],
     ["f/GHz", "Stripline", "Microstrip", "Nominal"],
     [list(r) + ["3,660 / ~2,94" if r[0] == "5" else ""] for r in LINES_EPS],
     [2.4, 3.4, 3.4, 4.4], "tools/check_pad_fixture.py"),
    ("p",
     "Ein mit der Frequenz **steigendes** `eps_eff` ist in einem verlustfreien "
     "Stapel keine Dispersion. Es ist die endliche, randgestitchte "
     "Mittelmassen-Fläche, die als Teil des Rückwegs wirkt. Bei 5 GHz sind das "
     "**~16°** der 44°-Phasenlücke (5,1° Stripline + 11,3° Microstrip), als "
     "Ersatzglied etwa **0,35 nH und 0,13 pF** — die Hälfte der -0,68 nH, die "
     "das Junction-De-Embedding verlangt. Eine frühere Fassung dieses "
     "Dokuments nannte 5-8°; das zählte nur die Stripline. Die 52,95 Ω / 3,66 "
     "stammen außerdem aus dem Fixture über dem analytischen PEC, nicht aus "
     "dem Gate-7-Aufbau.",
     "An `eps_eff` that **rises** with frequency is not dispersion in a "
     "lossless stack. It is the finite, edge-stitched middle-ground patch "
     "acting as part of the return path. At 5 GHz that is **~16°** of the 44° "
     "phase gap (5.1° stripline + 11.3° microstrip), about **0.35 nH and "
     "0.13 pF** as a lumped pair — half of the -0.68 nH the junction "
     "de-embedding asks for. An earlier revision of this document said 5-8°; "
     "that counted the stripline only. The 52.95 Ω / 3.66 figure also comes "
     "from the fixture over the analytic PEC, not from the Gate 7 stack."),
    ("h2", "6.3", "Vertikale Diskretisierung: der entscheidende Kontrolllauf",
     "Vertical discretisation: the decisive control"),
    ("p",
     "Die Via-Kette läuft von z = 0 bis 0,766 mm. `nseg` teilt sie; bei "
     "`nseg = 3` liegt ein Knoten bei 0,2553 mm, also praktisch in der Ebene "
     "der Mittelmass (0,254 mm).",
     "The via chain runs from z = 0 to 0.766 mm. `nseg` splits it; at "
     "`nseg = 3` a node sits at 0.2553 mm, i.e. practically in the "
     "middle-ground plane (0.254 mm)."),
    ("tbl", "Via-Segmentierung bei 5 GHz", "Via segmentation at 5 GHz",
     ["nseg", "|S11|", "|S21|", "Knoten bei z = 0,254 mm"],
     ["nseg", "|S11|", "|S21|", "Node at z = 0.254 mm"],
     (lambda de: [["2", "0,3414", "0,9327", "nein" if de else "no"],
                  ["3", "0,3952", "0,9118", "ja" if de else "yes"],
                  ["4", "0,4105", "0,9052", "nein" if de else "no"],
                  ["6", "0,4504", "0,8826", "nein" if de else "no"]]),
     [2.4, 3.2, 3.2, 4.8], "validation/gate7/nseg*.json"),
    ("p",
     "`nseg = 2` hat keinen Knoten in der Mittelmass-Ebene und ist trotzdem der "
     "beste Wert; mit feinerer Unterteilung wächst die Induktivität monoton. "
     "Ein Auflösungsfehler verhält sich umgekehrt. Das Modell "
     "**über-induziert systematisch** — der Rückweg ist zu schwach.",
     "`nseg = 2` has no node in the middle-ground plane and is still the best "
     "value; finer segmentation grows the inductance monotonically. A "
     "resolution error behaves the other way. The model **systematically "
     "over-inducts** — the return path is too weak."),
    ("h2", "6.4", "Corner-Ladung: gemessen und ausgeschlossen",
     "Corner charge: measured and excluded"),
    ("p",
     "`tools/check_corner_charge.py` liest die Divergenzen der verschmolzenen "
     "Übergangsspalte direkt: horizontale Rampe -4000 1/m, vertikale Endrampe "
     "-2611 1/m, gleiches Vorzeichen, Summe -6611 1/m, Ladeenergie **×2,73**. "
     "Der diskrete Strom ist am Übergang nicht divergenzfrei. Mit umgekehrtem "
     "Relativvorzeichen (`vertical.Z_SEGMENT_SIGN = -1`) wird der Corner neutral "
     "(×0,12) — und der Übergang **schlechter**: 0,4189 / 0,8981. Die "
     "Corner-Ladung ist also nicht die Ursache.",
     "`tools/check_corner_charge.py` reads the divergences of the merged "
     "junction column directly: horizontal ramp -4000 1/m, vertical end ramp "
     "-2611 1/m, same sign, sum -6611 1/m, charge energy **×2.73**. The "
     "discrete current is not solenoidal at the corner. With the relative sign "
     "flipped (`vertical.Z_SEGMENT_SIGN = -1`) the corner becomes neutral "
     "(×0.12) — and the transition gets **worse**: 0.4189 / 0.8981. The corner "
     "charge is therefore not the cause."),

    ("h1", "7", "Suchraum: geprüft und ausgeschlossen",
     "Search space: tested and excluded"),
    ("p",
     "Alle Werte bei 5 GHz gegen die 5-mm-Referenz (0,0222 / 1,0004). Die "
     "Baseline ist ein lokales Optimum; kein Freiheitsgrad hilft.",
     "All values at 5 GHz against the 5 mm reference (0.0222 / 1.0004). The "
     "baseline is a local optimum; no degree of freedom helps."),
    ("tbl", "Varianten bei 5 GHz", "Variants at 5 GHz",
     ["Variante", "|S11|", "|S21|", "Bewertung"],
     ["Variant", "|S11|", "|S21|", "Assessment"],
     excluded_rows,
     [5.2, 3.4, 3.4, 3.0], "validation/gate7/, validation/acceptance.md"),

    ("h1", "8", "Was nicht bewiesen ist", "What is not proven"),
    ("bul",
     ["**Das Pad ist ausgeschlossen, aber nicht entzerrt.** Auf einer geraden "
      "Stripline reflektiert es nur 0,0246, also höchstens ~7 % der Amplitude. "
      "Ein sauberes De-Embedding scheitert mit zwei Längen: ein Shunt-Pad macht "
      "`C_fix` klein, `sqrt(B_fix/C_fix)` liefert 63/82 Ω statt 52/56, Residuum "
      "0,84. Ein Thru/Reflect/Line-Satz fehlt noch.",
      "**Die Mittelmassen-Fläche ist eine Hypothese.** Dass das steigende "
      "`eps_eff` von der endlichen, gestitchten Fläche kommt, ist plausibel und "
      "durch Margin- und Stitch-Läufe gestützt, aber nicht durch ein "
      "unabhängiges Modell belegt.",
      "**Der 10-GHz-Punkt der CST-Referenz ist nicht konvergiert** (1 µm gegen "
      "10 µm Mittelmass: 0,1177 gegen 0,0990). Die Aussage „CST besteht 1-6 GHz“ "
      "ist belastbar, „CST besteht 1-10 GHz“ nicht.",
      "**50 Ω gegen 52,03 Ω.** Die Referenz ist linienbezogen; der Vergleich "
      "trägt einen systematischen Offset von ~0,02 in S11, der innerhalb der "
      "Toleranz liegt, aber in jeder Tabelle mitgelesen werden muss.",
      "**Das 1e-5-Gate für den Via durch eine innere Ebene ist kein "
      "Operatorvergleich.** `test_single_layer_copper_z_inner_via` vergleicht "
      "ein Einschicht- gegen ein Zweischicht-Modell; 1e-5 ist die Toleranz "
      "dieses Diskretisierungsvergleichs — nicht ein gemessener "
      "FFT-gegen-dicht-Unterschied, der bei 1e-15 liegt.",
      "**Der Rückweg ist nicht bewiesen.** Dass ein echtes Wandmodell den "
      "Restfehler von -0,68 nH liefert, ist die Arbeitshypothese des nächsten "
      "Schritts, nicht ein Ergebnis."],
     ["**The pad is excluded but not de-embedded.** On a straight stripline it "
      "reflects only 0.0246, i.e. at most ~7 % of the amplitude. Clean "
      "de-embedding fails with two lengths: a shunt pad makes `C_fix` small, "
      "`sqrt(B_fix/C_fix)` returns 63/82 Ω against 52/56, residual 0.84. A "
      "Thru/Reflect/Line set is still missing.",
      "**The middle-ground patch is a hypothesis.** That the rising `eps_eff` "
      "comes from the finite, stitched patch is plausible and supported by the "
      "margin and stitch runs, but not proven by an independent model.",
      "**The 10 GHz CST point is not converged** (1 µm against 10 µm middle "
      "ground: 0.1177 against 0.0990). \"CST passes 1-6 GHz\" is solid; \"CST "
      "passes 1-10 GHz\" is not.",
      "**50 Ω against 52.03 Ω.** The reference is line-referenced; the "
      "comparison carries a systematic ~0.02 S11 offset. It is inside the "
      "tolerance but must be read alongside every table.",
      "**The return path is not proven.** That a real wall model delivers the "
      "-0.68 nH remainder is the working hypothesis of the next step, not a "
      "result.",
      "**The 1e-5 gate for the inner-plane via is not an operator "
      "comparison.** `test_single_layer_copper_z_inner_via` compares a "
      "one-layer model against a two-layer one; 1e-5 is the tolerance of that "
      "discretisation check, not a measured FFT-versus-dense difference (which "
      "is 1e-15)."]),

    ("h1", "9", "Externe Beurteilung", "External review"),
    ("lead",
     "Eine unabhängige Durchsicht vom 14.12.2026 (`docs/Gate7_Grundlegende_"
     "Ursachen.odt`) nennt sechs grundlegende Punkte und eine sechsstufige "
     "Prüfkette. Sie ist in der Sache überwiegend richtig und ändert die "
     "Reihenfolge der Arbeit.",
     "An independent review of 2026-12-14 (`docs/Gate7_Grundlegende_"
     "Ursachen.odt`) lists six fundamental points and a six-step check "
     "chain. It is largely right on substance and it changes the order of "
     "work."),
    ("p",
     "Die sechs Punkte: das Kriterium ist bis 10 GHz nicht erreichbar, auch "
     "nicht für CST; MoM und openEMS rechnen nicht dasselbe physikalische "
     "Problem; die Leitungen sind im Gate-7-Aufbau nicht validiert und ihr "
     "Fehler wird dem Übergang zugeschrieben; das Modell konvergiert bei "
     "Verfeinerung nicht; FFT und dichte Matrix unterscheiden sich um ~20 %; "
     "das Dünndrahtmodell ist bei Via-Radius = Zelle außerhalb seines "
     "Gültigkeitsbereichs.",
     "The six points: the criterion is unreachable up to 10 GHz, even for "
     "CST; the MoM and openEMS do not solve the same physical problem; the "
     "lines are not validated in the Gate 7 setup and their error is "
     "attributed to the transition; the model does not converge under "
     "refinement; the FFT and the dense matrix differ by ~20 %; the thin-wire "
     "model is outside its validity range at via radius = one cell."),
    ("tbl", "Befunde und Prüfung", "Findings and verification",
     ["Befund", "Urteil", "Beleg"],
     ["Finding", "Verdict", "Evidence"],
     (lambda de: [["Kriterium bis 10 GHz unerreichbar" if de
                   else "Criterion unreachable up to 10 GHz",
                   "bestätigt" if de else "confirmed",
                   "CST gegen openEMS 0,0055 / 0,0254 / 0,0368 / 0,0324 / "
                   "0,1024 bei 1/2/3/5/10 GHz" if de
                   else "CST vs openEMS 0.0055 / 0.0254 / 0.0368 / 0.0324 / "
                   "0.1024 at 1/2/3/5/10 GHz"],
                  ["Box gegen unendliche Schichtung" if de
                   else "Box vs infinite layering",
                   "bestätigt" if de else "confirmed",
                   "Green seitlich unendlich, Metall endlich; Referenz "
                   "geschlossen" if de
                   else "Green laterally infinite, metal finite; reference "
                   "closed"],
                  ["Energiebilanz" if de else "Energy balance",
                   "bestätigt" if de else "confirmed",
                   "0,9999 / 0,9986 / 0,986 / 0,977 / 0,995 / 0,930 bei "
                   "1/3/5/6/8/10 GHz" if de
                   else "0.9999 / 0.9986 / 0.986 / 0.977 / 0.995 / 0.930 at "
                   "1/3/5/6/8/10 GHz"],
                  ["Leitungen im Gate-7-Aufbau ungeprüft" if de
                   else "Lines unverified in the Gate 7 setup",
                   "bestätigt" if de else "confirmed",
                   "Zwei-Längen-Test 4,01 → 4,33 (sl) und 3,83 → 4,33 (msl)"
                   if de else
                   "two-length test 4.01 → 4.33 (sl), 3.83 → 4.33 (msl)"],
                  ["Keine Konvergenz" if de else "No convergence",
                   "bestätigt" if de else "confirmed",
                   "3 GHz 0,141 → 0,205; nseg 2 → 6: 0,341 → 0,450" if de
                   else "3 GHz 0.141 → 0.205; nseg 2 → 6: 0.341 → 0.450"],
                  ["FFT gegen dicht ~20 %" if de else "FFT vs dense ~20 %",
                   "bestätigt" if de else "confirmed",
                   "ADR 0015, Zeile 292: „~20 % … the FFT number is the "
                   "production one“" if de else
                   "ADR 0015, line 292: \"~20 % ... the FFT number is the "
                   "production one\""]]),
     [5.2, 2.4, 9.0], "docs/Gate7_Grundlegende_Ursachen.odt"),
    ("p",
     "**Drei Korrekturen am eigenen Protokoll.**  Erstens war der "
     "Leitungsanteil an der Phasenlücke mit 5-8° zu klein angegeben; richtig "
     "sind ~16° (Abschnitt 6.2). Zweitens sind die 52,95 Ω / 3,66 aus dem "
     "Fixture über dem analytischen PEC, nicht aus dem Gate-7-Aufbau. "
     "Drittens ist die Variantentabelle (Abschnitt 7) ein Messprotokoll, keine "
     "Bewertung: solange das Ergebnis bei Verfeinerung wegläuft, kann eine "
     "Variante bei 5 GHz „besser“ aussehen, weil sie einen "
     "Diskretisierungsfehler zufällig ausgleicht.",
     "**Three corrections to our own record.**  First, the line share of the "
     "phase gap was understated at 5-8°; it is ~16° (section 6.2).  Second, "
     "the 52.95 Ω / 3.66 come from the fixture over the analytic PEC, not from "
     "the Gate 7 stack.  Third, the variant table (section 7) is a measurement "
     "log, not an assessment: while the result runs away under refinement, a "
     "variant can look \"better\" at 5 GHz because it cancels a discretisation "
     "error by accident."),
    ("p",
     "**Wo die Beurteilung zu weit greift.**  „Ein fehlerfreies Modell würde "
     "Gate 7 nicht schließen“ gilt für 8 und 10 GHz; bei 1-6 GHz besteht CST "
     "die Toleranz (5 GHz 0,0324 gegen 0,05).  Und bei 8 GHz ist die Leistung "
     "mit 0,995 praktisch verlustfrei, während |S11| = 0,747 ist — dort "
     "dominiert Reflexion, nicht Abstrahlung in Plattenmoden.  Die "
     "Parallelplatten-Hypothese erklärt 10 GHz (0,930) und teilweise 5 GHz "
     "(0,986), aber nicht 8 GHz.",
     "**Where the review overreaches.**  \"A perfect model would not close "
     "Gate 7\" holds for 8 and 10 GHz; at 1-6 GHz CST passes the tolerance "
     "(5 GHz 0.0324 against 0.05).  And at 8 GHz the power is 0.995, i.e. "
     "essentially lossless, while |S11| = 0.747 — reflection dominates there, "
     "not radiation into plate modes.  The parallel-plate hypothesis explains "
     "10 GHz (0.930) and partly 5 GHz (0.986), but not 8 GHz."),

    ("p",
     "**Schritt 1 ist gemessen — und die 20 % sind widerlegt.**  FFT und dicht "
     "stimmen auf dem Pad-Fixture auf 1,4e-12 (262 Unbekannte) und 8,3e-13 "
     "(1070) überein.  Am **echten Übergang** (Antipad, Signal-Via, Randvias, "
     "4/6/8 Zellen je Seite) sind es **1,5e-15 / 3,1e-15 / 9,9e-15** mit "
     "Vollbreiten-Ports und **1,7e-13 / 4,3e-15 / 1,2e-14** mit den lokalen "
     "Pads.  Die in ADR 0015 notierten ~20 % reproduzieren nicht und sind als "
     "Aussage über die Operatoren **zurückgenommen** (das Paar war nicht "
     "like-for-like: Vollbreiten-Ports mit nicht-passivem sigma 1,018 gegen "
     "lokale Pads).",
     "**Step 1 is measured — and the 20 % is refuted.**  FFT and dense agree to "
     "1.4e-12 on the pad fixture (262 unknowns) and 8.3e-13 at 1070.  On the "
     "**actual transition** (antipad, signal via, stitching vias, 4/6/8 cells "
     "per side) they agree to **1.5e-15 / 3.1e-15 / 9.9e-15** with full-width "
     "ports and **1.7e-13 / 4.3e-15 / 1.2e-14** with the local pads.  The ~20 % "
     "recorded in ADR 0015 does not reproduce and is **withdrawn** as a "
     "statement about the operators (the pair was not like-for-like: "
     "full-width ports with a non-passive sigma 1.018 against local pads)."),
    ("p",
     "**Schritt 2 ist gemessen — und die Leitung konvergiert nicht.**  Die "
     "Referenzleitung selbst (`ems_msl.csv`, Phasensteigung über 20 mm) ergibt "
     "`eps_eff = 2,896`.  Das Modell (Zwei-Längen-Methode) bei 1 GHz: "
     "Massefläche ±3 mm **3,834** (+32 %), ±5 mm 3,584 (+24 %), ±7 mm "
     "**3,530** (+22 %), ±9 mm 3,535, ±10 mm 3,545.  Die Fläche erklärt ein "
     "Drittel des Fehlers und sättigt dann.  Verfeinerung hilft nicht: bei "
     "gleicher 5-mm-Fläche hebt eine 0,125-mm-Zelle mit 4 Reihen den Wert von "
     "3,584 auf **3,835**.  Dichtere Anbindung ebenfalls nicht (stitch 4 → 2: "
     "3,584 → 3,619).  Der Rest von +22 % ist damit ein **Modellfehler der "
     "vernetzten Masse**, kein Gitterartefakt: ein Rooftop-Stromblatt mit "
     "Randvias schirmt die 1,024 mm Dielektrikum darunter nicht ab wie eine "
     "PEC-Ebene.  Folge: das Gate-7-Modell (margin 12) rechnet auf einer "
     "Leitung mit **+32 %** in `eps_eff`; ein Teil der „-0,68 nH Junction“ ist "
     "ein Leckfehler der Leitung.  **Vorläufig:** der Zwei-Längen-Test variierte Leitungslänge *und* Flächenlänge, und die Verfeinerung verglich verschiedene Flächen; `total_cells` fixiert die Fläche jetzt, **Korrigiert:** mit fixierter 9-mm-Fläche (`total_cells=36`) ergibt sich **3,714 (+28 %)** — höher als der konfundierte Wert, die Vermischung hatte nach unten gezogen.  Die Quadratur ist es nicht: order 2/3/4/5 → 1,42/3,15/3,44/rund 3,55, gesättigt.  Verbleibende Einschränkung: der Pad-Abstand zum Flächenrand variiert; eine endgültige Messung braucht Flächen von 13 und 17 mm.",
     "**Step 2 is measured — and the line does not converge.**  The reference "
     "line itself (`ems_msl.csv`, phase slope over 20 mm) gives "
     "`eps_eff = 2.896`.  The model (two-length method) at 1 GHz: ground patch "
     "±3 mm **3.834** (+32 %), ±5 mm 3.584 (+24 %), ±7 mm **3.530** (+22 %), "
     "±9 mm 3.535, ±10 mm 3.545.  The patch explains a third of the error and "
     "then saturates.  Refinement does not help: at the same 5 mm patch a "
     "0.125 mm cell with 4 rows raises the value from 3.584 to **3.835**.  "
     "Tighter stitching does not either (stitch 4 → 2: 3.584 → 3.619).  The "
     "remaining +22 % is therefore a **modelling error of the meshed ground**, "
     "not a mesh artefact: a rooftop current sheet with edge vias does not "
     "screen the 1.024 mm of dielectric below it the way a PEC plane does.  "
     "Consequence: the Gate 7 model (margin 12) runs on a line that is **+32 %** "
     "in `eps_eff`; part of the \"-0.68 nH junction\" is line leakage.  **Provisional:** the two-length test varied line length *and* patch length, and the refinement compared different patch sizes; `total_cells` now fixes the patch and the **Corrected:** with the patch fixed at 9 mm (`total_cells=36`) the value is **3.714 (+28 %)** — higher than the confounded one, which was biased downwards.  The quadrature is not the cause: order 2/3/4/5 -> 1.42/3.15/3.44/~3.55, saturated.  Remaining caveat: the pad-to-edge distance varies; a definitive measurement needs patches of 13 and 17 mm."),

    ("p",
     "**Schritt 4 ist gemessen — und die Junction ist noch nicht "
     "identifizierbar.**  Dieselben S-Matrizen mit drei Leitungsannahmen "
     "entzerrt (5 GHz): nominal 3,66/2,94 → CST 0,319 nH, MoM 1,000 nH, Lücke "
     "0,68 nH; konvergiert 3,93/3,55 → 0,114 / 0,812, Lücke 0,70 nH; "
     "„gemessen“ 4,00/4,29 → −0,061 / 0,616, Lücke 0,68 nH.  Auf **beide** "
     "Solver angewandt kürzt sich die Annahme heraus — die Lücke ist kein "
     "Entzerrungsartefakt.  Auf **jedes Modell** angewandt (CST nominal, MoM "
     "gemessen) fällt die MoM-Junction von 1,00 auf 0,81 nH und die Lücke auf "
     "**~0,49 nH**; über alle vertretbaren Annahmen streut sie **0,3-0,7 nH**.  "
     "Folge: die absolute Junction-Reaktanz ist nicht bestimmbar, solange die "
     "Leitung 22 % falsch ist.  Zuerst die Leitung, dann die Junction.",
     "**Step 4 is measured — and the junction is not yet identifiable.**  The "
     "same S-matrices de-embedded with three line assumptions (5 GHz): nominal "
     "3.66/2.94 → CST 0.319 nH, MoM 1.000 nH, gap 0.68 nH; converged 3.93/3.55 "
     "→ 0.114 / 0.812, gap 0.70 nH; \"measured\" 4.00/4.29 → −0.061 / 0.616, "
     "gap 0.68 nH.  Applied to **both** solvers the assumption cancels — the "
     "gap is not a de-embedding artefact.  Applied **per model** (CST nominal, "
     "MoM measured) the MoM junction falls from 1.00 to 0.81 nH and the gap to "
     "**~0.49 nH**; across defensible assumptions it spreads **0.3-0.7 nH**.  "
     "Consequence: the absolute junction reactance is not identifiable while "
     "the line is 22 % wrong.  Line first, junction second."),

    ("p",
     "**Der Querschnitt ist entschieden.**  CST 2021.5 Portmode auf demselben "
     "Querschnitt (20 mm Leitung, 0,5 mm Streifen, 0,254 mm Substrat, PEC "
     "unten und Seitenwände bei ±3 mm) ergibt **`eps_eff = 2,8498`** und "
     "**`Z0 = 52,90 Ω`**.  Die openEMS-Referenzleitung impliziert 2,896; das "
     "MoM gibt **3,545** (+24 %) und 56,44 Ω (+6,8 %).  Zwei unabhängige "
     "3D-Löser und ein 2D-Portmode stimmen überein — der Leitungsfehler ist "
     "ein **MoM-Fehler, keine Geometriefrage**, denn ein Querschnitt hat keine "
     "Boxlänge.  HFSS ist dafür nicht nötig; seine verbleibende Rolle ist die "
     "**offene-Rand-Variante** (radiation boundary statt PEC-Wände), also "
     "Befund 2 der Beurteilung.",
     "**The cross-section is settled.**  CST 2021.5 port mode on the same "
     "cross-section (20 mm line, 0.5 mm strip, 0.254 mm substrate, PEC bottom "
     "and side walls at ±3 mm) gives **`eps_eff = 2.8498`** and "
     "**`Z0 = 52.90 Ω`**.  The openEMS reference line implies 2.896; the MoM "
     "gives **3.545** (+24 %) and 56.44 Ω (+6.8 %).  Two independent 3D "
     "solvers and a 2D port mode agree — the line error is a **MoM error, not "
     "a geometry question**, because a cross-section has no box length to argue "
     "about.  HFSS is not needed for this; its remaining role is the "
     "**open-boundary variant** (radiation boundary instead of PEC walls), "
     "i.e. finding 2 of the review."),

    ("p",
     "**Zurückgezogen (14.12.2026): die Leitungszahlen verletzen "
     "`eps_eff <= eps_r`.**  Alle Dielektrika haben 3,66, darüber ist Luft; "
     "ein quasi-TEM-Modus kann 3,66 nie überschreiten.  Gemessen wurden "
     "3,93-4,33 (Stripline) und 3,55-3,83 (Microstrip).  Die Stripline liegt "
     "vollständig im Dielektrikum und muss **exakt 3,66** liefern - die "
     "Methode ist um etwa 3,6 % in der Phase falsch kalibriert (ein Drittel "
     "Grad über 4 mm bei 1 GHz), was `eps ~ beta^2` zu +7,4 % macht.  Damit "
     "sind **alle** `eps_eff` aus diesem Fixture ungültig, ebenso die "
     "Aussage 22-28 % zu dicht und die Erklärung ueber die abschirmende "
     "Masse (die würde `eps_eff` senken, nicht heben).  Die Physik sagt: "
     "**L pro Länge +18,9 %, C pro Länge +4,3 %** - zu viel "
     "Serieninduktivität, also die magnetische Kopplung zwischen Leiterbahn "
     "und vernetzter Masse.  Nächster Schritt ist **Test 1** aus "
     "`docs/Gate7_Befundpruefung_2026-12-14.odt`: eine lange Stripline, "
     "unterer Rand analytisch PEC, oben vernetzte Masse, Ausbreitungskonstante "
     "direkt aus der Stromverteilung, ohne Pads und ohne Zwei-Längen-Methode "
     "- sie muss exakt 3,66 ergeben.",
     "**Withdrawn (2026-12-14): the line numbers violate `eps_eff <= eps_r`.**  "
     "Every dielectric is 3.66 with air above; a quasi-TEM mode cannot exceed "
     "3.66.  Measured were 3.93-4.33 (stripline) and 3.55-3.83 (microstrip).  "
     "The stripline is fully embedded and must return **exactly 3.66** - the "
     "method is miscalibrated by about 3.6 % in phase (a third of a degree "
     "over 4 mm at 1 GHz), which `eps ~ beta^2` turns into +7.4 %.  So "
     "**every** `eps_eff` from this fixture is void, together with the "
     "22-28 % statement and the screening explanation (that mechanism would "
     "*lower* `eps_eff`, not raise it).  The physics says: **L per length "
     "+18.9 %, C per length +4.3 %** - too much series inductance, i.e. the "
     "magnetic coupling between trace and meshed ground.  Next is **Test 1** "
     "from `docs/Gate7_Befundpruefung_2026-12-14.odt`: a long stripline, bottom "
     "analytic PEC, top meshed ground, propagation constant directly from the "
     "current distribution, without pads and without the two-length method - "
     "it must return exactly 3.66."),

    ("p",
     "**Test 1 und Test 2 (14.12.2026): der Kern ist gesund, die vernetzte "
     "Masse ist schuld.**  Beide lesen die Ausbreitungskonstante direkt aus "
     "der Stromverteilung einer langen Leitung, ohne Pads in der Extraktion "
     "und ohne Zwei-Längen-Differenz; der Schätzer ist an einem "
     "synthetischen Profil auf 1e-13 geprüft.  Test 2 (zwei analytische "
     "PEC-Flächen, `top=\"pec\"`) ergibt **3,6687 / 3,6686 / 3,6685** bei "
     "1/2/3 GHz, also +0,24 % gegen 3,66 und frequenzunabhängig.  Test 1 "
     "(vernetzte Masse plus Randvias) ergibt **4,613 / 4,831 / 6,634**, also "
     "+26 / +32 / +81 % und mit der Frequenz steigend.  Damit ist der Kern - "
     "geschichtete Green-Funktion, Rooftop-Basis, Quadratur, FFT-Operator - "
     "bestanden, und der Fehler sitzt in der vernetzten Masse.  Alle "
     "früheren Leitungszahlen waren Messungen an der vernetzten Masse, nicht "
     "an der Leitung.",
     "**Test 1 and Test 2 (2026-12-14): the core is sound, the meshed ground "
     "is guilty.**  Both read the propagation constant directly from the "
     "current distribution of a long line, without pads in the extraction and "
     "without a two-length difference; the estimator is self-tested against a "
     "synthetic profile to 1e-13.  Test 2 (two analytic PEC planes, "
     "`top=\"pec\"`) gives **3.6687 / 3.6686 / 3.6685** at 1/2/3 GHz, i.e. "
     "+0.24 % against 3.66 and independent of frequency.  Test 1 (meshed "
     "ground plus edge vias) gives **4.613 / 4.831 / 6.634**, i.e. +26 / +32 "
     "/ +81 % and rising with frequency.  The core - layered Green, rooftop "
     "basis, quadrature, FFT operator - therefore passes, and the error sits "
     "in the meshed ground.  Every earlier line number was a measurement of "
     "the meshed ground, not of the line."),

    ("h1", "10", "Weiteres Vorgehen", "Next steps"),
    ("h2", "10.1", "Zwei Bauformen", "Two implementations"),
    ("p",
     "**Option A — Cavity-/Bild-Kernel.** Der `LayeredGreen` bekommt PEC-Wände "
     "bei y = 0 und y = W, technisch als Bildsumme über `2nW ± y'`. Kritisch: "
     "die Green-Schnittstelle nimmt heute nur `rho = hypot(dx, dy)`, nicht "
     "`(dx, dy)` getrennt. Eine Bildsumme in y braucht `dy`, die Schnittstelle "
     "muss also aufgebrochen werden.  Beide Optionen kommen **erst nach "
     "Schritt 4** der Reihenfolge (10.4); vorher ist jede Variantenbewertung "
     "bei 5 GHz nicht belastbar.",
     "**Option A — cavity/image kernel.** `LayeredGreen` gains PEC walls at "
     "y = 0 and y = W, implemented as an image sum over `2nW ± y'`. Critical: "
     "the Green interface today takes only `rho = hypot(dx, dy)`, not "
     "`(dx, dy)` separately. An image sum in y needs `dy`, so the interface has "
     "to be opened up.  Both options come **only after step 4** of the order "
     "(10.4); before that, no variant assessment at 5 GHz is reliable."),
    ("p",
     "**Option B — explizite Wandbasis.** Statt diskreter Stitch-Vias eine "
     "geschlossene vertikale Blech-Reihe mit gemeinsamem horizontalen Knoten "
     "(`allow_shared_h=True`). Zwei Zeilen Code, aber die Messung predigt das "
     "Gegenteil: Stitch 4 → 2 verschlechtert (0,3414 → 0,3819). Option B ist "
     "billig, die Trendlinie sagt aber „wird schlechter“.",
     "**Option B — explicit wall basis.** Instead of discrete stitch vias, a "
     "closed vertical sheet with a shared horizontal node "
     "(`allow_shared_h=True`). Two lines of code, but the measurement says the "
     "opposite: stitch 4 → 2 degrades (0.3414 → 0.3819). Option B is cheap, but "
     "the trend line says \"will get worse\"."),
    ("h2", "10.2", "Wirkung auf die Laufzeit", "Effect on runtime"),
    ("p",
     "Wichtig: **der Gate-7-Pfad selbst wird kaum langsamer.** "
     "`fft_direct=True` setzt `solver.direct_max = block.size`, es läuft ein "
     "dichtes LU mit N = 2133. Die Kernel-Reichweite ändert die Zahl der "
     "Unbekannten nicht. Der FFT-/GUI-Pfad ist der Leidtragende.",
     "Important: **the Gate 7 path itself barely slows down.** "
     "`fft_direct=True` sets `solver.direct_max = block.size`, so a dense LU "
     "runs with N = 2133. Kernel reach does not change the unknown count. The "
     "FFT/GUI path is what suffers."),
    ("tbl", "Laufzeitwirkung eines Bild-Kernels", "Runtime effect of an image kernel",
     ["Größe", "heute", "mit Bildern"],
     ["Quantity", "today", "with images"],
     perf_rows,
     [6.0, 4.0, 4.6], "Gate 4 / Gate 7, measured"),
    ("h2", "10.3", "Risiken", "Risks"),
    ("bul",
     ["**Interface-Regression.** `rho` → `(dx, dy)` berührt "
      "`assembly.pair_bases`, `fft._fast_single_plane_tables`, "
      "`fft.build_tables`, `bttb`, `subgrid`, `toeplitz_matrix` und alle fünf "
      "Green-Implementierungen. Das ist die Stelle, an der die Gates 2/3 "
      "reißen können.",
      "**Kalibrierung wird ungültig.** `surface_via`, `surface_hybrid`, "
      "`rho_cut`, `junction_c_pf`, `via_link` sind gegen den heutigen Kernel "
      "gefittet.",
      "**Kein Erfolg garantiert.** Der Bedarf ist -0,68 nH; die Wand liegt "
      "3 mm entfernt, ihr Beitrag ist plausibel, aber nicht in dieser Größe "
      "bewiesen. Realistisch eher 0,1-0,2 nH.",
      "**Testlast.** 693 Tests, 25:40 Laufzeit; jede Green-Änderung muss den "
      "vollen Satz plus Gates 2/3/5/6 bestehen."],
     ["**Interface regression.** `rho` → `(dx, dy)` touches "
      "`assembly.pair_bases`, `fft._fast_single_plane_tables`, "
      "`fft.build_tables`, `bttb`, `subgrid`, `toeplitz_matrix` and all five "
      "Green implementations. This is where gates 2/3 can break.",
      "**Calibration becomes invalid.** `surface_via`, `surface_hybrid`, "
      "`rho_cut`, `junction_c_pf`, `via_link` are fitted against the current "
      "kernel.",
      "**No guaranteed success.** The need is -0.68 nH; the wall is 3 mm away, "
      "its contribution is plausible but not proven at that size. Realistically "
      "more like 0.1-0.2 nH.",
      "**Test load.** 693 tests, 25:40 runtime; every Green change must pass "
      "the full set plus gates 2/3/5/6."]),
    ("h2", "10.4", "Reihenfolge mit Abbruchkriterien",
     "Order of work with abort criteria"),
    ("num",
     ["**Test 3: Verhältnis Ebenenabstand/Zelle und Quadratur.**  "
      "0,5 / 1 / 2 / 4 bei Ordnung 6-8.  Bleibt `eps_eff` vom "
      "Verhältnis abhängig, sitzt der Fehler in der "
      "Nahfeld-Integration zwischen den Ebenen; dann Test 4 (C "
      "statisch gegen den 2D-Querschnitt) für den "
      "Vektorpotential-Term.",
      "**Schritt 3 der Beurteilung: CST mit MoM-Rändern** (offene Seiten, "
      "endliche Masse, Randvias, gleiche Ports).  Zeigt CST denselben "
      "Leitungseffekt, ist er geometrisch und die Box-Anpassung ist der Weg.",
      "**Schritt 4 wiederholen**, sobald die Leitung stimmt: dann ist die "
      "Junction-Lücke zum ersten Mal mit einer belastbaren Zahl versehen.",
      "**Konvergenzstudie** (Gitter, `nseg`) gegen den korrigierten Aufbau.",
      "**Kriterium neu festlegen**: Toleranz aus openEMS gegen CST, gleiche "
      "Bezugsimpedanz (52,03 Ω), Frequenzbereich begründen.",
      "**Erledigt:** Schritt 1 (FFT gegen dicht, 1e-15) und die "
      "Leitungsdiagnose aus Schritt 2."],
     ["**Test 3: plane-spacing/cell ratio and quadrature.**  0.5 / 1 / 2 / 4 "
      "at order 6-8.  If `eps_eff` depends on the ratio, the error sits in the "
      "near-field integration between the planes; then Test 4 (static C "
      "against the 2D cross-section) for the vector-potential term.",
      "**Step 3 of the review: CST with the MoM boundary conditions** (open "
      "sides, finite ground, edge vias, same ports).  If CST shows the same "
      "line effect it is geometric and matching the box is the route.",
      "**Repeat step 4** once the line is right: the junction gap then gets a "
      "defensible number for the first time.",
      "**Convergence study** (grid, `nseg`) against the corrected setup.",
      "**Redefine the criterion**: tolerance from openEMS against CST, same "
      "reference impedance (52.03 Ω), justify the frequency range.",
      "**Done:** step 1 (FFT against dense, 1e-15) and the line diagnosis from "
      "step 2."]),
    ("h2", "10.5", "Aufwand", "Effort"),
    ("p",
     "Schritte 1 und 2: je ein halber bis ein Tag — beide sind billig und "
     "trennscharf. Schritt 3 (CST mit MoM-Rändern): zwei bis drei Tage. "
     "Schritt 4: ein Tag, die Zwei-Längen-Daten liegen vor. Schritte 5 und 6: "
     "ein bis zwei Tage. Die Kernel-Arbeit aus 10.1 (zwei bis vier Wochen, "
     "überwiegend Regression und Neubewertung der Kalibrierungen) wird **nur** "
     "begonnen, wenn nach Schritt 4 ein Rest bleibt.",
     "Steps 1 and 2: half a day to a day each — both are cheap and sharp. "
     "Step 3 (CST with MoM boundaries): two to three days. Step 4: one day, "
     "the two-length data already exists. Steps 5 and 6: one to two days. The "
     "kernel work from 10.1 (two to four weeks, mostly regression and "
     "re-assessing the calibrations) starts **only** if a rest remains after "
     "step 4."),

    ("h1", "11", "Vorteile eines geschlossenen Gate 7",
     "Benefits of a closed Gate 7"),
    ("num",
     ["**Der einzige Gate, der einen gemeinsamen systematischen Fehler fangen "
      "kann.** Gerade Linien bestehen auch dann, wenn Solver und Referenz "
      "dieselbe falsche Näherung teilen. Genau das findet kein Unit-Test.",
      "**Der Via/Antipad/Rückweg ist der häufigste echte PCB-Fall.** "
      "Geschlossen heißt: das Werkzeug ist für mehrlagige Boards mit "
      "Durchkontaktierung belegt, nicht nur für Leitungen.",
      "**Die Negativ-Prototypen fallen weg.** `via_link`, `junction_c_pf`, "
      "`surface_hybrid` und der Vermerk „vereinfachtes Via-Modell“ verschwinden "
      "aus ADR 0015. Weniger Sonderwege, weniger Fußnoten.",
      "**Gate 4 wird sinnvoll angreifbar.** Der GMRES-Stillstand bei 1e-4 auf "
      "dem 30-mm-Modell lässt sich nur gegen eine validierte Antwort beurteilen.",
      "**Belastbare Fehlergrenze nach außen:** 0,05 in S11 und 0,5 dB in S21 "
      "auf Stripline→Via→Microstrip bis 10 GHz — zitierbar im Artikel, im ODT, "
      "gegenüber Nutzern.",
      "**Glaubwürdigkeit der 2,5D-Position.** Ein planarer MoM, der eine "
      "3D-FDTD-Referenz durch einen Via-Übergang trifft, ist ein starkes "
      "Argument gegen „nimm gleich 3D“."],
     ["**The only gate that can catch a shared systematic error.** Straight "
      "lines pass even when solver and reference share the same wrong "
      "approximation. No unit test finds that.",
      "**The via/antipad/return path is the most common real PCB case.** Closed "
      "means the tool is evidenced for multilayer boards with through-vias, not "
      "just for lines.",
      "**The negative prototypes disappear.** `via_link`, `junction_c_pf`, "
      "`surface_hybrid` and the \"simplified via model\" caveat leave ADR 0015. "
      "Fewer special paths, fewer footnotes.",
      "**Gate 4 becomes meaningfully attackable.** The GMRES stall at 1e-4 on "
      "the 30 mm model can only be judged against a validated answer.",
      "**A defensible error bound:** 0.05 in S11 and 0.5 dB in S21 on "
      "stripline→via→microstrip up to 10 GHz — quotable in the article, in the "
      "ODT, and to users.",
      "**Credibility of the 2.5D position.** A planar MoM that matches a 3D "
      "FDTD reference through a via transition is a strong argument against "
      "\"just use 3D\"."]),

    ("h1", "12", "Dateien und Werkzeuge", "Files and tools"),
    ("tbl", "Artefakte", "Artefacts",
     ["Pfad", "Inhalt"], ["Path", "Content"],
     file_rows,
     [6.4, 8.2], "repository state 2026-12-14"),

    ("h1", "13", "Reproduktion", "Reproduction"),
    ("p",
     "Alle Zahlen sind aus dem Repository reproduzierbar; es braucht nur "
     "`PYTHONPATH=src` und den Projekt-Python.",
     "Every number is reproducible from the repository; it needs only "
     "`PYTHONPATH=src` and the project Python."),
    ("code",
     "$env:PYTHONPATH='src'\n"
     "python tools/check_gate7_5mm.py --freqs 5e9\n"
     "python tools/check_gate7_5mm.py --freqs 5e9 --nseg 6\n"
     "python tools/check_gate7_5mm.py --freqs 5e9 --area-contact\n"
     "python tools/check_corner_charge.py\n"
     "python tools/compare_gate7_deembed.py\n"
     "python tools/deembed_gate7_port.py --freqs 5e9\n"
     "python tools/check_pad_fixture.py --freqs 1e9 5e9\n"
     "python tools/build_gate7_findings.py"),
    ("p",
     "Die CST-Läufe und -Dateien sind seit 14.12.2026 nur lokal vorhanden "
     "(Lizenzklärung ausstehend); die Build-Skripte brauchen den CST-eigenen "
     "Python.  Im Repository stehen nur die openEMS-Dateien und die README.",
     "The CST runs and files have been local only since 2026-12-14 (license "
     "clarification pending); the build scripts need CST's own Python.  The "
     "repository keeps only the openEMS files and the README."),
]

# ---------------------------------------------------------------------------
# 2026-12-14 evening: the solution (ADR 0016).  The chapters after it are the
# investigation as it was recorded before the cause was found; they are kept,
# renumbered by one, and the retraction table says which conclusions fell.
# ---------------------------------------------------------------------------
SOLVED = [
    ("1", "0,0072", "0,0171", "+0,005", "-0,5", "PASS"),
    ("2", "0,0062", "0,0157", "+0,001", "-1,0", "PASS"),
    ("3", "0,0080", "0,0157", "-0,000", "-1,4", "PASS"),
    ("4", "0,0113", "0,0183", "-0,007", "-2,0", "PASS"),
    ("5", "0,0152", "0,0222", "-0,013", "-2,6", "PASS"),
    ("6", "0,0182", "0,0263", "-0,020", "-3,0", "PASS"),
    ("8", "0,0189", "0,0349", "-0,039", "-3,8", "PASS"),
    ("10", "0,0325", "0,0576", "-0,060", "-4,6", "PASS"),
]


def solved_rows(de: bool) -> list[list[str]]:
    return [list(r) if de else [c.replace(",", ".") for c in r]
            for r in SOLVED]


WELD_EVIDENCE = [
    ("Platte über PEC, ein Via unter der Mitte",
     "Plate over the PEC, one via under its centre",
     "0,37 nH „Kurzschluss“", "0.37 nH “short”", "—", "—",
     "offen, ≈ 0,3 pF", "open, ≈ 0.3 pF"),
    ("Platte an beiden Enden mit PEC kurzgeschlossen",
     "Plate shorted to the PEC at both ends",
     "1,18 pF (kapazitiv)", "1.18 pF (capacitive)", "1,40 nH", "1.40 nH",
     "induktiv, ≈ 1,6-2 nH", "inductive, ≈ 1.6-2 nH"),
    ("Massefläche, Nettostrom / Leiterbahn, Stripline",
     "Middle plane, net current / strip, stripline",
     "+0,03", "+0.03", "-0,49", "-0.49", "-0,5", "-0.5"),
    ("Massefläche, Nettostrom / Leiterbahn, Microstrip",
     "Middle plane, net current / strip, microstrip",
     "+0,05", "+0.05", "-0,81", "-0.81", "≈ -1", "≈ -1"),
    ("Gate 7, |S11| bei 1 / 5 GHz", "Gate 7, |S11| at 1 / 5 GHz",
     "0,105 / 0,58", "0.105 / 0.58", "0,0072 / 0,0152", "0.0072 / 0.0152",
     "openEMS 0,0171 / 0,0222", "openEMS 0.0171 / 0.0222"),
]


def weld_rows(de: bool) -> list[list[str]]:
    return [[r[0], r[2], r[4], r[6]] if de else [r[1], r[3], r[5], r[7]]
            for r in WELD_EVIDENCE]


RETRACTED = [
    ("Restfehler -0,68 nH / -0,81 pF sitzt im Junction-Modell (Kap. 7.1)",
     "Remainder -0.68 nH / -0.81 pF sits in the junction model (ch. 7.1)",
     "Ursache war der nicht neutrale Anschluss, nicht die Junction-Geometrie",
     "the cause was the non-neutral weld, not the junction geometry"),
    ("Leitung 7 % bzw. 22-32 % zu langsam (Kap. 7.2)",
     "Line 7 % or 22-32 % too slow (ch. 7.2)",
     "zurückgezogen: Messfehler (Summe über alle Lagen, Pad-Fixture)",
     "withdrawn: measurement error (sum over all layers, pad fixture)"),
    ("Modell über-induziert, Rückweg zu schwach (Kap. 7.3)",
     "Model over-inducts, return too weak (ch. 7.3)",
     "Beobachtung richtig; Ursache: Randvias ohne leitende Verbindung",
     "observation right; cause: stitching vias without a conductive joint"),
    ("Neutraler Corner verschlechtert, daher ausgeschlossen (Kap. 7.4)",
     "Neutral corner is worse, hence excluded (ch. 7.4)",
     "zurückgezogen: mit defekten Pad-Ports und nicht neutralen Randvias gemessen",
     "withdrawn: measured with broken pad ports and non-neutral stitching"),
    ("Pad ausgeschlossen, Shunt 0,11 pF (Kap. 8)",
     "Pad excluded, shunt 0.11 pF (ch. 8)",
     "Pad führte nur ~1 % des Portstroms; es war ein schwebender Kondensator",
     "the pad carried only ~1 % of the port current; it was a floating capacitor"),
    ("1-GHz-PASS des Pad-Modells (Kap. 3)", "1 GHz PASS of the pad model (ch. 3)",
     "Kompensation durch den Pad-Kondensator, kein Nachweis",
     "compensation by the pad capacitor, not evidence"),
    ("Weiteres Vorgehen, zwei Bauformen (Kap. 11)",
     "Next steps, two implementations (ch. 11)",
     "ersetzt durch Abschnitt 2.6", "replaced by Section 2.6"),
]


def retracted_rows(de: bool) -> list[list[str]]:
    return [[r[0], r[2]] if de else [r[1], r[3]] for r in RETRACTED]


NEW_HEAD: list[tuple] = [
    ("h1", "1", "Kurzfassung", "Executive summary"),
    ("lead",
     "Gate 7 ist geschlossen. Der Übergang Stripline → Via → Microstrip "
     "besteht gegen openEMS bei allen acht Prüffrequenzen von 1 bis 10 GHz. "
     "Ursache der Abweichung war die Art, wie Vias an Leiterbahnen und "
     "Flächen angeschlossen wurden; zwei Messfehler haben das verdeckt.",
     "Gate 7 is closed. The stripline → via → microstrip transition passes "
     "against openEMS at all eight test frequencies from 1 to 10 GHz. The "
     "cause of the gap was the way vias were joined to strips and planes; two "
     "measurement errors hid it."),
    ("bul",
     ["**Ergebnis.** Größte Abweichung 0,025 in |S11| und 0,06 dB in |S21| "
      "(beide bei 10 GHz); Phase 0,5° bis 4,6° neben openEMS.",
      "**Ursache.** Eine Anschluss-Spalte `h + w v` muss ladungsneutral sein. "
      "Am Signal-Via trug sie die doppelte Ladung (die „Eckladung ×2,73“), "
      "Randvias und Pad-Vias auf vollen Rooftops trugen eine Netto-Ladung und "
      "wirkten als Quellen und Senken gegen das Nullpotential.",
      "**Folge im alten Modell.** Die mittlere Massefläche trug keinen "
      "Netto-Rückstrom (+3 % statt -50 %); der Übergang sah ~1,8 nH statt "
      "0,32 nH (CST).",
      "**Verdeckt durch.** Pad-Ports, deren Pad nur ~1 % des Stroms führte, "
      "und eine Profilmessung, die alle Lagen summierte. Die Leitungen waren "
      "nie falsch.",
      "**Kapitel 3 bis 14** dokumentieren die Untersuchung vor dem Fund; "
      "welche Schlüsse gefallen sind, zeigt Tabelle 4."],
     ["**Result.** Largest deviation 0.025 in |S11| and 0.06 dB in |S21| "
      "(both at 10 GHz); phase 0.5° to 4.6° from openEMS.",
      "**Cause.** A weld column `h + w v` must be charge-neutral. At the "
      "signal via it carried twice the charge (the “corner charge ×2.73”); "
      "stitching and pad vias on full rooftops carried a net charge and acted "
      "as sources and sinks to the zero-potential reference.",
      "**Effect in the old model.** The middle plane carried no net return "
      "current (+3 % instead of -50 %); the transition saw ~1.8 nH instead of "
      "0.32 nH (CST).",
      "**Hidden by.** Pad ports whose pad carried only ~1 % of the current, "
      "and a profile measurement that summed all layers. The lines were never "
      "wrong.",
      "**Chapters 3 to 14** record the investigation before the finding; "
      "Table 4 lists which conclusions fell."]),

    ("h1", "2", "Lösung: ladungsneutrale Via-Anschlüsse",
     "Solution: charge-neutral via welds"),
    ("h2", "2.1", "Ergebnis", "Result"),
    ("tbl",
     "Gate 7 gegen `ems_strip2msl_5mm.csv` (openEMS, ±5 mm). Kriterium "
     "|ΔS11| < 0,05, |ΔS21| < 0,5 dB.",
     "Gate 7 against `ems_strip2msl_5mm.csv` (openEMS, ±5 mm). Gate "
     "|ΔS11| < 0.05, |ΔS21| < 0.5 dB.",
     ["f / GHz", "MoM |S11|", "openEMS |S11|", "ΔS21 / dB", "Δ arg S21 / °",
      "Gate 7"],
     ["f / GHz", "MoM |S11|", "openEMS |S11|", "ΔS21 / dB",
      "Δ arg S21 / deg", "Gate 7"],
     solved_rows, [2.0, 2.6, 2.9, 2.6, 3.2, 2.2],
     "`tools/check_gate7_waves.py`, `validation/gate7/waves/`"),
    ("p",
     "Modell: 0,25-mm-Zellen, mittlere Massefläche 6,5 mm (margin 12), "
     "nseg 2, Quadraturordnung 5, 40 Zellen je Leitung. Die Phasendifferenz "
     "liegt innerhalb der Eigenkonvergenz der Referenz (5,44° bei 10 GHz "
     "zwischen 250-µm- und 125-µm-Gitter).",
     "Model: 0.25 mm cells, middle plane 6.5 mm (margin 12), nseg 2, "
     "quadrature order 5, 40 cells per line. The phase difference is inside "
     "the reference's own convergence (5.44° at 10 GHz between the 250 µm and "
     "125 µm meshes)."),

    ("h2", "2.2", "Die Regel", "The rule"),
    ("p",
     "`_merge_transform` verbindet ein vertikales Element `v` mit einer "
     "horizontalen Unbekannten `h` zu einer Spalte `h + w v`. Sie ist nur "
     "dann ein gebogener Rooftop, wenn ihre Netto-Ladung verschwindet: "
     "`q(h) + w q(v) = 0`, mit q = 0 für einen vollen Rooftop, ±1 für eine "
     "Halbrampe am Rand und ±1 für die End-Rampe eines Vias. Eine Spalte mit "
     "q ≠ 0 ist ein Strom, der im Nichts beginnt oder endet.",
     "`_merge_transform` joins a vertical element `v` to a horizontal unknown "
     "`h` as one column `h + w v`. It is a bent rooftop only if its net charge "
     "vanishes: `q(h) + w q(v) = 0`, with q = 0 for a full rooftop, ±1 for a "
     "terminal ramp and ±1 for a via end ramp. A column with q ≠ 0 is a "
     "current that starts or ends in nothing."),
    ("bul",
     ["**Signal-Via, Gewicht +1:** Microstrip-Halbrampe (-1) plus oberste "
      "Via-Rampe (-1) ergibt q = -2.",
      "**Randvias und Pad-Vias:** auf einem vollen Rooftop (q = 0) ist jede "
      "Spalte q = ±1, unabhängig vom Gewicht. Ins Innere einer Fläche kann so "
      "kein Via korrekt angeschlossen werden."],
     ["**Signal via, weight +1:** microstrip terminal ramp (-1) plus the "
      "via's top ramp (-1) gives q = -2.",
      "**Stitching and pad vias:** on a full rooftop (q = 0) every column has "
      "q = ±1 whatever the weight. No via can be joined to the inside of a "
      "plane this way."]),
    ("tbl", "Gemessene Folgen.", "Measured consequences.",
     ["Struktur", "Alt", "Neutral", "Physik"],
     ["Structure", "Old", "Neutral", "Physics"],
     weld_rows, [6.4, 3.6, 3.2, 3.4],
     "`tests/test_neutral_weld.py`, ADR 0016"),
    ("p",
     "Umsetzung: `src/mom2d/weld.py` (`neutral_weight`, "
     "`weld_charge_error`), vorzeichenbehaftete Gewichte in "
     "`_merge_transform`, `transition_ground_plane(neutral_welds=True)`. "
     "Randvias sitzen dort auf einer Halbrampe am Rand der Massefläche. "
     "`Z_SEGMENT_SIGN` bleibt +1.",
     "Implementation: `src/mom2d/weld.py` (`neutral_weight`, "
     "`weld_charge_error`), signed weights in `_merge_transform`, "
     "`transition_ground_plane(neutral_welds=True)`. Stitching vias land on a "
     "terminal ramp at the plane's boundary edge. `Z_SEGMENT_SIGN` stays +1."),

    ("h2", "2.3", "Was die Ursache verdeckt hat",
     "What hid the cause"),
    ("bul",
     ["**Freie Halbrampen sind Kurzschlüsse gegen das Nullpotential.** Eine so "
      "beendete Stripline ergibt Γ = -1 (0,05 nH). Das Pad der lokalen Ports "
      "führte 1,2·10⁻⁴ A gegenüber 4,9·10⁻³ A auf der Leitung, also ~1 %: ein "
      "schwebender 0,11-pF-Kondensator, kein Rückweg.",
      "**Die Profilmessung summierte alle Lagen.** Mit dem Rückstrom der "
      "Massefläche ergab die Stripline 4,61 / 4,83 / 6,63; nur die Leiterbahn "
      "ergibt 3,6619 (exakt 3,66), die Microstrip-Leitung 2,78 (CST 2,85). "
      "`current_profile` hat jetzt den Parameter `layer`."],
     ["**Free terminal ramps are shorts to the reference.** A stripline ended "
      "that way gives Γ = -1 (0.05 nH). The pad of the local ports carried "
      "1.2·10⁻⁴ A against 4.9·10⁻³ A on the line, about 1 %: a floating "
      "0.11 pF capacitor, not a return.",
      "**The profile measurement summed all layers.** With the plane's return "
      "current the stripline read 4.61 / 4.83 / 6.63; the strip alone gives "
      "3.6619 (exact 3.66), the microstrip 2.78 (CST 2.85). `current_profile` "
      "now takes a `layer` argument."]),

    ("h2", "2.4", "Messverfahren ohne Port-Bezug",
     "Measurement without port references"),
    ("p",
     "`tools/check_gate7_waves.py` speist jede Leitung über einen "
     "Serienspalt weit vom Via. Auf der Leiterbahn-Lage werden zwischen Spalt "
     "und Via zwei Wellen angepasst (Restfehler 10⁻⁵ bis 10⁻³), zwei "
     "Anregungen ergeben S = B A⁻¹ an den ±5-mm-Ebenen. |S11| braucht keine "
     "Impedanz; das Impedanzverhältnis für S21 folgt aus der Reziprozität. "
     "Kein Pad, kein Pad-Via und kein Leitungsport geht ein.",
     "`tools/check_gate7_waves.py` feeds each line through a series gap far "
     "from the via. Two waves are fitted on the strip layer between gap and "
     "via (residual 10⁻⁵ to 10⁻³); two excitations give S = B A⁻¹ at the "
     "±5 mm planes. |S11| needs no impedance; the impedance ratio for S21 "
     "comes from reciprocity. No pad, pad via or line port enters."),
    ("code",
     "python tools/check_gate7_waves.py 5e9\n"
     "python tools/check_gate7_waves.py 10e9 --nside 48\n"
     "python tools/check_gate7_waves.py 5e9 --legacy-welds"),

    ("h2", "2.5", "Kontrollen und zurückgezogene Schlüsse",
     "Checks and withdrawn conclusions"),
    ("bul",
     ["Längere Leitungen (`--nside 48`) bei 10 GHz: 0,0316 statt 0,0325.",
      "Breitere Massefläche (`--margin 16`, 8,5 mm) bei 5 GHz: 0,0178 statt "
      "0,0152, beide PASS.",
      "Bei 10 GHz fällt die 8,5-mm-Fläche durch (0,169): Der von Randvias "
      "begrenzte Kanal hat dort seine erste Grenzfrequenz bei ~9,2 GHz "
      "(12,1 GHz bei 6,5 mm). Die Breite muss zur Referenz-Box passen; die "
      "genaue openEMS-Breite ist noch zu bestätigen."],
     ["Longer lines (`--nside 48`) at 10 GHz: 0.0316 against 0.0325.",
      "Wider plane (`--margin 16`, 8.5 mm) at 5 GHz: 0.0178 against 0.0152, "
      "both PASS.",
      "At 10 GHz the 8.5 mm plane fails (0.169): the via-fenced channel has "
      "its first cutoff near 9.2 GHz there (12.1 GHz at 6.5 mm). The width "
      "must match the reference box; the exact openEMS width is still to be "
      "confirmed."]),
    ("tbl", "Zurückgezogene Schlüsse aus den Kapiteln 3-14.",
     "Withdrawn conclusions from chapters 3-14.",
     ["Bisheriger Schluss", "Stand nach ADR 0016"],
     ["Earlier conclusion", "Status after ADR 0016"],
     retracted_rows, [8.0, 8.0], "ADR 0016"),

    ("h2", "2.6", "Weiteres Vorgehen", "Next steps"),
    ("num",
     ["Vollständige Testsuite mit der Änderung laufen lassen.",
      "Frühere Prüfungen mit Vias auf vollen Rooftops oder freien Halbrampen "
      "als Rückweg neu bewerten: `check_ground_via.py`, Pad-Fixture, "
      "`check_two_planes`, `check_multilayer`, Apertur- und Via-Port-Prüfungen, "
      "Modelle mit Abschluss-Vias.",
      "Einen Port mit echtem Rückweg entwerfen; bis dahin für Strukturen mit "
      "innerer Massefläche die Wellenauswertung verwenden.",
      "Breite der openEMS-Box bestätigen und `margin` danach festlegen."],
     ["Run the full test suite with the change.",
      "Re-examine earlier checks that weld vias to full rooftops or use free "
      "terminal ramps as a return: `check_ground_via.py`, pad fixture, "
      "`check_two_planes`, `check_multilayer`, aperture and via-port checks, "
      "models with load vias.",
      "Design a port with a real return; until then use the wave extraction "
      "for structures with an inner ground plane.",
      "Confirm the openEMS box width and set `margin` from it."]),
    ("note", "Hinweis zu den folgenden Kapiteln", "Note on the chapters below",
     "Die Kapitel 3 bis 14 sind der Stand der Untersuchung vor dem Fund vom "
     "14.12.2026 abends, unverändert bis auf die Nummerierung. Ihre "
     "Messwerte bleiben gültig; ihre Deutungen gelten nur, soweit Tabelle 4 "
     "sie nicht zurückzieht.",
     "Chapters 3 to 14 are the state of the investigation before the finding "
     "of the evening of 2026-12-14, unchanged except for their numbers. Their "
     "measurements stand; their interpretations hold only where Table 4 does "
     "not withdraw them."),
    ("pb",),
]


def _shift(blocks: list[tuple]) -> list[tuple]:
    """Renumber h1/h2 by one chapter (the solution is now chapter 2)."""
    out = []
    for b in blocks:
        if b[0] in ("h1", "h2") and b[1]:
            head, _, tail = b[1].partition(".")
            num = str(int(head) + 1) + ("." + tail if tail else "")
            b = (b[0], num) + tuple(b[2:])
        out.append(b)
    return out


# the old executive summary (h1 1, lead, bullets) is replaced by NEW_HEAD
BLOCKS: list[tuple] = NEW_HEAD + _shift(_OLD_BLOCKS[3:])


def render(lang: str, out: str) -> None:
    de = lang == "de"
    i = 2 if de else 3

    def pair(block, a, b):
        return block[a] if de else block[b]

    r = ((GermanReport if de else Report)(
        title=("Gate 7 — Befund, Lösung und weiteres Vorgehen" if de else
               "Gate 7 — Findings, solution and next steps"),
        author="PCB MoM Project",
        subject=("Stripline-Via-Microstrip gegen openEMS, CST, HFSS, Sonnet"
                 if de else
                 "Stripline-via-microstrip against openEMS, CST, HFSS, Sonnet"),
        header=("Gate 7 — Befund und Lösung" if de else
                "Gate 7 — findings and solution"),
        toc_title="Inhalt" if de else "Contents"))

    r.start_main()
    r.h1("", "Dokumentkontrolle" if de else "Document control")
    r.table(
        "Status" if de else "Status",
        ["Feld", "Wert"] if de else ["Field", "Value"],
        ([["Stand", "14.12.2026"],
          ["Gate 7", "GESCHLOSSEN — PASS 1-10 GHz (ADR 0016)"],
          ["Umfang", "Lösung (Kapitel 2) und alle Messungen der "
                     "Gate-7-Untersuchung (Kapitel 3-14)"],
          ["Nicht Gegenstand", "Neubewertung früherer Prüfungen mit "
                               "Vias auf vollen Rooftops (Abschnitt 2.6)"],
          ["Quellen", "validation/, tools/, CST-Projekte, ADR 0015, externe "
                      "Beurteilung"]]
         if de else
         [["Date", "2026-12-14"],
          ["Gate 7", "CLOSED — PASS 1-10 GHz (ADR 0016)"],
          ["Scope", "solution (chapter 2) and all measurements of the Gate 7 "
                    "investigation (chapters 3-14)"],
          ["Not covered", "re-examination of earlier checks with vias on full "
                          "rooftops (Section 2.6)"],
          ["Sources", "validation/, tools/, CST projects, ADR 0015, external "
                      "review"]]),
        [4.0, 10.0], "" if de else "")
    r.page_break()
    r.toc()
    r.page_break()

    for block in BLOCKS:
        kind = block[0]
        if kind == "h1":
            r.h1(block[1], pair(block, 2, 3))
        elif kind == "h2":
            r.h2(block[1], pair(block, 2, 3))
        elif kind == "p":
            r.p(pair(block, 1, 2))
        elif kind == "lead":
            r.lead(pair(block, 1, 2))
        elif kind == "bul":
            r.bullets(pair(block, 1, 2))
        elif kind == "num":
            r.numbered(pair(block, 1, 2))
        elif kind == "code":
            r.code(block[1])
        elif kind == "note":
            r.note(pair(block, 1, 2), pair(block, 3, 4))
        elif kind == "pb":
            r.page_break()
        elif kind == "tbl":
            rows = block[5](de) if callable(block[5]) else block[5]
            r.table(pair(block, 1, 2), pair(block, 3, 4), rows,
                    block[6], block[7])
        else:
            raise ValueError(f"unknown block {kind!r}")

    r.save(out)
    add_toc_page_numbers(r, out)
    r.save(out)
    print(f"wrote {out}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lang", choices=("de", "en", "both"), default="both")
    args = ap.parse_args(argv)

    docs = [("de", "Gate7_Befund_und_Plan.odt"),
            ("en", "Gate7_Findings_and_Plan_EN.odt")]
    for lang, name in docs:
        if args.lang not in ("both", lang):
            continue
        render(lang, os.path.join(ROOT, "docs", name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
