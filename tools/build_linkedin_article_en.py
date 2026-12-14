"""Build the English LinkedIn long-read as an ODT.

    python tools/build_linkedin_article_en.py

The measured numbers and English figures live in ``examples/linkedin/``
(``fig_*_en.png``).  The ODT writer is ``tools/odt_builder.py``.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from odt_builder import Report  # noqa: E402
from build_linkedin_article import add_toc_page_numbers  # noqa: E402

EX = os.path.join(ROOT, "examples", "linkedin")
OUT = os.path.join(ROOT, "docs", "LinkedIn_MoM_Solver_Article_EN.odt")


def fig(name: str) -> str:
    return os.path.join(EX, name)


def cover(r: Report) -> None:
    r.p("One Prompt, Two Weeks, One EM Solver", "Title")
    r.p("How an AI built a 2.5D MoM solver for PCBs – and what the measurements "
        "against Sonnet and openEMS show", "Subtitle")
    r.p("", "Rule")
    r.p("Experience report  ·  December 2026", "CoverMeta")
    r.p("Every example was computed with the solver described here and checked "
        "against two independent references.", "CoverMeta")
    r.p("", "CoverMeta")
    r.p("623 tests  ·  71 test modules  ·  14 architecture decisions  ·  "
        "8 acceptance gates", "CoverMeta")
    r.p("", "Rule")
    r.p("This is not an advertisement for AI. It is an attempt to test a claim: "
        "that an AI can now do a piece of real engineering work – not just a "
        "demo, but a tool with tests, limits and an honest error log.", "Lead")
    r.start_main()


def control(r: Report) -> None:
    r.h1("", "Document control")
    r.table(
        "Document control.",
        ["Field", "Value"],
        [
            ["Title", "One Prompt, Two Weeks, One EM Solver"],
            ["Purpose", "LinkedIn long-read for the project “2.5D planar MoM solver”"],
            ["Examples", "Microstrip line, open stub (notch filter), dipole"],
            ["References", "Sonnet 17.56 (commercial planar MoM), openEMS 0.0.36 "
                            "(FDTD), analytical formulas"],
            ["Measured data", "`examples/linkedin/` (raw data, scripts, figures)"],
            ["Status", "December 2026"],
            ["Audience", "RF/SI engineers, developers, and anyone who wants to know "
                          "what AI can do in a real project"],
        ],
        [3.4, 13.2],
        "Every number in this text is a measurement from the repository; the raw "
        "data sits next to the examples.")
    r.toc()
    r.page_break()


def intro(r: Report) -> None:
    r.h1("1", "The trigger")
    r.p("A few days ago I wondered how one could really challenge today's AI "
        "systems. Since I spend a lot of time with EM simulation, professionally "
        "and privately, I thought a 2.5D planar MoM solver would be a hard nut "
        "to crack.")
    r.p("My programming skills are nowhere near enough to build something like "
        "that myself. I also had to acquire the necessary physics background the "
        "hard way. So I cast a line and wrote a prompt:")
    r.p("**“Build me a 2.5D planar MoM solver.”**")
    r.p("Nothing more, nothing less.")
    r.p("Then I watched for two weeks as the AI found its way to a finished "
        "result. With tests, simulations, verifications, questions, design gates "
        "and rules it imposed on itself. At the end there was a working solver "
        "with its own GUI that actually produces usable results.")
    r.p("It is fascinating to watch how the AI builds a complex development plan "
        "and installs control mechanisms to keep the work from going in the wrong "
        "direction too early – possibly even at the risk of producing inaccurate "
        "results.")
    r.p("At the beginning I asked the AI for a schedule. It listed in detail how "
        "long each milestone would take. Surprisingly, it is extremely imprecise "
        "when estimating its own capability and apparently underestimates itself "
        "massively. Tasks it had estimated at several days were often done in a "
        "few minutes.")
    r.p("In classical development, a project like this would probably have taken "
        "at least 6–12 person-months, if not more. After one week there was "
        "already a first usable version. Everything after that was essentially "
        "improvement and optimisation of the MoM core.")
    r.p("The AI's dialogues – or rather, its monologues – during implementation "
        "were extremely readable. I learned a lot about developing such a solver "
        "and the physics behind it. At times I really felt I was sitting in a "
        "lecture on applied RF engineering.")


def what_was_built(r: Report) -> None:
    r.h1("2", "What emerged in two weeks")
    r.p("The result is not a toy. It is a frequency-domain MoM solver for the "
        "class of PCB structures that determine signal integrity between roughly "
        "1 and 40 GHz: microstrip and stripline lines, vias, pads and the layer "
        "transitions between them. The solver is deliberately 2.5D: metal is a "
        "set of zero-thickness sheets and vertical cylinders; the dielectric "
        "stack is laterally infinite and homogeneous within each layer. That is "
        "a narrower model than a full 3D mesh – and exactly the right one for "
        "PCBs.")
    r.p("The work was organised as eight successive acceptance gates: a phase is "
        "done when its gate passes, not when the code runs. Gates 0–3 pass; the "
        "later gates are partly open. That sounds like a step backwards, but it "
        "is the reason I trust the results at all: the open points are recorded "
        "with measurement and reason in the repository instead of being talked "
        "away.")
    r.p("The scope, as of December 2026:")
    r.table(
        "Project scope (repository, 5 December 2026).",
        ["Item", "Value"],
        [
            ["Source code", "20,426 lines of Python in `src/mom2d/`"],
            ["Tests", "9,196 lines in 71 test modules"],
            ["Test run", "623 tests, last green in 22.6 min (1,358 s)"],
            ["Architecture decisions", "14 ADRs (FFT, via towers, job format, …)"],
            ["Acceptance gates", "8 (gates 0–7), each with a measured value and threshold"],
            ["Surface", "Desktop GUI, Gerber import, Touchstone, STL/STEP export"],
        ],
        [4.6, 12.0],
        "Source: `docs/changelog.md`, `validation/acceptance.md`, `docs/adr/`.")
    r.p("What is remarkable is not the line count but the way the work was done. "
        "The AI did not just produce code that “sort of runs”. It wrote tests, "
        "constructed counter-examples, repeated measurements and retracted claims "
        "when a measurement contradicted them. The repository contains a whole "
        "chapter of retracted statements – each with the measurement that killed "
        "it. For me, that is the difference between a demo and a tool.")
    r.note("The sober numbers",
           "Two weeks, one prompt, 20,426 lines of source code, 9,196 lines of "
           "tests, 623 green tests, 14 architecture decisions and eight gates. "
           "That is not proof that AI replaces engineering work – but it is a "
           "solid data point for how far it gets in a clearly bounded project.")


def example_intro(r: Report) -> None:
    r.h1("3", "Three examples you can reproduce")
    r.p("To go beyond impressions, I built three simple examples and put them "
        "against independent references. All three are deliberately small: a "
        "line, a filter, a dipole. These are the litmus tests, because the "
        "expected behaviour follows from transmission-line theory or a textbook.")
    r.figure(
        fig("fig_geometry_en.png"),
        "The layout used in the examples: a 25 mm microstrip line (0.5 mm wide) "
        "on 0.254 mm RO4350B, with an 8.9 mm open stub. The stub acts as a "
        "quarter-wave resonator and produces a notch at about 5 GHz. The "
        "cross-section is not to scale in thickness.",
        width_cm=15.2)


def example_line(r: Report) -> None:
    r.h2("3.1", "The line: MoM against FDTD and a commercial MoM")
    r.p("The first structure is a 25 mm microstrip line: 0.5 mm wide on 0.254 mm "
        "RO4350B (εr = 3.66), open above, copper below. I computed the same "
        "trace geometry with three tools:")
    r.bullets([
        "**this solver** – planar MoM, 0.5 mm grid, 31 unknowns, FFT-accelerated "
        "matrix",
        "**openEMS 0.0.36** – finite-difference time-domain (FDTD), 241,110 FDTD "
        "cells, PML boundaries",
        "**Sonnet 17.56** – commercial planar MoM, 0.05 mm cells, box ports",
    ])
    r.p("Insertion loss |S21| is plotted over 1–10 GHz in Figure 2. The three "
        "curves lie so close together that they are almost indistinguishable. "
        "The ripple is not numerical error: the line is about 55 Ω, not exactly "
        "the 50 Ω of the ports, and the reflections at the ends produce the "
        "periodic ripple. That is exactly what one expects.")
    r.figure(
        fig("fig_line_en.png"),
        "Insertion loss of the 25 mm line. The three tools agree over 1–10 GHz "
        "to better than 0.08 dB. The ripple comes from the mismatch of the "
        "roughly 55 Ω line to 50 Ω, not from the solver.",
        width_cm=15.2)
    r.table(
        "Insertion loss |S21| at selected frequencies.",
        ["f / GHz", "MoM (this solver)", "openEMS", "Sonnet"],
        [
            ["1", "−0.03 dB", "−0.01 dB", "−0.02 dB"],
            ["2", "−0.06 dB", "−0.01 dB", "−0.03 dB"],
            ["5", "−0.04 dB", "−0.04 dB", "−0.03 dB"],
            ["10", "−0.08 dB", "−0.08 dB", "−0.01 dB"],
        ],
        [2.2, 5.2, 4.2, 4.2],
        "Raw data: `examples/linkedin/data/`; the curves are shown in Figure 2. "
        "The maximum deviation over the whole band is less than 0.08 dB.")
    r.p("The result can also be read differently: the line is so short that the "
        "insertion loss is almost zero. The real test is in the phase and the "
        "impedance. For phase, however, one would need the same reference "
        "planes; openEMS and Sonnet define their ports differently. That is why "
        "I deliberately compare only the magnitude here and show the impedance "
        "separately – with the explicit caveat that the 0.5 mm grid, one cell "
        "across the trace, cannot resolve the transverse current distribution.")
    r.p("The impedance from a separate matching run on the same cross-section "
        "(15 mm) is **56.97 Ω** at 1 GHz; Sonnet reads **54.66 Ω**, the "
        "Hammerstad formula **53.62 Ω**. The 4–6% deviation is the price of the "
        "coarse grid; it is documented as an open point in the repository and "
        "not calibrated away. For the magnitude comparison of insertion loss it "
        "is uncritical; for an impedance statement it would be.")


def example_notch(r: Report) -> None:
    r.h2("3.2", "The notch filter: a real resonance")
    r.p("The second structure is the same line with an 8.9 mm open stub. Near "
        "its quarter wavelength, an open stub behaves like a short and the line "
        "blocks. At 5 GHz the quarter wavelength in RO4350B is about 8.9 mm – "
        "the geometry is deliberately designed for a notch at 5 GHz.")
    r.p("Figure 3 shows |S21| and |S11| for all three tools. For |S21|, the "
        "curves lie within about 0.6 dB up to 4 GHz. |S11| is only qualitatively "
        "comparable because the reference planes differ. The notch is at "
        "**4.96 GHz** (MoM), **4.90 GHz** (openEMS) and **5.00 GHz** (Sonnet) – "
        "all three within 2%. The depth of the notch, however, differs "
        "significantly: −31 dB, −24 dB and −78 dB. That is not a contradiction "
        "but a question of resolution: an ideal, lossless notch goes to −∞ dB; "
        "how deep one actually sees it depends on how finely the stub and the "
        "feed are meshed. Sonnet uses 0.05 mm cells; the MoM here uses 0.5 mm "
        "cells.")
    r.figure(
        fig("fig_notch_en.png"),
        "Notch filter with an 8.9 mm open stub. Left: |S21|; right: |S11|. The "
        "notch frequency agrees between the tools to about 2%; the depth of the "
        "notch is a function of meshing and therefore not directly comparable.",
        width_cm=15.4)
    r.table(
        "Notch filter: |S21| at selected frequencies and the notch minimum.",
        ["f / GHz", "MoM", "openEMS", "Sonnet"],
        [
            ["3", "−1.73 dB", "−1.69 dB", "−1.72 dB"],
            ["4", "−6.29 dB", "−5.81 dB", "−5.77 dB"],
            ["5", "−30.9 dB", "−23.9 dB", "−78.5 dB"],
            ["6", "−4.62 dB", "−4.40 dB", "−4.90 dB"],
            ["7", "−1.39 dB", "−1.62 dB", "−1.54 dB"],
        ],
        [2.2, 4.6, 4.6, 4.4],
        "Notch minima from a fine interpolation: 4.956 GHz / −35.4 dB (MoM), "
        "4.900 GHz / −52.7 dB (openEMS), 4.9998 GHz / −80.4 dB (Sonnet). Raw "
        "data and scripts: `examples/linkedin/`.")
    r.p("For me this is the most convincing of the three comparisons. A resonance "
        "is a sensitive test: if the wavelength, the effective permittivity or "
        "the boundary conditions were wrong, the notch would move immediately. "
        "It moves by only 0.9% against Sonnet – in a prototype that is two weeks "
        "old.")


def example_dipole(r: Report) -> None:
    r.h2("3.3", "The dipole: the old LinkedIn joke")
    r.p("I still remember how we joked on LinkedIn a year ago that an AI cannot "
        "even get a dipole right, or that it already fails on a simple PCB "
        "antenna. That has changed fundamentally – and the dipole is the most "
        "direct way to check it.")
    r.p("A thin half-wave dipole in free space must resonate at about 0.47 λ and "
        "show a radiation resistance of around 73 Ω. Figure 4 shows the input "
        "impedance versus dipole length at 5 GHz, once in free space and once on "
        "0.254 mm RO4350B above a ground plane.")
    r.figure(
        fig("fig_dipole_en.png"),
        "Dipole at 5 GHz, 1 mm cells. Left: real part; right: imaginary part of "
        "the input impedance. In free space the resonance is at 0.469 λ with "
        "R = 71.6 Ω; on the substrate it shortens to 0.285 λ and R collapses to "
        "0.018 Ω because the image of the antenna is only 0.254 mm away.",
        width_cm=15.2)
    r.p("The free-space resonance is at **0.469 λ** and **R = 71.6 Ω** – against "
        "73 Ω from the textbook, within 2%. On the substrate the dipole shortens "
        "to **0.285 λ**, and the radiation resistance falls to **0.018 Ω**. At "
        "first that is surprising, but it is physically correct: the antenna is "
        "only 0.254 mm above the ground plane, which is λ/236 at 5 GHz. The "
        "image currents almost cancel the radiation. That is exactly the order "
        "of magnitude predicted by image theory.")
    r.p("The dipole is not a PCB antenna design and does not replace a "
        "measurement. It is a sanity check for the radiation path: the solver "
        "must evaluate the Sommerfeld integrals with the branch cut, otherwise "
        "no finite radiation would come out. The fact that resonance and "
        "radiation resistance are right at the same time is a good sign.")


def interpretation(r: Report) -> None:
    r.h1("4", "What the numbers mean – and what they don't")
    r.p("The examples show that the solver produces usable S-parameters within "
        "its narrow validity range. They do not show that it replaces a "
        "commercial solver. After two weeks, that would be an dishonest claim.")
    r.p("What I consider solid:")
    r.bullets([
        "The insertion loss of a simple line agrees with two independent methods "
        "to better than 0.1 dB.",
        "The notch frequency of an open stub agrees to about 1–2% – that is the "
        "most sensitive test of effective permittivity and boundary conditions.",
        "The dipole reproduces two textbook values, 0.469 λ and 71.6 Ω, that "
        "have nothing to do with the solution path.",
    ])
    r.p("What I explicitly do not claim:")
    r.bullets([
        "No statement about production readiness, convergence for arbitrary "
        "multilayer structures, or lossy materials.",
        "No statement about absolute impedance accuracy: the 0.5 mm grid is one "
        "cell across the trace, so the transverse current distribution is not "
        "resolved.",
        "No statement about via transitions, antenna arrays or full boards – "
        "that is what the open gates in the repository are for.",
    ])
    r.p("The real point is therefore not “the AI built a perfect solver”. The "
        "point is that it built a solver that knows its own limits, writes them "
        "down and keeps working on them. That is what separates engineering from "
        "a demo.")


def how_ai_worked(r: Report) -> None:
    r.h1("5", "What the AI did well – and where it was wrong")
    r.p("The most striking observation was not speed but the way it worked. The "
        "AI gave itself rules: every phase needs an acceptance gate; every claim "
        "needs a measurement; every measurement needs a script that reproduces "
        "it. When a measurement contradicted an earlier claim, it did not talk "
        "the measurement away – it retracted the claim and documented the "
        "process.")
    r.p("One example I found particularly instructive: the first version of the "
        "solver claimed that the impedance of a microstrip line agreed with the "
        "Hammerstad formula to 1.2%. Later it turned out that the number depended "
        "on a particular boundary condition and that the transverse current "
        "distribution was not free at all on the coarse grid. The AI did not "
        "leave the claim standing; it repeated the measurement, explained the "
        "deviation and recorded the open point in the report. For me, that was "
        "the moment I began to trust the project.")
    r.p("Of course the AI made mistakes too. It underestimated schedules, "
        "sometimes worked for a long time on a wrong assumption and occasionally "
        "implemented an analytical reference incorrectly – then noticed that the "
        "reference, not the solver, was wrong. That is not surprising. What is "
        "surprising is how systematically it went about it.")
    r.p("And then there is the matter of schedules. The AI estimated several days "
        "for tasks it finished in a few minutes. It does not just underestimate "
        "itself a little; it does so systematically. Perhaps that is a good "
        "sign: whoever considers their own work harder than it is plans more "
        "carefully.")


def meaning(r: Report) -> None:
    r.h1("6", "What this means for us")
    r.p("On the one hand I am fascinated by the capability of these systems; on "
        "the other hand it is genuinely frightening to see how simple some things "
        "suddenly become and how many hurdles disappear that used to require "
        "asking experts or assembling a whole team.")
    r.p("Of course an AI will not simply develop a PCB antenna, build a "
        "measurement setup, measure it and optimise the design until it is "
        "production-ready. Not yet. But the individual development steps can now "
        "be accelerated enormously by AI.")
    r.p("One thing is clear to me: the world of work will change under this "
        "pressure. That brings risks, but it also opens enormous possibilities "
        "that were hardly imaginable before.")
    r.p("For me personally, one of these possibilities is particularly exciting: "
        "I can now turn ideas I have carried in my head for a long time into "
        "working software tools within a relatively short time. The hurdle of "
        "first spending years acquiring solid software skills before one can "
        "realise an idea is becoming much smaller. The generated code often "
        "works surprisingly well and can be developed into a stable tool with "
        "manageable effort.")
    r.p("That means: anyone with a good idea increasingly gets the chance to "
        "realise it themselves. And I believe that will open doors we do not "
        "even know exist today.")
    r.p("And that is exactly where I see our decisive advantage over AI: **we "
        "humans have ideas.** We are curious, develop our own visions, question "
        "things and sometimes arrive at completely new approaches simply because "
        "we can imagine something that does not yet exist.")
    r.p("An AI can take up these ideas, develop them further and implement them "
        "with an impressive speed. But the original creative impulse, the "
        "curiosity and the desire to try something new come from us. At least "
        "today I still see that as an essential difference.")
    r.p("Perhaps we should therefore think less about whether AI will replace us "
        "and more about what we can do with these new possibilities.")
    r.note("The question that remains",
           "What do you think? Is human creativity and imagination really our "
           "decisive advantage over AI – or will that difference disappear too?")


def appendix(r: Report) -> None:
    r.h1("Appendix A", "How the examples are built")
    r.p("All examples live in the project under `examples/linkedin/`. The raw "
        "data are CSV, Touchstone and Sonnet log files; the figures are produced "
        "by `compare.py`, `dipole.py` and `make_geometry.py`. The key steps:")
    r.code("""# 1. MoM: 25 mm line and notch filter
cd examples/linkedin
python -m mom2d.cli run msl_25mm.json  -o data/mom_line.s2p
python -m mom2d.cli run stub_notch.json -o data/mom_notch.s2p

# 2. openEMS: same geometry, headless (Octave)
octave-cli --no-gui --eval "run('openems/line_headless.m')"

# 3. Sonnet: run the project files with em.exe
em.exe sonnet/line25.son
em.exe sonnet/notch.son""")
    r.p("The figures and the comparison are then produced with "
        "`examples/linkedin/compare.py`, `dipole.py` and `make_geometry.py`. "
        "Use `LINKEDIN_LANG=en` to generate the English figure variants.")
    r.p("The Sonnet and openEMS runs were made on the same Windows machine "
        "(32 GB RAM, 16 logical processors). Sonnet is version 17.56, openEMS "
        "0.0.36 with Octave 4.2.2. The MoM runs use project Python 3.11.5.")
    r.table(
        "Runtime of the examples (rough orientation, not a benchmark claim).",
        ["Run", "Model", "Time"],
        [
            ["MoM, 25 mm line", "31 unknowns, 19 frequencies", "13.2 s"],
            ["openEMS, 25 mm line", "241,110 FDTD cells, 1–10 GHz", "25 s"],
            ["Sonnet, 25 mm line", "0.05 mm cells, 19 frequencies", "about 2 s"],
            ["MoM, dipole", "11 lengths, 2 environments", "33 s"],
        ],
        [5.4, 7.2, 3.0],
        "The numbers are not comparable in a benchmark sense: different meshes, "
        "different methods, different hardware utilisation. They only show that "
        "the examples run on a laptop.")
    r.p("Anyone who wants to reproduce the examples will find the job files, the "
        "Sonnet projects, the openEMS scripts and the raw data in the repository. "
        "Sonnet and openEMS are trademarks of their respective owners; the "
        "mention is a reference, not an endorsement or certification.")


def main() -> None:
    r = Report(
        title="One Prompt, Two Weeks, One EM Solver",
        author="LinkedIn long-read",
        subject="2.5D planar MoM solver for PCBs – experience report with "
                "measurements against Sonnet and openEMS",
        header="One Prompt, Two Weeks, One EM Solver  ·  December 2026",
        toc_title="Contents",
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
