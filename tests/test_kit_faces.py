#!/usr/bin/env python3
"""test_kit_faces.py — the sim kit's newer-engine faces (ticket #27 / T2).

Contract pins only: they prove the KIT answers the shapes the monitor board
will read (ADR-0002 field sets), so a later console ticket can pin the panel
against a payload the real engine could actually send. Nothing here touches
the console, and the default face keeps every older pin's meaning intact.

Two faces, one kit:
  default    single card, no generation marker, no widened window
  new        generation marker, rate window, parallel slot extras, per-card
             readings with the weakest PCIe link, widened request window
Run: python3 tests/test_kit_faces.py -> PASS lines, ALL PASS, exit 0.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stub_common import ok, REPO  # noqa: E402

SERVE = os.path.join(REPO, "tools", "sim-strata", "serve", "server.py")


def _kit(port, env_extra):
    env = dict(os.environ)
    env.update(env_extra)
    p = subprocess.Popen([sys.executable, SERVE, "--engine", "strata",
                          "--host", "127.0.0.1", "--port", str(port), "--lazy"],
                         env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True)
    for _ in range(40):
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/health" % port, timeout=1.0) as r:
                if r.status == 200:
                    return p
        except OSError:
            time.sleep(0.25)
    p.kill()
    ok(False, "kit on :%d came up" % port)
    return p


def _get(port, path):
    with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=3.0) as r:
        return json.loads(r.read().decode())


# ---- default face: what the older pins already rely on ----------------------
pA = _kit(18371, {})
try:
    mA = _get(18371, "/metrics")
    ok("sim_tag" in mA and mA["sim_tag"] == "sim-strata",
       "K1a default face still speaks the kit protocol (sim_tag present)")
    ok("gen" not in mA["engine"],
       "K1b default face carries no engine generation marker (older face)")
    ok("gpus" not in mA["hardware"] and "gpu_pcie_bottleneck" not in mA["hardware"],
       "K1c default face stays single-card (no per-card list, no bottleneck)")
    ok("outside_slots" not in mA["live"] and "par_counters" not in mA["live"],
       "K1d default face reports no parallel extras")
    ok(mA["requests"] == [] and mA["requests_kept"] == 0,
       "K1e default face keeps the empty request window")
    rA = _get(18371, "/metrics?requests=all")
    ok(rA["requests"] == [] and rA["requests_kept"] == 0,
       "K1f the widened query on the default face answers empty, not an error")
finally:
    pA.kill()

# ---- new face: the shapes the monitor board will read ----------------------
pB = _kit(18372, {"SIM_STRATA_FACES": "new", "SIM_STRATA_ROWS": "60"})
try:
    mB = _get(18372, "/metrics")
    eng, live, hw, tot = mB["engine"], mB["live"], mB["hardware"], mB["totals"]
    ok(isinstance(eng.get("gen"), int),
       "K2a engine.gen (the process generation marker) is present and an int")
    ok(live.get("tok_s_window_s") == 5,
       "K2b live.tok_s_window_s names the engine's own rate window")
    for f in ("parallel", "running", "waiting", "admitting", "outside_slots",
              "par_counters", "slots", "replicas", "split_serve"):
        ok(f in live, "K2c live.%s present on the new face" % f)
    ok(isinstance(live["slots"], list) and live["slots"] and
       live["slots"][0]["state"] == "generating" and "tok_s" in live["slots"][0] and
       live["slots"][1]["state"] == "idle" and "held_tokens" in live["slots"][1],
       "K2d slot rows carry both faces (working slot, idle held slot)")
    ok(isinstance(hw.get("gpus"), list) and len(hw["gpus"]) == 2 and
       all(k in hw["gpus"][0] for k in ("index", "util", "mem_used", "mem_total",
                                        "temp", "power", "power_limit")),
       "K2e per-card readings present with their own fields")
    bn = hw.get("gpu_pcie_bottleneck")
    ok(bn is not None and bn["index"] == 1 and
       all(k in bn for k in ("pcie_gen", "pcie_gen_max", "pcie_width", "pcie_width_max")) and
       bn["pcie_gen_max"] > bn["pcie_gen"],
       "K2f the weakest link names a card trained down from its capable generation")
    ok(hw["gpus"][1]["pcie_width_max"] > hw["gpus"][1]["pcie_width"],
       "K2g a narrower-than-capable width is reported, not hidden")
    ok(tot["requests"] > 0 and tot["since"] > 1e9 and
       all(k in tot for k in ("prompt_tokens", "reused", "output_tokens",
                              "prompt_ms", "decode_ms")),
       "K2h totals are populated so run averages have an engine source")

    # the widened request window: default-sized query, then requests=all
    def_rows = mB["requests"]
    ok(len(def_rows) <= 12 and mB["requests_kept"] == 60,
       "K3a default query stays small while the kit declares a bigger window (%d kept)"
       % mB["requests_kept"])
    allB = _get(18372, "/metrics?requests=all")
    ok(len(allB["requests"]) == 60 and allB["requests_kept"] == 60,
       "K3b requests=all returns the whole retained window the kit declares")
    r = allB["requests"][0]
    ok(all(k in r for k in ("id", "time", "finish", "prompt_tokens", "reused",
                            "output_tokens", "prompt_ms", "decode_ms", "decode_tok_s",
                            "hit_rate", "pcie_share", "duration_s", "first_engine_token_s")),
       "K3c rows carry the request-table fields (hit rate, PCIe share, timings)")
    ok([x["id"] for x in allB["requests"]] == sorted([x["id"] for x in allB["requests"]], reverse=True),
       "K3d rows ship newest-first so the table and the derived window agree")
    ok(all(x["reused"] <= x["prompt_tokens"] for x in allB["requests"]),
       "K3e no row claims more prefix reuse than it had prompt tokens")
finally:
    pB.kill()

print("ALL PASS")
