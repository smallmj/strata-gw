"""monitor_faces.py - engine-shaped payloads the monitor board is driven with.

These are the faces the board's pins walk: what an engine could really answer
(/metrics plus the /v1/status ride-along, the run-config cap, the gateway's
generation gate), never a machine reading. Neutral names and sizes on purpose:
the sanitised scan keeps its distance from hardware words, and a fixture that
named a real card would teach the board nothing.

COMPARED is the set of board elements whose markup a golden face pins. The
"updated Ns ago" age chips stay out of it on purpose: they speak relative to
the wall clock, so their text cannot be byte-compared across hosts - every
compared element renders from the payload alone (the harness pins the clock
and the fixture keeps cache timestamps older than two hours, which formats as
the engine's own clock time, not an age).
"""

# a busy engine: generating now, three retained requests, all fields reported.
# Request rows carry prompt_total AND prompt_read as the engine states them - the
# prompt tokens it actually read - so the board's prefill figure is that count,
# not the tokens the engine would have read without the cache.
_BUSY = {
    "engine": {"model": "stub:aaa-m1", "max_context": 262144, "version": "0.1.56",
               "expert_slots": 7711, "expert_cache_mib": 14451, "kv": "kv0",
               "spec": 4, "vram_free_mib": 22000, "arena_mib": 512,
               "pool_workers": 12, "prefill_cap": 4096},
    "live": {"state": "generating", "queued": 2, "phase": "decoding",
             "prompt_tokens": 6100, "prompt_read": 3050, "prompt_total": 6100,
             "generated": 812, "max_tokens": 4096, "elapsed_s": 18.5,
             "tok_s": 41.7, "reused": 3050, "tok_s_mean": 40.2,
             "prefill_tok_s_mean": 1980.4},
    "requests": [
        {"id": 71, "gen": 3, "time": 1764000000.0, "finish": "stop", "prompt_tokens": 6100,
         "prompt_total": 6100, "prompt_read": 3050,
         "reused": 3050, "output_tokens": 812, "prompt_ms": 3100.0,
         "decode_ms": 19500.0, "decode_tok_s": 41.6, "duration_s": 22.6,
         "hit_rate": 0.912, "pcie_share": 0.084},
        {"id": 70, "gen": 3, "time": 1763996400.0, "finish": "length", "prompt_tokens": 980,
         "prompt_total": 980, "prompt_read": 980,
         "reused": 0, "output_tokens": 4096, "prompt_ms": 480.0,
         "decode_ms": 98000.0, "decode_tok_s": 41.8, "duration_s": 98.5,
         "hit_rate": None},
        {"id": 69, "gen": 3, "time": 1763992800.0, "finish": "cancel", "prompt_tokens": 1204,
         "prompt_total": 1204, "prompt_read": 180,
         "reused": 1024, "output_tokens": 64, "prompt_ms": 90.0,
         "decode_ms": 1400.0, "decode_tok_s": 45.7, "duration_s": 1.6,
         "hit_rate": 0.5}],
    "requests_kept": 44,
    "totals": {"requests": 12, "prompt_tokens": 41000, "reused": 22000,
               "output_tokens": 18400, "prompt_ms": 41000.0, "decode_ms": 442000.0,
               "since": 1763980000.0, "drafts_offered": 900, "drafts_accepted": 640},
    "hardware": {"gpu_util": 78, "gpu_mem_used": 23622320128, "gpu_mem_total": 25769803776,
                 "gpu_temp": 74, "gpu_power": 312.5, "gpu_power_limit": 350.0,
                 "gpu_pcie_gen": 4, "gpu_pcie_gen_max": 4, "gpu_pcie_width": 16,
                 "gpu_pcie_rx_mb": 9.84, "cpu": 61.5, "ram_used": 61000000000,
                 "ram_total": 68000000000, "disk_read_mb": 42.9, "disk_write_mb": 3.1,
                 "tok_s": 41.7, "prefill_tok_s_mean": 1980.4},
    "hardware_static": {"gpu_name": "SomeGPU 24G", "gpu_count": 1, "cpu_name": "SomeCPU",
                        "cores": 10, "threads": 20, "psutil": True},
    "history": {"tok_s": [38, 40, 41.7], "prefill_tok_s_mean": [1990, 1980.4],
                "gpu_util": [60, 70, 78], "gpu_mem_used": [23000000000, 23622320128],
                "gpu_temp": [70, 72, 74], "gpu_power": [290, 305, 312.5],
                "gpu_pcie_rx_mb": [120, 40, 9.84], "cpu": [40, 55, 61.5],
                "ram_used": [60000000000, 61000000000], "disk_read_mb": [8, 21, 42.9]},
    "conversation_cache": {"enabled": True, "parked": 2, "slots": 8, "bytes": 3221225472,
                           "budget_mib": 4096, "parks": 12, "restores": 9, "evictions": 0,
                           "refused": {"ram_floor": 4, "budget": 9}, "refused_total": 3,
                           "requests": 40, "requests_reused": 14, "reused_tokens": 3100,
                           "last_event": "parked", "last_at": 1700000000.0,
                           "last_tokens": 1204},
    "time": 1764000022.0,
}

# an old engine face: fields that do not exist are absent, not zero
_SPARSE = {
    "engine": {"model": "stub:aaa-m1", "version": "0.1.40"},
    "live": {"state": "idle", "queued": None, "prompt_tokens": None,
             "generated": None, "max_tokens": None, "tok_s": None,
             "prefill_tok_s_mean": None},
    "requests": [],
    "requests_kept": 0,
    "totals": {"requests": 0, "prompt_tokens": 0, "reused": 0, "output_tokens": 0,
               "prompt_ms": 0.0, "decode_ms": 0.0, "since": 100.0},
    "hardware": {"gpu_util": 12, "gpu_mem_used": 1200000000, "gpu_mem_total": 25769803776,
                 "gpu_temp": 41, "gpu_power": 60.0, "gpu_pcie_rx_mb": None, "cpu": 8.0,
                 "ram_used": 20000000000, "ram_total": 68000000000,
                 "disk_read_mb": None},
    "hardware_static": {"psutil": False},
    "history": {"tok_s": [10], "gpu_util": [5, 12]},
    "time": 1764000000.0,
}

# prompt-decode face with a widened run window, off-post backend, gate holding
_READING = {
    "engine": {"model": "stub:aaa-m1", "max_context": 131072, "version": "0.1.56",
               "expert_slots": 3072, "expert_cache_mib": 0},
    "live": {"state": "reading", "queued": 1, "phase": "prefill",
             "prompt_tokens": 24576, "prompt_read": 12288, "prompt_total": 24576,
             "generated": 0, "max_tokens": 1024, "tok_s": None,
             "prefill_tok_s_mean": 2110.0,
             "admission": {"total": 2, "ram_floor": 1, "budget": 6},
             "parallel": True, "waiting": 2, "admitting": 1,
             "slots": [{"slot": 0, "state": "reading", "prompt_read": 12288,
                        "generated": 0, "elapsed_s": 5.0},
                       {"slot": 1, "state": "idle", "held_tokens": 4096}]},
    "requests": [{"id": 81, "gen": 4, "time": 1764000100.0, "finish": "error", "prompt_tokens": 24576,
                  "prompt_total": 24576, "prompt_read": 24576,
                  "reused": 0, "output_tokens": 0, "prompt_ms": 12000.0,
                  "decode_ms": 0.0, "decode_tok_s": None, "duration_s": 12.0}],
    "requests_kept": 12,
    "totals": {"requests": 3, "prompt_tokens": 24576, "reused": 0, "output_tokens": 0,
               "prompt_ms": 12000.0, "decode_ms": 0.0, "since": 1763999000.0},
    "hardware": {"gpu_util": 96, "gpu_mem_used": 24000000000, "gpu_mem_total": 25769803776,
                 "gpu_temp": 91, "gpu_power": 344.0, "gpu_power_limit": 350.0,
                 "gpu_pcie_gen": 3, "gpu_pcie_gen_max": 4, "gpu_pcie_width": 8,
                  "gpus": [{"index": 0, "util": 62,
                            "mem_used": 10000000000, "mem_total": 25769803776,
                            "temp": 78, "power": 210.0, "power_limit": 300.0,
                            "pcie_gen": 4, "pcie_gen_max": 4,
                            "pcie_width": 16, "pcie_width_max": 16},
                           {"index": 1, "util": 96,
                            "mem_used": 24000000000, "mem_total": 25769803776,
                            "temp": 91, "power": 344.0, "power_limit": 350.0,
                            "pcie_gen": 3, "pcie_gen_max": 4,
                            "pcie_width": 8, "pcie_width_max": 16}],
                  "gpu_pcie_bottleneck": {"index": 1, "pcie_gen": 3,
                                       "pcie_gen_max": 4, "pcie_width": 8,
                                       "pcie_width_max": 16},
                 "gpu_pcie_rx_mb": 17609.0, "cpu": 88.0, "ram_used": 66000000000,
                 "ram_total": 68000000000, "disk_read_mb": 0.4, "disk_write_mb": None},
    "hardware_static": {"gpu_name": "SomeGPU 24G", "gpu_count": 2, "cores": 8,
                        "threads": 16, "psutil": True},
    "history": {"tok_s": [0, 0], "gpu_temp": [88, 91], "gpu_power": [330, 344],
                "gpu_util": [90, 96], "gpu_pcie_rx_mb": [17609.0, 17609.0],
                "ram_used": [65000000000, 66000000000], "prefill_tok_s_mean": [2110.0]},
    "conversation_cache": {"enabled": False, "parked": 0, "slots": 8, "bytes": 0,
                           "budget_mib": 0, "parks": 0, "restores": 0, "evictions": 0,
                           "requests": 0, "requests_reused": 0, "reused_tokens": 0,
                           "last_event": None, "last_at": None, "last_tokens": 0},
    "time": 1764000112.0,
}

# ids whose markup a golden face compares (see the module docstring)
COMPARED = ["mon", "mon-speed", "mon-strip", "mon-tb", "mon-hint", "mon-chip", "mon-detail",
            "mon-health", "mon-qbody", "mon-cbody", "eng-facts"]

# every face: the env the harness boots the board with
FACES = {
    "busy": {"payload": _BUSY, "model": "m-a", "loaded": True, "key": "tok",
             "v1": {"activity": {"in_flight": 3}, "concurrency": {"serving": 2,
                      "requested": 4}, "loaded": True},
             "cap": 32, "gate": None},
    "sparse": {"payload": _SPARSE, "model": "m-a", "loaded": True, "key": "tok",
               "v1": None, "cap": None, "gate": None},
    "off": {"payload": _READING, "model": "m-a", "loaded": False, "key": "",
            "v1": {"activity": {"in_flight": 0}, "concurrency": {"serving": 0,
                       "requested": 0}, "loaded": False},
            "cap": 8, "gate": {"waited_s": 7}},
    "nometrics": {"payload": None, "model": "m-a", "loaded": False, "key": "",
                  "v1": None, "cap": None, "gate": None},
}
