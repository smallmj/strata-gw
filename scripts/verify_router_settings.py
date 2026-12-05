#!/usr/bin/env python3
"""verify_router_settings.py - the Q1 field probe for /router/settings and
/router/config THROUGH the gateway.

Strata's /settings (POST) and /config (GET/POST) run _own_page: a JSON content
type AND no foreign Origin. The gateway forwards with no Origin (it is not a
browser) and now guarantees a JSON type - this script proves the chain end to
end against a live backend instead of trusting the reasoning.

Run against a LIVE gateway (the one serving real engines). Read-only by default:
GET /config and GET /settings only. --post-settings additionally sets the shared
Chat defaults to their CURRENT value (a no-op write that still exercises the POST
path) - never run it against a backend you do not mean to touch.

    python3 scripts/verify_router_settings.py --port 18075 --model <name>
    python3 scripts/verify_router_settings.py --port 18075 --model <name> --post-settings

Exit 0 = every probe answered as expected; exit 1 = a real mismatch (prints why).
"""
import argparse
import json
import sys
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError

# never let a system proxy hijack loopback
OPENER = urlrequest.build_opener(urlrequest.ProxyHandler({}))


def call(base, method, path, body=None, key=None, timeout=10):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = json.dumps(body).encode() if body is not None else (b"{}" if method == "POST" else None)
    req = urlrequest.Request(base + path, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as r:
            return r.code, r.read().decode("utf-8", "replace")
    except HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except (URLError, OSError) as e:
        return 0, f"unreachable: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=18075)
    ap.add_argument("--model", required=True, help="a backend name the gateway knows")
    ap.add_argument("--key", default="", help="gateway api key, if the console needs one")
    ap.add_argument("--post-settings", action="store_true",
                    help="exercise POST /router/settings with the CURRENT defaults (a no-op write)")
    a = ap.parse_args()
    base = f"http://127.0.0.1:{a.port}"
    qs = f"?model={a.model}"
    fails = []

    def expect(label, got, want, detail=""):
        good = got == want
        print(("PASS " if good else "FAIL ") + f"{label}: got {got}, want {want}"
              + (f"  [{detail[:180]}]" if detail else ""))
        if not good:
            fails.append(label)

    code, body = call(base, "GET", "/router/config" + qs, key=a.key)
    expect("GET /router/config reaches the engine (not 415/403)", code, 200, body)

    code, body = call(base, "GET", "/router/settings" + qs, key=a.key)
    expect("GET /router/settings reaches the engine", code, 200, body)

    if a.post_settings:
        try:
            cur = json.loads(body).get("defaults")
        except ValueError:
            cur = None
        # a no-op write: set the shared defaults to exactly what they already are
        code, body2 = call(base, "POST", "/router/settings" + qs,
                           body={"defaults": cur or {}}, key=a.key)
        expect("POST /router/settings accepted (JSON type + no foreign Origin)",
               code, 200, body2)
    else:
        print("SKIP POST /router/settings (pass --post-settings to exercise the write path)")

    print("=" * 60)
    if fails:
        print(f"{len(fails)} probe(s) failed: {', '.join(fails)}")
        return 1
    print("ALL PASS - the gateway<->engine control chain is intact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
