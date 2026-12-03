#!/usr/bin/env python3
"""capture_monitor_face.py - (re)generate tests/fixtures/monitor_face_golden.json.

    python3 tests/capture_monitor_face.py [path/to/app.js] [out.json]

Why the golden exists: it was captured from the PRE-refactor app.js - panel_harness
runs renderMonitor over a fake DOM and collects the markup the board wrote for
every id in monitor_faces.COMPARED. After the panel extraction the P1 pins replay
the same faces on the same harness and demand a byte-identical result: that is the
proof the page output did not change, not a pair of eyes. When a later slice
intentionally changes the face, the new golden lands in the same commit (spec
story 32: the tripwire moves with the face it guards).

Reads only; touches nothing but the output file.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import panel_harness as ph          # noqa: E402
import monitor_faces as mf          # noqa: E402

REPO = os.path.dirname(HERE)


def capture(app_path):
    js = ph.load(app_path)
    out = {}
    for fid in sorted(mf.FACES):
        for lang in ("zh", "en"):
            blob, err = ph.board_face(js, mf.FACES[fid], lang)
            if blob is None:
                raise SystemExit("board run failed for %s/%s: %s" % (fid, lang, err))
            writes = blob["writes"]
            allow = "--allow-absent" in sys.argv
            missing = [k for k in mf.COMPARED if k not in writes and not allow]
            if allow and missing:
                print("note: %s not written by this app.js (recorded absent)"
                      % ",".join(missing))
            if missing:
                raise SystemExit("board wrote no markup for %s in %s/%s"
                                 % (",".join(missing), fid, lang))
            out[fid + "|" + lang] = {k: writes[k] for k in mf.COMPARED if k in writes}
    return out


def main():
    app = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "console", "app.js")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        REPO, "tests", "fixtures", "monitor_face_golden.json")
    data = capture(app)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote %s (%d faces, %d bytes)"
          % (os.path.relpath(dst, REPO), len(data), os.path.getsize(dst)))


if __name__ == "__main__":
    main()
