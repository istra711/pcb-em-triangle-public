"""Build the German LinkedIn long-read as an ODT.

    python tools/build_linkedin_article.py

The measured numbers and figures live in ``examples/linkedin/``; this script
only writes the document.  The ODT writer is ``tools/odt_builder.py`` (the same
one the implementation report uses).
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from odt_builder import Report  # noqa: E402


class GermanReport(Report):
    """Report with German figure and table labels."""

    def figure(self, *args, **kwargs):
        kwargs.setdefault("label", "Abbildung")
        return super().figure(*args, **kwargs)

    def table(self, *args, **kwargs):
        kwargs.setdefault("label", "Tabelle")
        return super().table(*args, **kwargs)

EX = os.path.join(ROOT, "examples", "linkedin")
DATA = os.path.join(EX, "results.json")
OUT = os.path.join(ROOT, "docs", "LinkedIn_MoM_Solver_Artikel.odt")


def fig(name: str) -> str:
    return os.path.join(EX, name)


def _norm(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def add_toc_page_numbers(r: Report, odt: str) -> None:
    """Render the ODT, find each heading's page, and fill the static TOC."""
    import shutil
    import subprocess
    import tempfile

    from pypdf import PdfReader

    soffice = os.environ.get(
        "SOFFICE", r"C:\Program Files\LibreOffice\program\soffice.exe")
    if not os.path.exists(soffice):
        print("LibreOffice not found; TOC without page numbers")
        return
    tmp = tempfile.mkdtemp(prefix="mom2d_toc_")
    try:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf",
                        "--outdir", tmp, odt], check=True, capture_output=True)
        pdf = os.path.join(tmp, os.path.splitext(os.path.basename(odt))[0] + ".pdf")
        reader = PdfReader(pdf)
        pages = [_norm(page.extract_text() or "") for page in reader.pages]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    labels = [f"{number}  {title}" if number else title
              for _, number, title, _ in r.headings]
    needles = [_norm(label) for label in labels]
    toc = {i for i, text in enumerate(pages)
           if sum(1 for needle in needles if needle in text) >= 8}
    start = max(toc) + 1 if toc else 0
    found: dict[str, int] = {}
    cursor = start
    for label, needle in zip(labels, needles):
        for i in range(cursor, len(pages)):
            if needle in pages[i]:
                found[label] = i + 1
                cursor = i
                break
    for label, needle in zip(labels, needles):
        if label in found:
            continue
        for i in range(0, start):
            if needle in pages[i]:
                found[label] = i + 1
                break
    r.pages.update(found)
    missing = [label for label in labels if label not in found]
    if missing:
        print(f"TOC: {len(found)}/{len(labels)} headings located; missing {missing}")
    else:
        print(f"TOC: {len(found)} headings located")


def load() -> dict:
    with open(DATA, encoding="utf-8") as fh:
        return json.load(fh)


def cover(r: Report) -> None:
    r.p("Ein Prompt, zwei Wochen, ein EM-Solver", "Title")
    r.p("Wie eine KI einen 2.5D-MoM-Solver für PCBs gebaut hat – und was die "
        "Messungen gegen Sonnet und openEMS zeigen", "Subtitle")
    r.p("", "Rule")
    r.p("Erfahrungsbericht  ·  Dezember 2026", "CoverMeta")
    r.p("Alle Beispiele sind mit dem beschriebenen Solver gerechnet und gegen "
        "zwei unabhängige Referenzen geprüft.", "CoverMeta")
    r.p("", "CoverMeta")
    r.p("623 Tests  ·  71 Testmodule  ·  14 Architekturentscheidungen  ·  "
        "8 Abnahmegates", "CoverMeta")
    r.p("", "Rule")
    r.p("Dies ist kein Werbetext für KI. Es ist der Versuch, eine Behauptung zu "
        "prüfen: dass eine KI heute ein Stück echter Ingenieursarbeit leisten "
        "kann – nicht nur ein Demo, sondern ein Werkzeug mit Tests, Grenzen und "
        "einem ehrlichen Fehlerprotokoll.", "Lead")
    r.start_main()


def control(r: Report) -> None:
    r.h1("", "Dokumentkontrolle")
    r.table(
        "Dokumentkontrolle.",
        ["Feld", "Wert"],
        [
            ["Titel", "Ein Prompt, zwei Wochen, ein EM-Solver"],
            ["Anlass", "LinkedIn-Langfassung zum Projekt „2.5D planarer MoM-Solver“"],
            ["Beispiele", "Mikrostreifenleitung, offener Stub (Notch-Filter), Dipol"],
            ["Referenzen", "Sonnet 17.56 (kommerzieller planarer MoM), openEMS 0.0.36 "
                            "(FDTD), analytische Formeln"],
            ["Messdaten", "`examples/linkedin/` (Rohdaten, Skripte, Figuren)"],
            ["Stand", "Dezember 2026"],
            ["Leserschaft", "RF-/SI-Ingenieure, Entwickler, und alle, die wissen wollen, "
                             "was KI in einem realen Projekt leistet"],
        ],
        [3.4, 13.2],
        "Die Zahlen in diesem Text sind Messungen aus dem Repository; die Rohdaten "
        "liegen bei den Beispielen.")
    r.toc()
    r.page_break()


def intro(r: Report) -> None:
    r.h1("1", "Der Auslöser")
    r.p("Vor ein paar Tagen habe ich überlegt, wie man die derzeit verfügbaren KIs "
        "wirklich herausfordern könnte. Da ich mich beruflich und privat viel mit "
        "EM-Simulation beschäftige, kam mir die Idee, dass ein 2.5D planarer "
        "MoM-Solver eine ziemlich harte Nuss sein könnte.")
    r.p("Meine Programmierkenntnisse reichen bei Weitem nicht aus, um ein solches "
        "Projekt selbst umzusetzen. Auch den notwendigen physikalischen Hintergrund "
        "musste ich mir erst mühsam aneignen. Also: Fisch an die Angel und einen "
        "Prompt geschrieben:")
    r.p("**„Baue mir einen 2.5D planaren MoM-Solver.“**")
    r.p("Nicht mehr und nicht weniger.")
    r.p("Dann habe ich zwei Wochen lang zugeschaut, wie sich die KI ihren Weg zum "
        "fertigen Ergebnis bahnt. Mit Tests, Simulationen, Verifikationen, "
        "Rückfragen, Design Gates und selbst auferlegten Regeln. Am Ende stand ein "
        "funktionsfähiger Solver mit eigener GUI, der tatsächlich brauchbare "
        "Ergebnisse liefert.")
    r.p("Dabei ist es faszinierend zu beobachten, wie die KI einen komplexen "
        "Entwicklungsplan aufstellt und dabei Kontrollmechanismen einbaut, die "
        "verhindern sollen, dass die Entwicklung zu früh in eine falsche Richtung "
        "läuft – möglicherweise sogar mit dem Risiko, ungenaue Ergebnisse zu "
        "produzieren.")
    r.p("Zu Beginn habe ich die KI nach einem Zeitplan gefragt. Sie hat detailliert "
        "aufgelistet, wie lange die einzelnen Meilensteine dauern würden. "
        "Erstaunlicherweise ist sie bei der Einschätzung ihrer eigenen "
        "Leistungsfähigkeit extrem unpräzise und unterschätzt sich offenbar "
        "maßlos. Aufgaben, für die sie mehrere Tage veranschlagt hatte, waren "
        "häufig in wenigen Minuten erledigt.")
    r.p("Ein solches Projekt hätte in klassischer Entwicklung vermutlich mindestens "
        "6–12 Mannmonate in Anspruch genommen, wenn nicht sogar mehr. Nach einer "
        "Woche war bereits eine erste brauchbare Version verfügbar. Alles, was "
        "danach kam, waren im Wesentlichen Verbesserungen und Optimierungen am "
        "Kern des MoM-Solvers.")
    r.p("Die Dialoge der KI – oder besser gesagt, ihre Monologe – während der "
        "Implementierung waren ausgesprochen lesenswert. Ich habe dabei einiges "
        "über die Entwicklung eines solchen Solvers und das dafür notwendige "
        "physikalische Hintergrundwissen gelernt. Zeitweise hatte ich tatsächlich "
        "den Eindruck, eine Vorlesung in angewandter Hochfrequenztechnik zu "
        "besuchen.")


def what_was_built(r: Report) -> None:
    r.h1("2", "Was in zwei Wochen entstanden ist")
    r.p("Das Ergebnis ist kein Spielzeug. Es ist ein Frequenzbereichs-MoM-Löser für "
        "die Klasse von PCB-Strukturen, die die Signalintegrität zwischen etwa 1 "
        "und 40 GHz bestimmen: Mikrostreifen- und Triplate-Leitungen, Vias, Pads "
        "und die Lagenübergänge dazwischen. Der Löser ist bewusst 2.5D: Metall ist "
        "eine Menge flächiger Schichten ohne Dicke und vertikaler Zylinder; der "
        "dielektrische Stapel ist seitlich unendlich und innerhalb jeder Lage "
        "homogen. Das ist ein engeres Modell als ein volles 3D-Netz – und genau "
        "das richtige für Platinen.")
    r.p("Die Arbeit wurde als acht aufeinander aufbauende Abnahmegates organisiert: "
        "Eine Phase ist fertig, wenn ihr Gate besteht, nicht wenn der Code läuft. "
        "Die Gates 0–3 bestehen; die späteren Gates sind teilweise offen. Das klingt "
        "nach einem Rückschritt, ist aber der Grund, warum ich den Ergebnissen "
        "überhaupt traue: Die offenen Punkte stehen mit Messung und Begründung im "
        "Repository, statt weggeredet zu werden.")
    r.p("Zum Umfang, Stand Dezember 2026:")
    r.table(
        "Projektumfang (Repository, Stand 5. Dezember 2026).",
        ["Größe", "Wert"],
        [
            ["Quellcode", "20.426 Zeilen Python in `src/mom2d/`"],
            ["Tests", "9.196 Zeilen in 71 Testmodulen"],
            ["Testlauf", "623 Tests, zuletzt grün in 22,6 min (1.358 s)"],
            ["Architekturentscheidungen", "14 ADRs (u. a. FFT, Via-Türme, Job-Format)"],
            ["Abnahmegates", "8 (Gate 0–7), jeweils mit Messwert und Schwelle"],
            ["Oberfläche", "Desktop-GUI, Gerber-Import, Touchstone, STL/STEP-Export"],
        ],
        [4.6, 12.0],
        "Quelle: `docs/changelog.md`, `validation/acceptance.md`, `docs/adr/`.")
    r.p("Bemerkenswert ist weniger die Zeilenzahl als die Arbeitsweise. Die KI hat "
        "nicht einfach Code produziert, der „irgendwie läuft“. Sie hat Tests "
        "geschrieben, Gegenbeispiele konstruiert, Messungen wiederholt und "
        "Behauptungen zurückgezogen, wenn eine Messung sie widerlegt hat. Im "
        "Repository steht ein ganzes Kapitel mit widerlegten Aussagen – jede mit "
        "der Messung, die sie erledigt hat. Für mich ist das der Unterschied "
        "zwischen einer Demo und einem Werkzeug.")
    r.note("Die nüchternen Zahlen",
           "Zwei Wochen, ein Prompt, 20.426 Zeilen Quellcode, 9.196 Zeilen Tests, "
           "623 grüne Tests, 14 Architekturentscheidungen und acht Gates. Das ist "
           "kein Beweis, dass KI Ingenieursarbeit ersetzt – aber es ist ein "
           "belastbarer Datenpunkt dafür, wie weit sie in einem klar umrissenen "
           "Projekt kommt.")


def example_intro(r: Report) -> None:
    r.h1("3", "Drei Beispiele, die man nachrechnen kann")
    r.p("Um nicht bei Eindrücken stehen zu bleiben, habe ich drei einfache "
        "Beispiele gebaut und gegen unabhängige Referenzen gestellt. Alle drei "
        "sind bewusst klein: eine Leitung, ein Filter, ein Dipol. Genau solche "
        "Fälle sind der Lackmustest, weil man das erwartete Verhalten aus der "
        "Leitungstheorie oder aus einem Lehrbuch kennt.")
    r.figure(
        fig("fig_geometry.png"),
        "Das Leiterbild der Beispiele: eine 25 mm lange Mikrostreifenleitung "
        "(0,5 mm breit) auf 0,254 mm RO4350B, mit einem 8,9 mm langen offenen "
        "Stub. Der Stub wirkt als Viertelwellen-Resonator und erzeugt bei etwa "
        "5 GHz eine Notch. Querschnitt nicht maßstäblich in der Dicke.",
        width_cm=15.2)


def example_line(r: Report) -> None:
    r.h2("3.1", "Die Leitung: MoM gegen FDTD und gegen einen kommerziellen MoM")
    r.p("Die erste Struktur ist eine 25 mm lange Mikrostreifenleitung: 0,5 mm "
        "breit auf 0,254 mm RO4350B (εr = 3,66), oben offen, unten Kupfer. Ich "
        "habe dieselbe Leitergeometrie mit drei Werkzeugen gerechnet:")
    r.bullets([
        "**dieser Solver** – planarer MoM, 0,5-mm-Raster, 31 Unbekannte, "
        "FFT-beschleunigte Matrix",
        "**openEMS 0.0.36** – Finite-Differenzen-Zeitbereich (FDTD), "
        "241.110 FDTD-Zellen, PML-Ränder",
        "**Sonnet 17.56** – kommerzieller planarer MoM, 0,05-mm-Zellen, "
        "Box-Ports",
    ])
    r.p("Die Durchlassdämpfung |S21| ist in Abbildung 2 über 1–10 GHz aufgetragen. Die "
        "drei Kurven liegen so dicht übereinander, dass man sie fast nicht "
        "unterscheiden kann. Die Welligkeit ist keine Rechenungenauigkeit: Die "
        "Leitung liegt mit rund 55 Ω nicht exakt bei den 50 Ω der Tore, und die "
        "Reflexionen am Ende erzeugen die periodische Welligkeit. Genau das "
        "erwartet man.")
    r.figure(
        fig("fig_line.png"),
        "Durchlassdämpfung der 25-mm-Leitung. Die drei Werkzeuge stimmen über "
        "1–10 GHz auf besser als 0,08 dB überein. Die Welligkeit kommt von der "
        "Fehlanpassung der rund 55-Ω-Leitung an 50 Ω, nicht vom Löser.",
        width_cm=15.2)
    r.table(
        "Vergleich der Durchlassdämpfung |S21| an ausgewählten Frequenzen.",
        ["f / GHz", "MoM (dieser Löser)", "openEMS", "Sonnet"],
        [
            ["1", "−0,03 dB", "−0,01 dB", "−0,02 dB"],
            ["2", "−0,06 dB", "−0,01 dB", "−0,03 dB"],
            ["5", "−0,04 dB", "−0,04 dB", "−0,03 dB"],
            ["10", "−0,08 dB", "−0,08 dB", "−0,01 dB"],
        ],
        [2.2, 5.2, 4.2, 4.2],
        "Rohdaten: `examples/linkedin/data/`; die Kurven sind in Abbildung 2 "
        "dargestellt. Die maximale Abweichung über den gesamten Bereich ist "
        "kleiner als 0,08 dB.")
    r.p("Man kann das Ergebnis auch anders lesen: Die Leitung ist so kurz, dass "
        "die Durchlassdämpfung fast null ist. Der eigentliche Test steckt in der "
        "Phase und in der Impedanz. Für die Phase bräuchte man allerdings "
        "dieselben Bezugsebenen; openEMS und Sonnet definieren ihre Tore "
        "unterschiedlich. Deshalb vergleiche ich hier bewusst nur den Betrag und "
        "zeige die Impedanz separat – mit dem ausdrücklichen Hinweis, dass das "
        "0,5-mm-Raster mit einer Zelle über der Leiterbreite die Querstromverteilung "
        "nicht auflösen kann.")
    r.p("Die Impedanz aus einem separaten Matching-Lauf auf derselben "
        "Querschnittsgeometrie (15 mm) liegt bei **56,97 Ω** (1 GHz), Sonnet "
        "liest **54,66 Ω**, die Hammerstad-Formel **53,62 Ω**. Die Abweichung von "
        "rund 4–6 % ist der Preis für das grobe Raster; sie ist im Repository als "
        "offener Punkt dokumentiert und nicht wegkalibriert. Für den "
        "Betragsvergleich der Durchlassdämpfung ist sie unkritisch, für eine "
        "Impedanzangabe wäre sie es.")


def example_notch(r: Report) -> None:
    r.h2("3.2", "Der Notch-Filter: eine echte Resonanz")
    r.p("Die zweite Struktur ist die gleiche Leitung mit einem 8,9 mm langen "
        "offenen Stub. Ein offener Stub wirkt in der Nähe seiner "
        "Viertelwellenlänge wie ein Kurzschluss; die Leitung sperrt dann. Bei "
        "5 GHz ist die Viertelwellenlänge in RO4350B etwa 8,9 mm – die Geometrie "
        "ist also absichtlich auf eine Notch bei 5 GHz ausgelegt.")
    r.p("Abbildung 3 zeigt |S21| und |S11| für alle drei Werkzeuge. Für |S21| "
        "liegen die Kurven bis 4 GHz innerhalb von etwa 0,6 dB übereinander. "
        "|S11| ist wegen der unterschiedlichen Bezugsebenen nur qualitativ "
        "vergleichbar. Die Notch liegt bei **4,96 GHz** (MoM), **4,90 GHz** "
        "(openEMS) und **5,00 GHz** (Sonnet) – alle drei innerhalb von 2 %. Die "
        "Tiefe der Notch unterscheidet sich dagegen deutlich: −31 dB, −24 dB und "
        "−78 dB. Das ist kein Widerspruch, sondern eine Auflösungsfrage: Eine "
        "ideale, verlustfreie Notch geht gegen −∞ dB; wie tief man sie tatsächlich "
        "sieht, hängt davon ab, wie fein der Stub und die Einspeisung vernetzt "
        "sind. Sonnet rechnet mit 0,05-mm-Zellen, der MoM hier mit 0,5-mm-Zellen.")
    r.figure(
        fig("fig_notch.png"),
        "Notch-Filter mit 8,9 mm offenem Stub. Links |S21|, rechts |S11|. Die "
        "Notch-Frequenz stimmt zwischen den Werkzeugen auf etwa 2 % überein; "
        "die Tiefe der Notch ist eine Funktion der Vernetzung und deshalb nicht "
        "direkt vergleichbar.",
        width_cm=15.4)
    r.table(
        "Notch-Filter: |S21| an ausgewählten Frequenzen und Minimum der Notch.",
        ["f / GHz", "MoM", "openEMS", "Sonnet"],
        [
            ["3", "−1,73 dB", "−1,69 dB", "−1,72 dB"],
            ["4", "−6,29 dB", "−5,81 dB", "−5,77 dB"],
            ["5", "−30,9 dB", "−23,9 dB", "−78,5 dB"],
            ["6", "−4,62 dB", "−4,40 dB", "−4,90 dB"],
            ["7", "−1,39 dB", "−1,62 dB", "−1,54 dB"],
        ],
        [2.2, 4.6, 4.6, 4.4],
        "Die Notch-Minima aus einer feinen Interpolation: 4,956 GHz / −35,4 dB "
        "(MoM), 4,900 GHz / −52,7 dB (openEMS), 4,9998 GHz / −80,4 dB (Sonnet). "
        "Rohdaten und Skripte: `examples/linkedin/`.")
    r.p("Für mich ist das der überzeugendste der drei Vergleiche. Eine Resonanz "
        "ist ein empfindlicher Test: Wenn die Wellenlänge, die effektive "
        "Permittivität oder die Randbedingungen falsch wären, würde die Notch "
        "sofort wandern. Sie wandert aber nur um 0,9 % gegenüber Sonnet – bei "
        "einem Prototyp, der zwei Wochen alt ist.")


def example_dipole(r: Report) -> None:
    r.h2("3.3", "Der Dipol: der alte LinkedIn-Witz")
    r.p("Ich kann mich noch gut daran erinnern, wie wir uns vor einem Jahr auf "
        "LinkedIn darüber lustig gemacht haben, dass eine KI nicht einmal einen "
        "Dipol vernünftig entwickeln kann oder bereits an einer einfachen "
        "PCB-Antenne scheitert. Das hat sich inzwischen grundlegend geändert – "
        "und der Dipol ist der direkteste Weg, das zu prüfen.")
    r.p("Ein dünner Halbwellendipol im Freiraum muss bei etwa 0,47 λ resonieren "
        "und dabei eine Strahlungswiderstand von rund 73 Ω zeigen. Abbildung 4 "
        "zeigt den Eingangswiderstand über der Dipollänge bei 5 GHz, einmal im "
        "Freiraum und einmal auf 0,254 mm RO4350B über einer Grundfläche.")
    r.figure(
        fig("fig_dipole.png"),
        "Dipol bei 5 GHz, 1-mm-Zellen. Links der Realteil, rechts der Imaginärteil "
        "des Eingangswiderstands. Im Freiraum liegt die Resonanz bei 0,469 λ mit "
        "R = 71,6 Ω; auf dem Substrat verkürzt sie sich auf 0,285 λ, und R "
        "kollabiert auf 0,018 Ω, weil das Bild der Antenne nur 0,254 mm entfernt "
        "ist.",
        width_cm=15.2)
    r.p("Die freie Resonanz liegt bei **0,469 λ** und **R = 71,6 Ω** – gegen "
        "73 Ω aus dem Lehrbuch, also innerhalb von 2 %. Auf dem Substrat "
        "verkürzt sich der Dipol auf **0,285 λ**, und der Strahlungswiderstand "
        "fällt auf **0,018 Ω**. Das ist zunächst überraschend, aber physikalisch "
        "richtig: Die Antenne liegt nur 0,254 mm über der Grundfläche, das sind "
        "bei 5 GHz λ/236. Das Bildströme löschen die Strahlung nahezu aus. Genau "
        "diese Größenordnung sagt die Spiegelladung voraus.")
    r.p("Der Dipol ist kein PCB-Antennendesign und ersetzt keine Messung. Er ist "
        "ein Sanity-Check für den Strahlungspfad: Der Löser muss die "
        "Sommerfeld-Integrale mit dem Verzweigungsschnitt auswerten, sonst käme "
        "keine endliche Strahlung heraus. Dass die Resonanz und der "
        "Strahlungswiderstand gleichzeitig stimmen, ist ein gutes Zeichen.")


def interpretation(r: Report) -> None:
    r.h1("4", "Was die Zahlen bedeuten – und was nicht")
    r.p("Die Beispiele zeigen, dass der Solver in seinem engen Gültigkeitsbereich "
        "brauchbare S-Parameter liefert. Sie zeigen nicht, dass er einen "
        "kommerziellen Solver ersetzt. Das wäre nach zwei Wochen auch eine "
        "unseriöse Behauptung.")
    r.p("Was ich für belastbar halte:")
    r.bullets([
        "Die Durchlassdämpfung einer einfachen Leitung stimmt mit zwei "
        "unabhängigen Verfahren auf besser als 0,1 dB überein.",
        "Die Notch-Frequenz eines offenen Stubs stimmt auf etwa 1–2 % – das ist "
        "der empfindlichste Test auf die effektive Permittivität und die "
        "Randbedingungen.",
        "Der Dipol reproduziert mit 0,469 λ und 71,6 Ω zwei Lehrbuchwerte, die "
        "nichts mit dem Lösungsweg zu tun haben.",
    ])
    r.p("Was ich ausdrücklich nicht behaupte:")
    r.bullets([
        "Keine Aussage über Produktionsreife, Konvergenz für beliebige "
        "Mehrlagenstrukturen oder verlustbehaftete Materialien.",
        "Keine Aussage über die absolute Genauigkeit der Impedanz: Das "
        "0,5-mm-Raster ist eine Zelle über der Leiterbreite; die Querstromverteilung "
        "ist damit nicht aufgelöst.",
        "Keine Aussage über Via-Übergänge, Antennenarrays oder vollflächige "
        "PCBs – dafür sind die offenen Gates im Repository da.",
    ])
    r.p("Die eigentliche Pointe ist deshalb nicht „die KI hat einen perfekten "
        "Solver gebaut“. Die Pointe ist: Sie hat einen Solver gebaut, der seine "
        "eigenen Grenzen kennt, sie aufschreibt und an ihnen weiterarbeitet. "
        "Genau das unterscheidet Ingenieursarbeit von einer Demo.")


def how_ai_worked(r: Report) -> None:
    r.h1("5", "Was die KI gut konnte – und wo sie sich irrte")
    r.p("Die auffälligste Beobachtung war nicht die Geschwindigkeit, sondern die "
        "Arbeitsweise. Die KI hat sich selbst Regeln gegeben: Jede Phase braucht "
        "ein Abnahmegate; jede Behauptung braucht eine Messung; jede Messung "
        "braucht ein Skript, das sie reproduziert. Wenn eine Messung eine frühere "
        "Behauptung widerlegt hat, wurde nicht die Messung weggeredet, sondern "
        "die Behauptung zurückgezogen – und der Vorgang dokumentiert.")
    r.p("Ein Beispiel, das ich besonders lehrreich fand: Die erste Version des "
        "Lösers behauptete, die Impedanz einer Mikrostreifenleitung stimme auf "
        "1,2 % mit der Hammerstad-Formel. Später stellte sich heraus, dass die "
        "Zahl von einer bestimmten Randbedingung abhing und dass die "
        "Querstromverteilung im groben Raster gar nicht frei war. Die KI hat die "
        "Behauptung nicht einfach stehen lassen, sondern die Messung wiederholt, "
        "die Abweichung erklärt und den offenen Punkt im Bericht vermerkt. Für "
        "mich ist das der Moment, in dem ich angefangen habe, dem Projekt zu "
        "trauen.")
    r.p("Natürlich hat die KI auch Fehler gemacht. Sie hat Zeitpläne "
        "unterschätzt, manchmal lange an einer falschen Annahme gearbeitet und "
        "gelegentlich eine analytische Referenz falsch implementiert – dann aber "
        "gemerkt, dass die Referenz und nicht der Solver falsch war. Das ist "
        "nicht verwunderlich. Verwunderlich ist, wie systematisch sie dabei "
        "vorgegangen ist.")
    r.p("Und dann ist da noch die Sache mit den Zeitplänen. Die KI hat für "
        "Aufgaben, die sie in wenigen Minuten erledigt hat, mehrere Tage "
        "veranschlagt. Sie unterschätzt sich also nicht nur ein bisschen, "
        "sondern systematisch. Vielleicht ist das ein gutes Zeichen: Wer die "
        "eigene Arbeit für schwieriger hält als sie ist, plant vorsichtiger.")


def meaning(r: Report) -> None:
    r.h1("6", "Was das für uns bedeutet")
    r.p("Einerseits bin ich fasziniert von der Leistungsfähigkeit dieser Systeme, "
        "andererseits ist es durchaus erschreckend zu sehen, wie einfach manche "
        "Dinge plötzlich werden und wie viele Hürden wegfallen, für die man "
        "früher Experten fragen oder gleich ein ganzes Team zusammenstellen "
        "musste.")
    r.p("Natürlich wird eine KI nicht einfach eine PCB-Antenne entwickeln, einen "
        "Messaufbau erstellen, diese vermessen und das Design so lange "
        "optimieren, bis es serienreif ist. Zumindest noch nicht. Aber die "
        "einzelnen Entwicklungsschritte lassen sich durch KI inzwischen enorm "
        "beschleunigen.")
    r.p("Eines ist für mich ziemlich klar: Die Arbeitswelt wird sich unter diesem "
        "Druck verändern. Das bringt Risiken mit sich, eröffnet aber gleichzeitig "
        "gewaltige Möglichkeiten, die bisher kaum vorstellbar waren.")
    r.p("Für mich persönlich ist eine dieser Möglichkeiten besonders spannend: "
        "Ich kann inzwischen Ideen, die ich schon lange im Kopf habe, innerhalb "
        "relativ kurzer Zeit in funktionierende Software-Tools umsetzen. Die "
        "Hürde, sich zunächst jahrelang fundierte Softwarekenntnisse aneignen zu "
        "müssen, um eine eigene Idee realisieren zu können, wird deutlich "
        "kleiner. Der generierte Code funktioniert mittlerweile oft erstaunlich "
        "gut und ist mit überschaubarem Aufwand zu einem stabilen Werkzeug "
        "weiterzuentwickeln.")
    r.p("Das bedeutet: Jeder, der eine gute Idee hat, bekommt zunehmend die "
        "Möglichkeit, sie auch selbst umzusetzen. Und ich glaube, genau das wird "
        "noch einige Türen öffnen, von denen wir heute noch gar nicht wissen, "
        "dass es sie gibt.")
    r.p("Und genau hier sehe ich auch unseren entscheidenden Vorsprung gegenüber "
        "der KI: **Wir Menschen haben Ideen.** Wir sind neugierig, entwickeln "
        "eigene Vorstellungen, hinterfragen Dinge und kommen manchmal auf völlig "
        "neue Ansätze, einfach weil wir uns etwas vorstellen können, das es "
        "bisher noch nicht gibt.")
    r.p("Eine KI kann diese Ideen aufgreifen, weiterentwickeln und mit einer "
        "inzwischen beeindruckenden Geschwindigkeit umsetzen. Aber der "
        "ursprüngliche kreative Impuls, die Neugier und der Wunsch, etwas Neues "
        "auszuprobieren, kommen von uns. Zumindest sehe ich das heute noch als "
        "einen wesentlichen Unterschied.")
    r.p("Vielleicht sollten wir deshalb weniger darüber nachdenken, ob KI uns "
        "ersetzt, sondern vielmehr darüber, was wir mit diesen neuen "
        "Möglichkeiten anfangen können.")
    r.note("Die Frage, die bleibt",
           "Wie seht ihr das? Ist menschliche Kreativität und Ideenreichtum "
           "tatsächlich unser entscheidender Vorsprung gegenüber der KI – oder "
           "wird auch dieser Unterschied irgendwann verschwinden?")


def appendix(r: Report) -> None:
    r.h1("Anhang A", "So sind die Beispiele gebaut")
    r.p("Alle Beispiele liegen im Projekt unter `examples/linkedin/`. Die "
        "Rohdaten sind CSV-, Touchstone- und Sonnet-Log-Dateien; die Figuren "
        "werden mit `compare.py`, `dipole.py` und `make_geometry.py` erzeugt. "
        "Die wichtigsten Schritte:")
    r.code("""# 1. MoM: 25-mm-Leitung und Notch-Filter
cd examples/linkedin
python -m mom2d.cli run msl_25mm.json  -o data/mom_line.s2p
python -m mom2d.cli run stub_notch.json -o data/mom_notch.s2p

# 2. openEMS: dieselbe Geometrie headless (Octave)
octave-cli --no-gui --eval "run('openems/line_headless.m')"

# 3. Sonnet: Projektdateien mit em.exe rechnen
em.exe sonnet/line25.son
em.exe sonnet/notch.son""")
    r.p("Die Figuren und der Vergleich entstehen anschließend mit "
        "`examples/linkedin/compare.py`, `dipole.py` und `make_geometry.py`.")
    r.p("Die Sonnet- und openEMS-Läufe sind auf derselben Windows-Maschine "
        "entstanden (32 GB RAM, 16 logische Prozessoren). Die Sonnet-Version ist "
        "17.56, openEMS 0.0.36 mit Octave 4.2.2. Die MoM-Läufe nutzen das "
        "Projekt-Python 3.11.5.")
    r.table(
        "Laufzeiten der Beispiele (grobe Orientierung, keine Benchmark-Aussage).",
        ["Lauf", "Modell", "Zeit"],
        [
            ["MoM, 25-mm-Leitung", "31 Unbekannte, 19 Frequenzen", "13,2 s"],
            ["openEMS, 25-mm-Leitung", "241.110 FDTD-Zellen, 1–10 GHz", "25 s"],
            ["Sonnet, 25-mm-Leitung", "0,05-mm-Zellen, 19 Frequenzen", "ca. 2 s"],
            ["MoM, Dipol", "11 Längen, 2 Umgebungen", "33 s"],
        ],
        [5.4, 7.2, 3.0],
        "Die Zahlen sind nicht vergleichbar im Sinne eines Benchmarks: "
        "unterschiedliche Vernetzung, unterschiedliche Verfahren, unterschiedliche "
        "Hardware-Auslastung. Sie zeigen nur, dass die Beispiele auf einem "
        "Laptop laufen.")
    r.p("Wer die Beispiele nachrechnen will, findet die Job-Dateien, die "
        "Sonnet-Projekte, die openEMS-Skripte und die Rohdaten im Repository. "
        "Die Sonnet- und openEMS-Namen sind Marken der jeweiligen Inhaber; die "
        "Nennung ist eine Referenz, keine Empfehlung oder Zertifizierung.")


def main() -> None:
    r = GermanReport(
        title="Ein Prompt, zwei Wochen, ein EM-Solver",
        author="LinkedIn-Langfassung",
        subject="2.5D planarer MoM-Solver für PCBs – Erfahrungsbericht mit "
                "Messungen gegen Sonnet und openEMS",
        header="Ein Prompt, zwei Wochen, ein EM-Solver  ·  Dezember 2026",
        toc_title="Inhalt",
    )
    cover(r)
    control(r)
    intro(r)
    what_was_built(r)
    example_intro(r)
    example_line(r)
    example_notch(r)
    example_dipole(r)
    interpretation(r)
    how_ai_worked(r)
    meaning(r)
    appendix(r)
    r.save(OUT)
    try:
        add_toc_page_numbers(r, OUT)
        r.save(OUT)
    except Exception as exc:  # LibreOffice/pypdf are optional for the ODT itself
        print(f"TOC page numbers skipped: {exc}")


if __name__ == "__main__":
    main()
