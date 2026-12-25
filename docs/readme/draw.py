#!/usr/bin/env python3
"""Draws the animated pictures of README.md: python3 docs/readme/draw.py

Plain SVG with CSS animation, because GitHub shows that without a script. Whoever switched off motion sees the finished picture.
Change a picture here and not in the .svg file.
"""
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
MARK = re.search(r' d="([^"]+)"', (HERE / "../../public/brand/carbonos-mark-dark.svg").read_text()).group(1)
BACK, CARD, LINE, INK, SOFT = "#091612", "#11231D", "#2A4A40", "#EAF3EC", "#A9C0B4"
GREEN, BLUE, AMBER, RED = "#A4E66E", "#67E8F9", "#FBBF24", "#FCA5A5"
CSS = f"""
text{{font-family:Inter,ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'Noto Sans Bengali',sans-serif;fill:{INK};font-size:17px}}
.s{{fill:{SOFT};font-size:16px}} .b{{font-weight:650}} .h{{font-size:20px;font-weight:700}} .t{{font-size:27px;font-weight:750;letter-spacing:-.4px}} .m{{font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace;font-size:15px}}
.w{{fill:none;stroke:{LINE};stroke-width:2}} .f{{fill:none;stroke-width:4;stroke-linecap:round;stroke-dasharray:.1 22;animation:f 1.5s linear infinite}}
@keyframes f{{to{{stroke-dashoffset:-44.2}}}}
.p{{animation:p 3s ease-in-out infinite}} @keyframes p{{50%{{opacity:.35}}}}
.scan{{animation:scan 5s ease-in-out infinite}} @keyframes scan{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(var(--d,190px))}}}}
.a{{animation:a 12s linear infinite both}}
@keyframes a{{0%{{opacity:.4}}4%{{opacity:1}}88%{{opacity:1}}96%,100%{{opacity:.4}}}}
.draw{{stroke-dasharray:1;stroke-dashoffset:0;animation:draw 7s ease-in-out infinite}} @keyframes draw{{0%{{stroke-dashoffset:1}}45%,90%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:1}}}}
.grow{{transform-box:fill-box;transform-origin:50% 100%;animation:grow 7s ease-in-out infinite both}} @keyframes grow{{0%{{transform:scaleY(0)}}25%,92%{{transform:scaleY(1)}}100%{{transform:scaleY(0)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.f{{stroke-dasharray:none;stroke-width:2}}}}
"""


def t(x, y, words, cls="", fill=None, anchor=None):
    return f'<text x="{x}" y="{y}"' + (f' class="{cls}"' if cls else "") + (f' style="fill:{fill}"' if fill else "") + (f' text-anchor="{anchor}"' if anchor else "") + f">{escape(words)}</text>"


def lines(x, y, rows, cls="s", step=22, **more):
    return "".join(t(x, y + i * step, r, cls, **more) for i, r in enumerate(rows))


def box(x, y, w, h, title="", rows=(), tone=LINE, fill=CARD, dash=False):
    """A card: a title and what stands under it. `dash`: exists, but is not connected or not released."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{tone}" stroke-width="1.5"' + (' stroke-dasharray="6 6"' if dash else "") + "/>"
            + (t(x + 18, y + 31, title, "h") if title else "") + lines(x + 18, y + 57, rows))


def flow(d, tone=GREEN, wait=0.0):
    """A line on which something moves in the direction in which the path is written."""
    return f'<path class="w" d="{d}"/><path class="f" d="{d}" stroke="{tone}" style="animation-delay:-{wait}s"/>'


def later(n, inner):
    return f'<g class="a" style="animation-delay:{n}s">{inner}</g>'


def state(x, y, kind):
    """The state of a part as in inference/capabilities.json, by shape and by colour."""
    return {"tested": f'<circle class="p" cx="{x}" cy="{y}" r="6" fill="{GREEN}"/>',
            "experimental": f'<circle cx="{x}" cy="{y}" r="5" fill="none" stroke="{AMBER}" stroke-width="2.5"/>',
            "demonstration": f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="{BLUE}"/>'}[kind]


def tick(x, y, tone=GREEN):
    return f'<circle cx="{x}" cy="{y}" r="13" fill="{BACK}" stroke="{tone}" stroke-width="2"/><path d="M{x - 6} {y}l4 5 8-9" fill="none" stroke="{tone}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'


def save(name, w, h, title, what, body, heading=True):
    head = (t(40, 56, title, "t") + t(40, 86, what, "s")) if heading else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title + ". " + what)}"><style>{CSS}</style>'
           f'<rect width="{w}" height="{h}" rx="16" fill="{BACK}"/>{head}{body}</svg>\n')
    (HERE / f"{name}.svg").write_text(svg)


def hero():
    b = f'<g transform="translate(60 74) scale(.62)"><path fill="{INK}" d="{MARK}"/></g>' + t(136, 124, "CarbonOS 4.0", "", None).replace("<text", '<text style="font-size:44px;font-weight:800;letter-spacing:-1.4px"')
    for i, row in enumerate(["From a utility bill", "to an emissions figure", "that someone else can check."]):
        b += t(60, 212 + i * 46, row).replace("<text", '<text style="font-size:36px;font-weight:700;letter-spacing:-.8px"')
    b += lines(60, 356, ["Built for factories in Bangladesh. English and Bangla.", "A working prototype, open about what it cannot do."], "s", 26).replace('class="s"', f'style="font-size:19px;fill:{SOFT}"')
    # the bill
    b += f'<rect x="640" y="70" width="230" height="330" rx="8" fill="{INK}"/><rect x="640" y="70" width="230" height="46" rx="8" fill="#CBD9CF"/>'
    b += t(656, 100, "বিদ্যুৎ বিল", "b", BACK)
    for i, (k, v) in enumerate([("Meter", "SIM-MAIN"), ("Period", "Jun 2026"), ("Energy", "12,480 kWh")]):
        y = 152 + i * 58
        b += t(656, y, k, "", "#4B6257") + t(656, y + 22, v, "b", BACK) + later(0.6 + i * 0.9, f'<rect x="648" y="{y - 18}" width="214" height="48" rx="5" fill="none" stroke="#2E6B3E" stroke-width="2.5"/>')
    b += "".join(f'<rect x="656" y="{330 + i * 16}" width="{180 - i * 38}" height="6" rx="3" fill="#CBD9CF"/>' for i in range(4))
    b += f'<g class="scan" style="--d:300px"><rect x="630" y="84" width="250" height="3" fill="#2E6B3E"/></g>'
    # two people, the factor, the figure
    b += flow("M880 200H930", GREEN) + flow("M1035 246V286", GREEN, .4) + flow("M1035 352V378", GREEN, .8)
    b += box(930, 70, 210, 176, "Two people") + later(3.4, tick(962, 132) + t(986, 138, "Entered")) + later(4.4, tick(962, 172) + t(986, 178, "Approved")) + t(948, 222, "never the same one", "s")
    b += box(930, 286, 210, 66) + later(5.4, t(948, 314, "× approved factor", "b") + t(948, 338, "exact decimals", "s"))
    b += later(6.4, f'<rect x="930" y="378" width="210" height="72" rx="10" fill="{GREEN}"/>' + t(948, 408, "t CO₂e, locked", "h", BACK) + t(948, 434, "opens down to the bill", "", BACK).replace('<text', '<text font-size="16"'))
    b += t(640, 438, "Illustration with invented values", "s")
    save("hero", 1200, 490, "CarbonOS 4.0", "From a utility bill to an emissions figure that someone else can check", b, heading=False)


def system():
    b = t(40, 134, "PEOPLE AND MACHINES", "m", SOFT)
    top = [(40, "Browser", ["Accounting, reports,", "planning, monitoring"], False), (330, "Phone in the field", ["Records and photos,", "also without a network"], False),
           (620, "Supplier", ["Shares single documents", "with one buyer"], False), (910, "Meter gateway", ["Simulated only.", "Real ones not released"], True)]
    for x, a, r, d in top:
        b += box(x, 150, 250, 104, a, r, AMBER if d else LINE, dash=d)
    for i, x in enumerate((165, 455, 745)):
        b += flow(f"M{x} 254V300", GREEN, i * .3)
    b += box(40, 300, 830, 84, "Web app: Next.js 16, React 19, two languages, two themes", ["Shows figures and never works out an official one. Works offline for the demonstration."])
    b += flow("M455 384V430", GREEN) + flow("M1035 254V430", AMBER, .5)
    b += f'<rect x="40" y="430" width="1120" height="262" rx="12" fill="none" stroke="{GREEN}" stroke-width="1.5"/>' + t(60, 463, "ESG service: FastAPI, Python 3.12", "h") + t(1140, 463, "the only source of ledger figures", "s", None, "end")
    engines = [("Accounting", ["Scope 1, 2 and 3", "exact decimals"]), ("Documents", ["OCR, bill profiles", "Bangla and English"]), ("Copilot", ["Answers with source", "or a refusal"]), ("Forecast", ["Ranges, unusual", "months"]),
               ("Decarbonization", ["Best measures for", "a budget"]), ("Compliance", ["GRI, IFRS S2, CBAM", "gaps, not verdicts"]), ("Earth", ["Sentinel-2, Landsat", "change over time"]), ("Meters", ["Readings, energy,", "incidents"])]
    for i, (a, r) in enumerate(engines):
        x, y = 60 + i % 4 * 273, 482 + i // 4 * 102
        b += box(x, y, 261, 92, a, r, fill=BACK) + state(x + 238, y + 25, {"Accounting": "tested", "Documents": "tested", "Meters": "demonstration"}.get(a, "experimental"))
    for i, x in enumerate((230, 600, 970)):
        b += flow(f"M{x} 692V742", GREEN, i * .4)
    b += box(40, 742, 380, 112, "PostgreSQL 16", ["Row-level security for every organization,", "append-only audit trail with a hash chain"])
    b += box(440, 742, 340, 112, "Document store", ["Original files with SHA-256,", "encrypted when a key is set"])
    b += box(800, 742, 360, 112, "Processes of their own", ["Document reader with time and memory", "limits; entrance for meter readings"])
    b += state(46, 886, "tested") + t(62, 892, "built and tested", "s") + state(206, 886, "experimental") + t(222, 892, "experimental", "s") + state(342, 886, "demonstration") + t(358, 892, "demonstration with an invented factory", "s")
    b += t(1160, 892, "No outside party has reviewed any of it.", "s", None, "end")
    save("system", 1200, 920, "How the system fits together", "Every line shows the way of the data. Official figures come from one place only.", b)


def ledger():
    steps = [("Draft", ["Value, unit, bill", "and facility"]), ("Submitted", ["Checked for gaps", "and duplicates"]), ("Approved", ["By a second person,", "never the author"]), ("Calculated", ["Decimal arithmetic,", "approved factors"]), ("Locked", ["Snapshot that", "nobody can edit"])]
    b = ""
    for i, (a, r) in enumerate(steps):
        x = 40 + i * 228
        b += box(x, 124, 208, 104, a, r, GREEN if a == "Locked" else LINE)
        if i < 4:
            b += flow(f"M{x + 208} 176H{x + 228}", GREEN, i * .2)
    b += flow("M1056 228V268H372V300", BLUE, .3) + t(714, 260, "a mistake found later creates a new version; the old one stays", "s", None, "middle")
    b += box(40, 300, 664, 128, "Every figure opens downwards")
    for i, w in enumerate(["Total", "Line", "Formula", "Factor", "Bill"]):
        x = 58 + i * 129
        b += later(i * .8, f'<rect x="{x}" y="352" width="104" height="48" rx="8" fill="{BACK}" stroke="{GREEN}" stroke-width="1.5"/>' + t(x + 52, 382, w, "b", None, "middle")) + (f'<path d="M{x + 108} 376h15m-6-6l6 6-6 6" fill="none" stroke="{SOFT}" stroke-width="2"/>' if i < 4 else "")
    b += box(724, 300, 436, 128, "Audit trail as a hash chain")
    for i, w in enumerate(["9f3a", "41c7", "b80e", "2d5b"]):
        x = 742 + i * 103
        b += later(i * .9 + .5, f'<rect x="{x}" y="352" width="80" height="48" rx="8" fill="{BACK}" stroke="{BLUE}" stroke-width="1.5"/>' + t(x + 40, 382, w, "m", None, "middle")) + (f'<path d="M{x + 83} 376h17" stroke="{BLUE}" stroke-width="2"/>' if i < 3 else "")
    save("ledger", 1200, 460, "The accounting engine", "Scope 1, 2 and 3 after the structure of the GHG Protocol. The same input always gives the same total.", b)


def ai():
    b = t(40, 136, "READING A DOCUMENT", "m", GREEN)
    row = [("Upload", ["Type, size, malware", "scan, SHA-256"]), ("Reader", ["Own process, no key,", "text layer or OCR"]), ("Bill profile", ["Fields by issuer,", "place on the page"]), ("Rules", ["Units, sums, dates;", "doubt is a flag"]), ("Two people", ["One corrects,", "another approves"])]
    for i, (a, r) in enumerate(row):
        x = 40 + i * 228
        b += box(x, 152, 208, 104, a, r, GREEN if i == 4 else LINE) + (flow(f"M{x + 208} 204H{x + 228}", GREEN, i * .25) if i < 4 else "")
    b += f'<g class="scan" style="--d:92px"><rect x="272" y="157" width="200" height="2" fill="{GREEN}"/></g>'
    b += t(40, 292, "The machine proposes and never approves. Of 605 fields on drawn test pages, no wrong value passed without a flag. Real bills: not tested yet.", "s")
    b += t(40, 350, "ANSWERING A QUESTION", "m", BLUE)
    b += box(40, 366, 252, 112, "“এই মাসে Scope 2", [], BLUE) + t(58, 423, "কেন বদলেছে?”", "h") + t(58, 455, "or the same in English", "s")
    b += flow("M292 422H332", BLUE)
    b += box(332, 366, 262, 112, "Who is asking?", ["Rights are applied", "before the search"]) + flow("M594 422H634", BLUE, .3)
    b += box(634, 366, 252, 112, "Six reading tools", ["Passages, table cells,", "stored calculations"]) + flow("M886 422H926", BLUE, .6)
    b += box(926, 366, 234, 112, "Enough evidence?", ["Year, place, edition,", "unit must match"], AMBER)
    b += flow("M1000 478V518H700V556", GREEN, .2) + flow("M1086 478V556", RED, .5) + t(850, 510, "yes", "s", GREEN, "middle") + t(1100, 522, "no", "s", RED)
    b += box(440, 556, 420, 112, "Answer with its source", ["Quoted words, number bound to a table cell,", "page, edition, link into the document"], GREEN)
    b += box(890, 556, 270, 112, "Refusal with a reason", ["In both languages, with", "a hint what would help"], RED)
    b += box(40, 556, 370, 112, "It cannot write", ["No tool changes a record. Text inside a", "document is never an instruction."])
    b += t(40, 706, "No outside language model is connected, so no document goes to an AI provider. Unsupported answers in tests: 7–12 %, above the goal of 5 %.", "s")
    b += t(40, 730, "The Copilot therefore stays marked as experimental.", "s")
    save("ai", 1200, 760, "The AI design: propose, prove or refuse", "Two paths, one rule. A machine may suggest; evidence and people decide.", b)


def engines():
    b, W, H = "", 363, 252
    def tile(i, title, sub, chart, words, kind):
        x, y = 40 + i % 3 * (W + 15), 116 + i // 3 * (H + 16)
        return (box(x, y, W, H, title) + t(x + 18, y + 56, sub, "s") + f'<g transform="translate({x + 18} {y + 74})">{chart}</g>'
                + state(x + 24, y + H - 23, kind) + t(x + 38, y + H - 17, words, "s"))
    floor = f'<path d="M0 118H327" stroke="{LINE}" stroke-width="1.5"/>'
    forecast = (floor + f'<path d="M200 62L327 26V104L200 66z" fill="{BLUE}" opacity=".18" class="p"/><path d="M0 84L25 62 50 74 75 44 100 58 125 38 150 66 175 50 200 64" fill="none" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
                f'<path pathLength="1" class="draw" d="M200 64L232 50 264 70 296 44 327 62" fill="none" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round"/>')
    cost, x = "", 0
    for k, (w, h) in enumerate([(52, -34), (38, -22), (60, -10), (44, 14), (50, 26), (34, 42), (49, 58)]):
        cost += f'<rect x="{x}" y="{min(66, 66 - h)}" width="{w - 3}" height="{abs(h)}" fill="{GREEN if h < 0 else SOFT}" class="p" style="animation-delay:-{k * .4}s"/>'
        x += w
    cost += f'<path d="M0 66H327" stroke="{INK}" stroke-width="1.5"/>'
    gaps = "".join((f'<rect x="{k % 12 * 27.4}" y="{k // 12 * 30}" width="23" height="24" rx="4" fill="{[GREEN, GREEN, AMBER, GREEN, LINE][(k * 7 + k // 12) % 5]}"' + (f' class="p" style="animation-delay:-{k * .23:.2f}s"' if (k * 7 + k // 12) % 5 == 2 else "") + "/>") for k in range(48))
    greens = ["#1F4D32", "#2E6B3E", "#3F8A50", "#5BAA63"]
    earth = "".join(f'<rect x="{k % 15 * 21.8:.1f}" y="{k // 15 * 20}" width="21" height="19" fill="{greens[(k * 5 + k // 15 * 3) % 4]}"/>' + (f'<rect x="{k % 15 * 21.8:.1f}" y="{k // 15 * 20}" width="21" height="19" fill="{AMBER}" class="p" style="animation-delay:-{k % 4 * .5}s"/>' if k in (38, 39, 53, 54, 55, 69) else "") for k in range(90))
    earth += f'<g fill="{BACK}"><rect x="239.8" y="0" width="43" height="39"/></g>' + t(261, 24, "cloud", "s", None, "middle").replace('class="s"', f'style="font-size:13px;fill:{SOFT}"')
    load = floor + f'<path pathLength="1" class="draw" d="M0 104H36V34H92V104H128V32H184V104H206" fill="none" stroke="{GREEN}" stroke-width="3"/><path d="M262 104H280V36H327" fill="none" stroke="{GREEN}" stroke-width="3"/>'
    load += "".join(f'<path d="M{206 + k * 9} 118l{min(56 - k * 9, 56)} -{min(56 - k * 9, 56) * 1.6:.0f}" stroke="{SOFT}" stroke-width="1.2" opacity=".7"/>' for k in range(6)) + f'<rect x="206" y="20" width="56" height="98" fill="none" stroke="{SOFT}" stroke-dasharray="3 4"/>'
    chain = ""
    for k, (a, w) in enumerate([("Buyer asks", 0), ("Supplier answers", 1), ("One document shared", 2)]):
        chain += later(k * 1.4, f'<rect x="{k * 24}" y="{k * 42}" width="{278}" height="34" rx="8" fill="{BACK}" stroke="{[BLUE, GREEN, AMBER][k]}" stroke-width="1.5"/>' + t(k * 24 + 16, k * 42 + 23, a))
    b += tile(0, "Forecast", "Coming months with an 80 % range", forecast, "Experimental, tested on public data", "experimental")
    b += tile(1, "Decarbonization Studio", "Exact best choice for a budget", cost, "Experimental; example costs are invented", "experimental")
    b += tile(2, "Compliance", "What is there, open or missing", gaps, "Experimental; lists gaps, gives no verdict", "experimental")
    b += tile(3, "Earth Observatory", "Real satellite images, change marked", earth, "Experimental; shows no tonnes, no credits", "experimental")
    b += tile(4, "Industrial Monitoring", "A gap stays a gap and is never zero", load, "Demonstration; no real meter", "demonstration")
    b += tile(5, "Supplier network", "Single documents, one buyer, revocable", chain, "Experimental; no real supplier yet", "experimental")
    save("engines", 1200, 668, "Six engines on one ledger", "None of them can change an approved record or a locked report. The little charts are drawings, not data.", b)


def security():
    gates = [("Sign-in", ["Who is it?"]), ("Membership", ["Organization,", "facilities"]), ("Role", ["May this role", "do this?"]), ("Second person", ["Not the one", "who prepared it"]), ("Database", ["Row-level", "security"]), ("Audit trail", ["Written once,", "chained"])]
    b = f'<path class="w" d="M20 196H1180"/><path class="f" d="M20 196H1180" stroke="{GREEN}"/>'
    for i, (a, r) in enumerate(gates):
        x = 40 + i * 190
        b += box(x, 128, 170, 136, a, r, GREEN) + f'<circle class="p" cx="{x + 150}" cy="246" r="5" fill="{GREEN}" style="animation-delay:-{i * .4}s"/>'
    b += "".join(f'<path d="M{125 + i * 190} 264v34" stroke="{RED}" stroke-width="2" stroke-dasharray="3 5"/>' for i in range(5)) + t(40, 326, "Whatever fails at a gate ends there. The organization always comes from the sign-in and never from the request.", "s")
    b += t(40, 350, "The database checks once more by itself, so a forgotten filter in the program shows nothing of another organization or facility.", "s")
    save("security", 1200, 380, "Six locks between a request and a record", "Tested by trying every route of the service as a stranger. No outside penetration test has been done.", b)


def monitoring():
    row = [("Gateway", ["Simulated. The example", "speaks HTTPS only"], AMBER), ("Entrance", ["Stored once, even if", "sent twice"], LINE), ("Readings", ["Kept as they came,", "never edited"], LINE), ("Quality", ["Impossible, stuck,", "late, missing"], LINE), ("Energy", ["Counters, balances,", "peaks, bills"], GREEN)]
    b = ""
    for i, (a, r, tone) in enumerate(row):
        x = 40 + i * 228
        b += box(x, 122, 208, 104, a, r, tone, dash=i == 0) + (flow(f"M{x + 208} 174H{x + 228}", AMBER if i == 0 else GREEN, i * .2) if i < 4 else "")
    b += flow("M828 226V286", AMBER, .4) + box(724, 286, 208, 104, "Fixed rules", ["Each tested against", "planted faults"]) + flow("M724 338H704", AMBER, .1)
    b += box(496, 286, 208, 104, "Incident", ["A question, not", "proof of a defect"], AMBER) + flow("M496 338H476", GREEN, .5)
    b += box(268, 286, 208, 104, "Two people", ["Who set up a meter", "cannot close it"], GREEN)
    b += box(40, 286, 208, 104, "Never", ["No machine is", "switched from here"], RED)
    b += f'<path d="M1056 226V286" stroke="{RED}" stroke-width="2" stroke-dasharray="3 6"/><path d="M1044 248l24 16m0-16l-24 16" stroke="{RED}" stroke-width="3" stroke-linecap="round"/>' + box(952, 286, 208, 104, "Ledger", ["Closed to simulated", "readings"], RED)
    b += box(724, 450, 208, 104, "Timer", ["Looks every few", "minutes, if switched on"], GREEN) + flow("M828 450V390", GREEN, .3)
    b += flow("M600 390V450", AMBER, .6) + box(496, 450, 208, 104, "Notice", ["A file on this computer,", "no message leaves it"], AMBER)
    b += box(40, 450, 436, 104, "Kept, copied, checked", ["Old readings are copied into files that can be checked.", "Nothing is deleted. Two people set the time"], LINE)
    save("monitoring", 1200, 584, "From a meter to a decision", "Software and an invented factory. No real device is connected.", b)


if __name__ == "__main__":
    for draw in (hero, system, ledger, ai, engines, security, monitoring):
        draw()
        print(draw.__name__)
