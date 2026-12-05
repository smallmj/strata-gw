#!/usr/bin/env python3
"""capture_stage_face.py - capture one historical board stage with its OWN era of
compared ids, so a chain of goldens stays honest about which elements existed.

    python3 tests/capture_stage_face.py tests/fixtures/stage_era.json \\
        mon,mon-strip,mon-tb,mon-hint /path/to/app.js

Why this exists: the era list in monitor_faces.COMPARED grows when a slice adds an
element; replaying an older app.js through today's list records a hole where the
older board never wrote that id, and a chain comparison would then blame the
wrong slice. Each stage is captured with the ids its own code actually wrote.
Reads only; writes just the one output file.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import panel_harness as ph          # noqa: E402
import monitor_faces as mf          # noqa: E402

REPO = os.path.dirname(HERE)


def main():
    dst, era, app = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
    js = ph.load(app)
    out = {}
    for fid in sorted(mf.FACES):
        for lang in ("zh", "en"):
            blob, err = ph.board_face(js, mf.FACES[fid], lang)
            if blob is None:
                raise SystemExit("board run failed for %s/%s: %s" % (fid, lang, err))
            writes = blob["writes"]
            missing = [k for k in era if k not in writes]
            if missing:
                raise SystemExit("board wrote no markup for %s in %s/%s"
                                 % (",".join(missing), fid, lang))
            out[fid + "|" + lang] = {k: writes[k] for k in era}
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote %s (%d faces, era=%s)"
          % (os.path.relpath(dst, REPO), len(out), ",".join(era)))


if __name__ == "__main__":
    main()
