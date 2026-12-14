"""Build the LinkedIn publication guide as an ODT.

    python tools/build_linkedin_guide.py

This is the working document for the chosen plan:

* a German post with three images (line, notch, dipole),
* two to three days later a LinkedIn article based on the German ODT,
* the article link added to the profile and to the first comment afterwards.

The guide names every file, every click and every decision.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from odt_builder import Report  # noqa: E402
from build_linkedin_article import add_toc_page_numbers  # noqa: E402

OUT = os.path.join(ROOT, "docs", "LinkedIn_Publikationsleitfaden.odt")
POST = os.path.join(ROOT, "docs", "LinkedIn_MoM_Solver_Post_EN.txt")


class GermanReport(Report):
    def figure(self, *args, **kwargs):
        kwargs.setdefault("label", "Abbildung")
        return super().figure(*args, **kwargs)

    def table(self, *args, **kwargs):
        kwargs.setdefault("label", "Tabelle")
        return super().table(*args, **kwargs)


def post_text() -> str:
    with open(POST, encoding="utf-8") as fh:
        return fh.read().strip()


def cover(r: Report) -> None:
    r.p("LinkedIn-Publikationsleitfaden", "Title")
    r.p("Englischer Beitrag mit 3 Bildern + LinkedIn-Artikel nach 2–3 Tagen", "Subtitle")
    r.p("", "Rule")
    r.p("Arbeitsdokument  ·  Dezember 2026", "CoverMeta")
    r.p("Für den Beitrag „One Prompt, Two Weeks, One EM Solver“", "CoverMeta")
    r.p("", "CoverMeta")
    r.p("Dieser Leitfaden ist die Arbeitsanweisung für genau deinen Plan: "
        "welche Datei du wann öffnest, was du in LinkedIn einfügst, wo die "
        "Bilder und Tabellen hinkommen und wann der Artikel-Link gesetzt wird.",
        "Lead")
    r.start_main()


def plan(r: Report) -> None:
    r.h1("1", "Der Plan auf einer Seite")
    r.p("Der Beitrag geht **ohne Link** online. Der Artikel kommt **2–3 Tage "
        "später**. Der Link wird erst dann gesetzt – im Profil und als erster "
        "Kommentar unter dem Beitrag. So bekommt der Beitrag seine erste "
        "Reichweite, bevor der externe Link dazukommt.")
    r.table(
        "Der Ablauf.",
        ["Wann", "Was", "Datei / Ziel"],
        [
            ["Tag 0 (Mo)", "Post-Text, drei Bilder und Artikel prüfen; "
                            "Tabellen-Screenshots vorbereiten",
             "Post-Text, 3 Bilder, Artikel-ODT"],
            ["Tag 1 (Di), 8:00–9:30", "Englischen Beitrag mit drei Bildern posten",
             "LinkedIn → „Beitrag verfassen“"],
            ["Tag 1 (Di), 9:30–11:00", "Kommentare beantworten, keine Links",
             "Beitrag"],
            ["Tag 3 (Do), 8:00–9:30", "Englischen LinkedIn-Artikel veröffentlichen",
             "Article-ODT → Artikel-Editor"],
            ["Tag 3 (Do), danach", "Artikel in „Ausgewählt“ (Featured) legen",
             "Profil → Ausgewählt → Link"],
            ["Tag 3 (Do), danach", "Ersten Kommentar mit Artikel-Link setzen",
             "Beitrag → Kommentar"],
            ["Woche 2 (optional)", "6-seitiges PDF-Karussell als zweiter Post",
             "selbst erstellt; Inhalte in Anhang D"],
        ],
        [3.4, 8.0, 5.2],
        "Der Beitrag bleibt bis Tag 3 ohne Link. Der Artikel-Link kommt erst, "
        "wenn der Artikel wirklich online ist.")
    r.p("Wenn du nur **einen** Post machen willst: den Beitrag mit drei Bildern. "
        "Das Karussell ist die Alternative, nicht ein zusätzlicher Post in "
        "derselben Woche.")


def files(r: Report) -> None:
    r.h1("2", "Welche Datei wofür")
    r.p("Alle Dateien liegen im Projekt. Die folgende Tabelle sagt genau, was "
        "du öffnest und wohin es gehört.")
    r.table(
        "Die Dateien und ihre Verwendung.",
        ["Datei", "Inhalt", "Verwendung"],
        [
            ["`docs/LinkedIn_MoM_Solver_Post_EN.txt`",
             "1.464 Zeichen, englischer Post-Text",
             "In den Beitrag kopieren"],
            ["`examples/linkedin/fig_line_en.png`",
             "Line comparison MoM / openEMS / Sonnet",
             "Bild 1 im Beitrag"],
            ["`examples/linkedin/fig_notch_en.png`",
             "Notch filter with a resonance at 5 GHz",
             "Bild 2 im Beitrag"],
            ["`examples/linkedin/fig_dipole_en.png`",
             "Dipole: 0.469 λ and 71.6 Ω",
             "Bild 3 im Beitrag"],
            ["`docs/LinkedIn_MoM_Solver_Article_EN.odt`",
             "11-page English long-read",
             "Quelle für den LinkedIn-Artikel"],
            ["`docs/LinkedIn_MoM_Solver_Article_EN.pdf`",
             "Print version of the same long-read",
             "Vorschau und Screenshots der Tabellen"],
            ["`examples/linkedin/fig_geometry_en.png`",
             "Top view and cross-section",
             "Nur im Artikel, nicht im Beitrag"],
        ],
        [7.0, 6.0, 4.0],
        "Die deutsche Fassung (`Beitrag.txt`, `Artikel.odt`) bleibt als Reserve, "
        "gehört aber nicht zu diesem Plan. Nicht parallel posten.")
    r.note("Drei Bilder, nicht vier",
           "Der Beitrag nutzt bewusst nur die drei Messplots: Leitung, Notch, "
           "Dipol. Die Geometrie-Abbildung ist ein viertes Bild und würde den "
           "Post überladen; sie kommt nur im Artikel vor.")


def post_steps(r: Report) -> None:
    r.h1("3", "Der englische Beitrag: Schritt für Schritt")
    r.p("Zeitbedarf: etwa 10 Minuten für das Posten, plus 60–90 Minuten für "
        "Kommentare danach.")
    r.numbered([
        "**LinkedIn öffnen** und auf der Startseite oben im Feld „Beitrag "
        "verfassen“ klicken.",
        "**Text einfügen:** `docs/LinkedIn_MoM_Solver_Post_EN.txt` komplett "
        "kopieren und einfügen. Die erste Zeile muss stehen bleiben: „One prompt. "
        "Two weeks. One 2.5D MoM solver for PCBs.“",
        "**Zeichen prüfen:** Der Text hat 1.464 Zeichen (Limit: 3.000). Die "
        "ersten rund 210 Zeichen sind vor „mehr anzeigen“ sichtbar; die erste "
        "Zeile ist der Hook.",
        "**Bilder hinzufügen:** auf das Bild-Symbol klicken und genau diese drei "
        "Dateien in dieser Reihenfolge auswählen: `fig_line_en.png`, "
        "`fig_notch_en.png`, `fig_dipole_en.png`.",
        "**Alt-Texte setzen:** Nach dem Upload auf „Alt-Text hinzufügen“ (ALT) "
        "klicken und die Texte aus Anhang B einsetzen.",
        "**Hashtags:** ans Ende des Textes: `#RF #EMC #PCBDesign #Simulation #AI`. "
        "Nicht mehr als fünf.",
        "**Keinen Link in den Beitragstext.** Keine URL, kein „Link im ersten "
        "Kommentar“, kein „mehr in meinem Profil“ mit Link. Der Artikel kommt "
        "erst an Tag 3.",
        "**Vorschau prüfen:** Wird die erste Zeile abgeschnitten? Sind die drei "
        "Bilder in der richtigen Reihenfolge? Ist der Text nicht zu lang?",
        "**Posten:** Dienstag bis Donnerstag zwischen 8:00 und 9:30 Uhr MEZ. "
        "Nicht freitags nachmittags, nicht am Wochenende.",
        "**Post-Link kopieren** und für die Analytics aufbewahren. In den "
        "ersten 60–90 Minuten aktiv bleiben.",
    ])
    r.note("Die erste Zeile entscheidet",
           "„One prompt. Two weeks. One 2.5D MoM solver for PCBs.“ ist kurz, "
           "konkret und überraschend. Ersetze sie nicht durch eine allgemeine "
           "Einleitung wie „Artificial intelligence is changing the world“.")


def first_hour(r: Report) -> None:
    r.h1("4", "Die ersten 60–90 Minuten")
    r.p("Die ersten Kommentare entscheiden, ob der Beitrag weiter ausgespielt "
        "wird. Plane die Zeit ein.")
    r.bullets([
        "**Antworte auf jeden Kommentar** in den ersten 60–90 Minuten – kurz, "
        "konkret, mit einer Rückfrage, wenn es passt.",
        "**Keine Links in den Antworten.** Der Artikel ist noch nicht online; "
        "verweise auf die Langfassung erst an Tag 3.",
        "**Frage zurückgeben:** „Würdest du so ein Tool eher für "
        "Machbarkeitsstudien oder für die Serienentwicklung einsetzen?“",
        "**Nicht liken, ohne zu antworten.** Ein „Danke!“ ist kein Gespräch.",
        "**Nichts nachträglich bearbeiten**, solange der Beitrag Reichweite "
        "aufbaut. Tippfehler kannst du stehen lassen; eine Bearbeitung kann den "
        "Beitrag aus dem Feed nehmen.",
    ])
    r.p("Nach 24 Stunden: Analytics prüfen, weitere Kommentare beantworten. "
        "Noch keinen Artikel-Link setzen; der Artikel kommt erst an Tag 3.")


def article_steps(r: Report) -> None:
    r.h1("5", "Der englische LinkedIn-Artikel: Schritt für Schritt")
    r.p("Der Artikel ist die Langfassung. Er erscheint 2–3 Tage nach dem "
        "Beitrag, idealerweise Donnerstag 8:00–9:30 Uhr MEZ. Du veröffentlichst "
        "ihn als **LinkedIn-Artikel**, nicht als PDF-Dokumentpost.")
    r.h2("5.1", "Quelle öffnen")
    r.bullets([
        "`docs/LinkedIn_MoM_Solver_Article_EN.odt` in LibreOffice oder Word "
        "öffnen. Das ist die Quelle, aus der du die Abschnitte kopierst.",
        "`docs/LinkedIn_MoM_Solver_Article_EN.pdf` parallel öffnen. Daraus nimmst "
        "du die Screenshots der Tabellen 3 und 4.",
        "Die ODT-Datei nicht als Ganzes hochladen. Der Artikel-Editor braucht "
        "Text und Bilder einzeln.",
    ])
    r.h2("5.2", "Artikel anlegen")
    r.numbered([
        "`https://www.linkedin.com/pulse/` öffnen oder auf der Startseite "
        "„Beitrag verfassen“ → „Artikel schreiben“ wählen.",
        "**Titel:** „One Prompt, Two Weeks, One EM Solver“.",
        "**Untertitel:** „How an AI built a 2.5D MoM solver for PCBs – and what "
        "the measurements against Sonnet and openEMS show“.",
        "**Titelbild:** `examples/linkedin/fig_line_en.png` hochladen. Es ist "
        "okay, dass der Leitungsvergleich später im Artikel noch einmal in "
        "voller Größe erscheint; das Cover ist eine eigene Fläche.",
    ])
    r.h2("5.3", "Text einfügen")
    r.p("Die ODT-Datei abschnittsweise in den Artikel-Editor kopieren. Die "
        "Reihenfolge und was du weglässt:")
    r.table(
        "Abschnitte aus der ODT in den Artikel.",
        ["ODT-Abschnitt", "Im Artikel?", "Hinweis"],
        [
            ["Document control / Contents", "Nein",
             "Interne Metadaten; im Artikel nicht nötig"],
            ["1 The trigger", "Ja", "Unverändert übernehmen"],
            ["2 What emerged in two weeks", "Ja",
             "Table 2 optional als kurze Aufzählung"],
            ["3 Three examples …", "Ja", "Mit Figure 1 (Geometrie) beginnen"],
            ["3.1 The line", "Ja",
             "Figure 2 und Table 3 als Screenshot"],
            ["3.2 The notch filter", "Ja",
             "Figure 3 und Table 4 als Screenshot"],
            ["3.3 The dipole", "Ja", "Figure 4"],
            ["4 What the numbers mean", "Ja", "Unverändert"],
            ["5 What the AI did well", "Ja", "Unverändert"],
            ["6 What this means for us", "Ja", "Mit der Schlussfrage"],
            ["Appendix A How the examples are built", "Optional",
             "Auf 2–3 Sätze kürzen oder weglassen"],
        ],
        [6.4, 3.2, 7.4],
        "Überschriften im Artikel-Editor als H2/H3 setzen, nicht als fette "
        "Absätze.")
    r.h2("5.4", "Bilder und Tabellen")
    r.p("Die ODT-Tabellen lassen sich im LinkedIn-Artikel-Editor nicht "
        "zuverlässig einfügen. Nutze für die zwei wichtigen Tabellen "
        "Screenshots aus der PDF:")
    r.table(
        "Artikelbilder und Tabellen.",
        ["ODT-Inhalt", "Datei / Quelle", "Wo im Artikel"],
        [
            ["Figure 1: Geometry", "`fig_geometry_en.png`",
             "Nach dem Einstieg in Abschnitt 3"],
            ["Figure 2: Line", "`fig_line_en.png`", "In Abschnitt 3.1"],
            ["Table 3: Line |S21|", "Screenshot PDF Seite 6",
             "Direkt nach Figure 2"],
            ["Figure 3: Notch", "`fig_notch_en.png`", "In Abschnitt 3.2"],
            ["Table 4: Notch |S21|", "Screenshot PDF Seite 7",
             "Direkt nach Figure 3"],
            ["Figure 4: Dipole", "`fig_dipole_en.png`", "In Abschnitt 3.3"],
            ["Table 2: Project scope", "Optional: Screenshot PDF Seite 4",
             "Nur wenn der Artikel nicht zu lang wird"],
            ["Table 5: Runtime", "Optional: Screenshot PDF Seite 10",
             "Nur wenn du die Laufzeiten zeigen willst"],
        ],
        [4.8, 6.2, 6.0],
        "Table 1 (Document control) weglassen. Die Screenshots sauber "
        "zuschneiden, sodass nur die Tabelle zu sehen ist.")
    r.p("Für die Screenshots: PDF-Seite öffnen, Tabelle mit dem Snipping-Tool "
        "oder der Bildschirmfoto-Funktion ausschneiden, als PNG speichern und "
        "im Artikel an der genannten Stelle einfügen. Die Tabellen dürfen ruhig "
        "etwas größer sein; sie tragen die Zahlen, die den Artikel glaubwürdig "
        "machen.")
    r.h2("5.5", "Veröffentlichen")
    r.numbered([
        "**Vorschau prüfen:** Titel, Untertitel, Titelbild, alle Abschnitte, "
        "alle Bilder, keine kaputten Tabellen.",
        "**Veröffentlichen** klicken.",
        "**Artikel-URL kopieren** und für Schritt 6 bereithalten.",
    ])


def link_steps(r: Report) -> None:
    r.h1("6", "Den Link setzen – genau")
    r.p("Der Artikel ist online. Jetzt kommt der Link dorthin, wo er nicht den "
        "Start des Beitrags stört: ins Profil und als erster Kommentar unter "
        "den bereits gelaufenen Beitrag.")
    r.numbered([
        "**Profil → „Ausgewählt“ (Featured)** öffnen.",
        "**„Link hinzufügen“** wählen, die Artikel-URL einfügen, Titel „One "
        "Prompt, Two Weeks, One EM Solver“ setzen und speichern.",
        "**Zum ursprünglichen Beitrag** gehen und einen Kommentar schreiben: "
        "„The long version with all measurements, raw data and the "
        "Sonnet/openEMS projects is now available as an article: [article URL]“.",
        "**Kommentar anheften**, falls LinkedIn das anbietet.",
        "**Den Beitrag selbst nicht bearbeiten.** Eine Bearbeitung kann die "
        "Ausspielung zurücksetzen; der Kommentar reicht.",
    ])
    r.p("Warum erst jetzt? Der Beitrag ist zwei bis drei Tage alt; seine erste "
        "Reichweitenwelle ist vorbei. Ein Link im Kommentar zu diesem Zeitpunkt "
        "kostet deutlich weniger Reichweite als ein Link im frischen Beitrag.")
    r.note("Wenn du gar keinen Link im Beitrag willst",
           "Dann nur den Featured-Link im Profil setzen und den Kommentar "
           "weglassen. Der Artikel ist trotzdem über dein Profil erreichbar.")


def carousel(r: Report) -> None:
    r.h1("7", "Optional: das 6-seitige PDF-Karussell")
    r.p("Das Karussell ist die Alternative zum Beitrag mit drei Bildern – nicht "
        "ein zusätzlicher Post in derselben Woche. Format: 1080 × 1350 px "
        "(4:5), sechs Seiten, PDF unter 100 MB.")
    r.table(
        "Die sechs Seiten des Karussells.",
        ["Seite", "Inhalt", "Text"],
        [
            ["1", "Titel", "One Prompt. Two Weeks. One EM Solver."],
            ["2", "Der Prompt", "“Build me a 2.5D planar MoM solver.” "
                                 "20,426 lines of code, 623 tests, 8 gates."],
            ["3", "Leitung", "|S21| over 1–10 GHz: MoM, openEMS and Sonnet "
                              "within 0.08 dB."],
            ["4", "Notch-Filter", "Resonance at 4.96 / 4.90 / 5.00 GHz – "
                                   "all within 2%."],
            ["5", "Dipol", "0.469 λ and 71.6 Ω in free space – against 73 Ω "
                            "from the textbook."],
            ["6", "Fazit + Frage", "What would you build at this speed? "
                                    "Long version in my profile."],
        ],
        [1.6, 3.4, 11.6],
        "Eine Aussage pro Seite, große Schrift (mind. 28 pt), viel Weißraum. "
        "Keine Tabelle, keine Legende, kein Fließtext.")
    r.p("Hochladen: „Beitrag verfassen“ → „Dokument hinzufügen“ → PDF wählen → "
        "Titel „One Prompt, Two Weeks, One EM Solver“ → posten. Kein Link im "
        "Dokument; der Artikel-Link kommt wieder über Profil und Kommentar.")


def timeline(r: Report) -> None:
    r.h1("8", "Der 7-Tage-Plan")
    r.table(
        "Zeitplan.",
        ["Tag", "Aktion", "Zeit"],
        [
            ["Tag 0 (Mo)", "Post-Text, drei Bilder, Artikel und Tabellen-"
                            "Screenshots prüfen", "20 min"],
            ["Tag 1 (Di)", "Beitrag mit drei Bildern posten", "8:00–9:30"],
            ["Tag 1 (Di)", "Kommentare beantworten", "9:30–11:00"],
            ["Tag 2 (Mi)", "Analytics prüfen, weitere Kommentare beantworten", "15 min"],
            ["Tag 3 (Do)", "LinkedIn-Artikel veröffentlichen", "8:00–9:30"],
            ["Tag 3 (Do)", "Featured-Link und erster Kommentar", "nach dem Artikel"],
            ["Tag 4–5", "Kommentare und DMs nachziehen; keine neuen Posts", "15 min/Tag"],
            ["Woche 2", "Optional: Karussell oder ein zweiter Beitrag mit "
                         "anderem Hook", "8:00–9:30"],
        ],
        [2.6, 10.0, 4.0],
        "Maximal zwei Posts pro Woche zu demselben Thema. Der zweite Post darf "
        "nicht wie eine Wiederholung aussehen.")
    r.p("Wenn der Beitrag am Dienstag nicht läuft: nicht sofort löschen und neu "
        "posten. Warte mindestens 48 Stunden, ändere den Hook und poste "
        "frühestens in der folgenden Woche erneut.")


def checklist(r: Report) -> None:
    r.h1("9", "Checkliste vor dem Klick")
    r.bullets([
        "**Beitrag:** 1.464 Zeichen, erste Zeile „One prompt. Two weeks. One "
        "2.5D MoM solver for PCBs.“, keine Tippfehler in den ersten zwei Zeilen.",
        "**Bilder:** genau drei Dateien in dieser Reihenfolge: `fig_line_en.png`, "
        "`fig_notch_en.png`, `fig_dipole_en.png`. Keine Geometrie im Beitrag.",
        "**Alt-Texte:** für alle drei Bilder gesetzt (Anhang B).",
        "**Hashtags:** `#RF #EMC #PCBDesign #Simulation #AI` – genau fünf.",
        "**Kein Link** im Beitragstext.",
        "**Artikel:** `Article_EN.odt` geöffnet, Titel/Untertitel gesetzt, "
        "Titelbild hochgeladen, Abschnitte 1–6 übernommen, Document control "
        "weggelassen.",
        "**Tabellen:** Table 3 und 4 als Screenshots aus der englischen PDF "
        "eingefügt; Table 1 weggelassen, Tables 2 und 5 optional.",
        "**Bilder im Artikel:** Geometrie, Leitung, Notch, Dipol an den "
        "richtigen Stellen.",
        "**Link:** erst nach dem Artikel; Featured und erster Kommentar; "
        "Beitrag nicht bearbeiten.",
        "**Zeit:** Dienstag und Donnerstag, 8:00–9:30 Uhr MEZ; 60–90 Minuten "
        "für Kommentare reserviert.",
    ])


def legal(r: Report) -> None:
    r.h1("10", "Rechtliches und Ton")
    r.p("Ein technischer Beitrag über kommerzielle Werkzeuge ist unkritisch, "
        "solange du sauber bleibst:")
    r.bullets([
        "**Sonnet** ist eine Marke von Sonnet Software, Inc. Die Nennung ist "
        "eine Referenz, keine Empfehlung. Keine Logos ohne Erlaubnis.",
        "**openEMS** ist Open Source; die Tutorial-Skripte stehen unter "
        "CC-BY-SA. Die Attribution steht in `examples/linkedin/README.md`.",
        "**Sonnet-Projektdateien** nur teilen, wenn deine Lizenz das erlaubt. "
        "Für den LinkedIn-Post brauchst du sie nicht.",
        "**Keine Kundendaten, keine Arbeitgeber-IP, keine echten Board-Layouts** "
        "ohne Freigabe. Die Beispiele sind eigens gebaute Testgeometrien.",
        "**KI-Transparenz:** Der Artikel sagt offen, dass die KI den Code "
        "geschrieben hat. Das ist ein Qualitätsmerkmal, kein Makel.",
        "**Keine Heilversprechen:** „funktioniert“, nicht „kommerziell "
        "einsatzbereit“. Die offenen Gates gehören in den Text.",
    ])
    r.p("Die deutsche Fassung (`LinkedIn_MoM_Solver_Beitrag.txt`, "
        "`LinkedIn_MoM_Solver_Artikel.odt`) bleibt als Reserve, gehört aber "
        "nicht zu diesem Plan. Denselben Text nicht zusätzlich auf Deutsch "
        "posten – das nervt das Publikum und verwässert die Reichweite.")
    r.p("Wenn du unsicher bist, ob ein Satz zu weit geht: Der Satz, der dir "
        "selbst beim Lautlesen unangenehm ist, ist meistens der, den du "
        "streichen solltest.")


def appendix(r: Report) -> None:
    r.h1("Anhang A", "Der englische Post-Text zum Kopieren")
    r.p("Genau dieser Text gehört in den Beitrag. Zeilenumbrüche und "
        "Leerzeilen beibehalten.")
    r.code(post_text())
    r.h1("Anhang B", "Alt-Texte für die drei Bilder")
    r.table(
        "Alt-Texte in der Reihenfolge des Beitrags.",
        ["Bild", "Alt-Text"],
        [
            ["`fig_line_en.png`",
             "Insertion loss of a 25 mm microstrip line from 1 to 10 GHz; the "
             "MoM, openEMS and Sonnet curves agree within 0.08 dB."],
            ["`fig_notch_en.png`",
             "Notch filter with an 8.9 mm open stub: S21 and S11 from 1 to 10 GHz "
             "for MoM, openEMS and Sonnet; the notch is at about 5 GHz."],
            ["`fig_dipole_en.png`",
             "Input impedance of a dipole at 5 GHz versus length: resonance at "
             "0.469 lambda and 71.6 ohm in free space; on the substrate at "
             "0.285 lambda and 0.018 ohm."],
        ],
        [4.2, 12.4],
        "Alt-Texte sind kein SEO-Trick; sie sind die Beschreibung für Menschen, "
        "die die Bilder nicht sehen können.")
    r.h1("Anhang C", "Artikel-Mapping: ODT → LinkedIn")
    r.p("Diese Tabelle ist die Kopiervorlage für den Artikel. Sie sagt, was du "
        "aus der ODT übernimmst und wo es im Artikel landet.")
    r.table(
        "Artikel-Mapping.",
        ["ODT-Inhalt", "Aktion im Artikel"],
        [
            ["Title + subtitle", "In die Titel-/Untertitelfelder kopieren"],
            ["Document control", "Weglassen"],
            ["Sections 1 and 2", "Als Fließtext übernehmen"],
            ["Table 2 (project scope)", "Optional: als kurze Aufzählung oder "
                                           "Screenshot"],
            ["Section 3 + Figure 1", "Text übernehmen, `fig_geometry_en.png` "
                                           "einfügen"],
            ["Section 3.1 + Figure 2", "Text, `fig_line_en.png`, dann Table 3 "
                                            "als Screenshot"],
            ["Section 3.2 + Figure 3", "Text, `fig_notch_en.png`, dann Table 4 "
                                            "als Screenshot"],
            ["Section 3.3 + Figure 4", "Text und `fig_dipole_en.png`"],
            ["Sections 4–6", "Als Fließtext übernehmen, Schlussfrage stehen "
                               "lassen"],
            ["Appendix A", "Optional: auf 2–3 Sätze kürzen oder weglassen"],
        ],
        [6.2, 10.4],
        "Die ODT bleibt die Quelle; der LinkedIn-Artikel ist die veröffentlichte "
        "Fassung.")
    r.h1("Anhang D", "Karussell-Slides (optional)")
    r.table(
        "Die sechs Karussell-Seiten.",
        ["Seite", "Text"],
        [
            ["1", "One Prompt. Two Weeks. One EM Solver."],
            ["2", "“Build me a 2.5D planar MoM solver.” 20,426 lines of code, "
                   "623 tests, 8 gates."],
            ["3", "|S21| 1–10 GHz: MoM, openEMS and Sonnet within 0.08 dB."],
            ["4", "Notch at 4.96 / 4.90 / 5.00 GHz – all within 2%."],
            ["5", "Dipole: 0.469 λ and 71.6 Ω – against 73 Ω from the textbook."],
            ["6", "What would you build at this speed? Long version in my profile."],
        ],
        [1.4, 15.2],
        "Eine Aussage pro Seite, große Schrift, viel Weißraum.")


def main() -> None:
    r = GermanReport(
        title="LinkedIn-Publikationsleitfaden",
        author="Arbeitsdokument",
        subject="Beitrag mit drei Bildern und LinkedIn-Artikel nach 2–3 Tagen",
        header="LinkedIn-Publikationsleitfaden  ·  Dezember 2026",
        toc_title="Inhalt",
    )
    cover(r)
    r.toc()
    r.page_break()
    plan(r)
    files(r)
    post_steps(r)
    first_hour(r)
    article_steps(r)
    link_steps(r)
    carousel(r)
    timeline(r)
    checklist(r)
    legal(r)
    appendix(r)
    r.save(OUT)
    try:
        add_toc_page_numbers(r, OUT)
        r.save(OUT)
    except Exception as exc:  # LibreOffice/pypdf are optional for the ODT itself
        print(f"TOC page numbers skipped: {exc}")


if __name__ == "__main__":
    main()
