#!/usr/bin/env python3
"""render_monitor_sample.py - render the captured board faces into a real page.

    python3 tests/render_monitor_sample.py [out.html]

The markup is neither hand-written nor summarised: it is what panel_harness
collected when it ran the board's own renderMonitor over each engine-shaped face
(tests/fixtures/monitor_face_golden.json), wrapped in the real console/style.css.
A browser check becomes possible, and the owner gets an artifact to open next to
the engine page. Read-only against the suite; writes only the one output file.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
GOLD = os.path.join(REPO, "tests", "fixtures", "monitor_face_golden.json")
ORDER = ["mon-bar", "mon-speed", "mon-health", "mon", "mon-qbody", "mon-cbody",
         "mon-strip", "mon-tb", "mon-hint"]
LABEL = {"mon-bar": "state bar", "mon-speed": "run-window spans",
         "mon-health": "health verdict", "mon": "the tile wall",
         "mon-qbody": "queue card body", "mon-cbody": "parking-cache card body",
         "mon-strip": "totals line", "mon-tb": "request table",
         "mon-hint": "table note"}

EXTRA = """
body{padding:24px}
.row{display:flex;gap:26px;flex-wrap:wrap}
.col{flex:1 1 46%;min-width:430px}
.face{border:1px solid var(--line);border-radius:18px;padding:16px 18px;
  margin:0 0 22px;background:var(--card)}
.face h3{margin:0 0 14px;font-size:.72rem;letter-spacing:.22em;color:var(--dim)}
.facepart{margin:0 0 16px}
.facetag{font-size:.6rem;letter-spacing:.2em;color:var(--dim);margin:0 0 6px}
.face table{width:100%}
h1{margin:0 0 8px}
.lead{color:var(--muted);margin:0 0 22px;font-size:.86rem}
"""


def card(key, face):
    w = face.get("writes", face)
    out = []
    for eid in ORDER:
        if eid not in w or w[eid] is None:
            continue
        head = "" if not LABEL.get(eid) else (
            '<div class="facetag">' + LABEL[eid] + "</div>")
        body = w[eid]
        if eid == "mon-tb":
            body = "<table>" + body + "</table>"
        out.append('<section class="facepart">' + head + body + "</section>")
    return "".join(out)


def face_html(k, gold):
    return '<article class="face"><h3>' + k + "</h3>" + card(k, gold[k]) + "</article>"


def main():
    dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        REPO, "docs", "monitor-sample.html")
    gold = json.load(io.open(GOLD, encoding="utf-8"))
    css = io.open(os.path.join(REPO, "console", "style.css"),
                  encoding="utf-8").read()
    keys = sorted(gold)
    zh = "".join(face_html(k, gold) for k in keys if k.endswith("|zh"))
    en = "".join(face_html(k, gold) for k in keys if k.endswith("|en"))
    top = ("<!doctype html><html lang=zh><head><meta charset=utf-8>"
           "<title>strata-gw monitor board - captured faces</title><style>"
           + css + EXTRA + "</style></head><body>"
           "<h1>Monitor board: the faces the panel suite captures</h1>"
           "<p class=lead>Every block below is renderMonitor's own output over an "
           "engine-shaped payload, collected by tests/panel_harness.py and stored in "
           "tests/fixtures/monitor_face_golden.json, wrapped in console/style.css. "
           "Nothing is retyped by hand, so this page is exactly what the pins assert."
           "</p><div class=row><div class=col>" + zh + "</div><div class=col>" + en
           + "</div></div></body></html>")
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    io.open(dst, "w", encoding="utf-8").write(top)
    print("wrote %s (%d faces, %d bytes)"
          % (dst, len(keys), os.path.getsize(dst)))


if __name__ == "__main__":
    main()
