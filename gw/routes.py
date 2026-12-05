"""routes.py - the HTTP surface: API aggregation, console page, static assets,
proxies to the resident backend, and the load/unload orchestration."""
from __future__ import annotations

import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError
from urllib.parse import unquote

from . import backends
from . import cards
from . import config
from . import console
from . import events
from . import gpu_free
from . import sweep

WATCH_JS = ('<script>/*strataGatewayWatch*/'
            '(function(){var n=0;'
            'setInterval(function(){'
            'fetch("/router/backends").then(function(r){return r.json()}).then(function(d){'
            'var any=(d.backends||[]).some(function(b){return b.loaded});'
            'if(!any){n++}else{n=0}'
            'if(n>=2){location.replace("/gateway")}'
            '}).catch(function(){})'
            '},2000);})();</script>')


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"                # close per response; SSE streams fine
    server_version = "strata-router/1"

    def log_message(self, fmt, *args):           # quieter default log
        pass

    # ---- helpers -------------------------------------------------------
    def _auth(self) -> str:
        return self.headers.get("Authorization", "")

    def _read_body(self) -> bytes:
        if (self.headers.get("Transfer-Encoding") or "").lower().endswith("chunked"):
            body = bytearray()
            while True:
                line = self.rfile.readline(65536).strip()
                size = int(line.split(b";")[0], 16)
                if size:
                    body += self.rfile.read(size)
                    self.rfile.read(2)           # CRLF
                else:
                    self.rfile.readline()
                    break
                if len(body) > (256 << 20):
                    break
            return bytes(body)
        length = int(self.headers.get("Content-Length", "0") or 0)
        return self.rfile.read(length) if length else b""

    def _cors_headers(self) -> None:
        """Browser pages (ST extensions) call /v1/* cross-origin; without these the browser blocks."""
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, x-api-key, anthropic-version, anthropic-beta")
        self.send_header("Access-Control-Max-Age", "600")

    def _send(self, status: int, body: bytes, ctype: str = "application/json",
              headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, obj, headers: dict | None = None) -> None:
        self._send(status, json.dumps(obj, ensure_ascii=False).encode(), headers=headers)

    def _dead_engine_note(self, backend, err) -> str:
        """'unreachable' hides the truth when a serve wrapper outlives its
        engine: append what the engine itself last confessed in its own log."""
        msg = f"backend {backend.name} unreachable: {err}"
        try:
            conf = backend.engine_log_tail()
        except Exception:
            conf = ""
        if conf:
            msg += f" — engine log: {conf}"
            events.revent("error", f"{backend.name} engine said: {conf}")
        return msg

    def _forward_raw(self, backend: backends.Backend, method: str, path_qs: str, body: bytes,
                     extra_timeout: float = 900.0) -> int:
        """Stream the backend's answer through, byte for byte.

        A JSON content-type is sent on every call. Strata's control endpoints
        (/load, /unload, /settings, /config) refuse anything else with a 415 in
        _own_page: a form or simple cross-site request cannot carry
        application/json without a CORS preflight the server never grants. Our
        forwarded calls are no browser (no Origin header), so _foreign_origin
        passes them - but the JSON type must be present for _own_page itself.
        The gateway is Strata's own console on this machine, never a foreign page,
        so it deliberately does not forward an Origin it might be handed."""
        headers = {"Content-Type": self.headers.get("Content-Type", "application/json") or "application/json"}
        if self._auth():
            headers["Authorization"] = self._auth()
        req = urlrequest.Request(backend.base + path_qs, data=body if body else None,
                                 headers=headers, method=method)
        try:
            resp = config.OPENER.open(req, timeout=extra_timeout)
        except HTTPError as e:
            resp = e                              # pass the backend's status/body through
        except (URLError, OSError) as e:
            self._json(502, {"error": {"message": self._dead_engine_note(backend, e)}})
            return 502
        with resp:
            status = resp.code
            self.send_response(status)
            ctype = resp.headers.get("Content-Type", "application/json")
            self.send_header("Content-Type", ctype)
            self._cors_headers()
            self.end_headers()
            try:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except (ConnectionResetError, BrokenPipeError):
                pass                              # the client went away mid-stream
        if status < 400 and method == "POST" and "completions" in path_qs:
            backend.last_fwd = time.time()        # the residency clock ticks from here
        return status

    def _forward_html(self, backend: backends.Backend, path_qs: str) -> None:
        """GET a webUI HTML page, buffer it, inject the unload-watcher before </body>
        (marker check guards double injection), answer with a corrected length."""
        headers = {"Content-Type": self.headers.get("Content-Type", "text/html")}
        if self._auth():
            headers["Authorization"] = self._auth()
        req = urlrequest.Request(backend.base + path_qs, headers=headers, method="GET")
        try:
            resp = config.OPENER.open(req, timeout=15)
        except HTTPError as e:
            resp = e
        except (URLError, OSError) as e:
            self._json(502, {"error": {"message": self._dead_engine_note(backend, e)}})
            return
        with resp:
            status = resp.code
            ctype = resp.headers.get("Content-Type", "text/html")
            try:
                body = resp.read()
            except (ConnectionResetError, OSError):
                body = b""
            if status == 200 and "text/html" in ctype and b"strataGatewayWatch" not in body:
                inject = WATCH_JS.encode("utf-8")
                i = body.rfind(b"</body>")
                body = (body[:i] + inject + body[i:]) if i >= 0 else (body + inject)
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self._cors_headers()
            self.end_headers()
            try:
                self.wfile.write(body)
            except (ConnectionResetError, BrokenPipeError):
                pass

    def _serve_file(self, name: str, sub: str) -> None:
        """Shared static serving: Range + ETag so a <video> streams properly and
        revalidation after a file swap is a 304 instead of a re-download."""
        p = os.path.join(config.ROOT, sub, name)
        try:
            size = os.path.getsize(p)
            etag = '"%s-%x-%x"' % (name, size, int(os.path.getmtime(p)))
        except OSError:
            return self._json(404, {"error": {"message": "no such file"}})
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.end_headers()
            return
        ext = name.rsplit(".", 1)[-1].lower()
        ctype = {"png": "image/png", "webp": "image/webp", "jpg": "image/jpeg",
                 "jpeg": "image/jpeg", "mp4": "video/mp4", "webm": "video/webm",
                 "woff2": "font/woff2"}[ext]
        lo, hi, status = 0, size - 1, 200
        rng = (self.headers.get("Range") or "").strip()
        m = re.match(r"bytes=(\d*)-(\d*)$", rng) if rng else None
        if m and size:
            a, b = m.group(1), m.group(2)
            if a:
                lo, hi = int(a), (int(b) if b else size - 1)
                hi = min(hi, size - 1)
                if lo >= size or lo > hi:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % size)
                    self.end_headers()
                    return
            else:
                lo = max(0, size - (int(b) if b else size))
            status = 206
        try:
            with open(p, "rb") as f:
                f.seek(lo)
                data = f.read(hi - lo + 1)
        except OSError:
            return self._json(404, {"error": {"message": "no such file"}})
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")   # refreshed files show up right away
        self.send_header("ETag", etag)
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (lo, hi, size))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (ConnectionResetError, BrokenPipeError):
            pass

    # ---- routing -------------------------------------------------------
    def _models_all(self) -> None:
        out = []
        for b in sorted(backends.BACKENDS.values(), key=lambda x: x.name):
            try:
                req = urlrequest.Request(f"{b.base}/v1/models",
                                         headers={"Authorization": self._auth()} if self._auth() else {})
                with config.OPENER.open(req, timeout=8) as r:
                    out.extend(json.loads(r.read() or b"{}").get("data") or [])
            except HTTPError as e:
                if e.code in (401, 403):          # the backend is up and wants the key: pass it on
                    body = e.read()
                    return self._send(e.code, body)
                b.spawn()                         # down: (re)start it, it lists itself when up
            except (URLError, OSError, ValueError):
                b.spawn()                         # down: (re)start it, it lists itself when up
        self._json(200, {"object": "list", "data": out,
                         "router": {"service": "strata-router", "port": config.ROUTER_PORT}})

    def _health_all(self) -> None:
        blist = []
        for b in sorted(backends.BACKENDS.values(), key=lambda x: x.name):
            alive = b.alive()
            if not alive:
                b.spawn()
            loaded = b.resident() if alive else None
            idle = (b.cfg_facts() or {}).get("idle_unload_s")
            off_in = None
            if loaded is True and idle:
                # The engine clocks itself out N s after ITS last request. Prefer
                # the engine's own anchor (activity.last_request_at from /v1/status,
                # which also counts vision turns, /load and engine-side pokes the
                # gateway never forwards); only when that is unavailable (an older
                # engine, the stub harness) fall back to the last inference we
                # carried. Either way this is an estimate - the timer lives in the
                # engine, which may also unload on its own schedule.
                anchor = b.last_request_at()
                if anchor is None and b.last_fwd > 0:
                    anchor = b.last_fwd
                if anchor is not None:
                    off_in = max(0, int(idle - (time.time() - anchor)))
            blist.append({"model": b.name, "port": b.port, "alive": alive,
                          "loaded": loaded, "idle_unload_s": idle,
                          "off_in_s": off_in,
                          "vision_mode": b.vision_mode(),
                          "busy": backends.busy_info(b.name)})
        self._json(200, {"status": "ok", "service": "strata-router", "port": config.ROUTER_PORT,
                         "backends": blist})

    def _prepare_load(self, target: backends.Backend) -> None:
        """The target is not resident: free the machine for it, then wait for its
        API (a freshly spawned lazy backend binds within seconds or so)."""
        if not target.alive():
            backends.set_busy(target.name, "load", "the engine starts up")
            target.spawn()
            if not target.wait_alive(config.LOAD_WAIT_S):
                conf = target.engine_log_tail()
                raise RuntimeError(f"backend {target.name} did not come up on "
                                   f":{target.port}"
                                   + (f" — engine log: {conf}" if conf else ""))
        if target.resident() is not True:            # None (fresh spawn) counts as "about to load"
            backends.set_busy(target.name, "load", "clocking the others out")
            for b in sorted(backends.BACKENDS.values(), key=lambda x: x.name):
                if b is not target and b.alive():
                    b.unload()
            # strata's own leftovers (an engine whose wrapper died, a wrapper
            # whose gateway died) hold VRAM silently: reap exactly those, then
            # ask the external holder for its card back.
            sweep.sweep_orphans()
            backends.set_busy(target.name, "load", "waiting for the card")
            if not gpu_free.ensure_card():
                # The orphan sweep and the external holder both came up short. An
                # elastic vision encoder that wedged (its wrapper alive, but the
                # model it served gone) holds VRAM plan_orphans cannot touch. Only
                # when NO model of this home is resident is an encoder provably
                # serving no one - then reap it and try the card once more.
                none_resident = not any(b.resident() is True
                                        for b in backends.BACKENDS.values() if b is not target)
                reaped = sweep.reclaim_stray_vision(none_resident)
                if reaped and gpu_free.ensure_card():
                    events.revent("gpu", f"{target.name}: the card came back after reaping "
                                         f"{len(reaped)} stray vision encoder(s)")
                else:
                    raise gpu_free.CardNotFree("the external holder still holds the GPU "
                                               "(a generation task may still be running)")
        backends.set_busy(target.name, "load", "moving the weights in")

    def _route(self, method: str) -> None:
        if method == "OPTIONS":                # CORS preflight: answer here, no backend roundtrip
            self.send_response(204)
            self._cors_headers()
            self.end_headers()
            return
        parsed = self.path.split("?", 1)
        path, qs = (parsed + [""])[0].rstrip("/") or "/", (parsed + ["", ""])[1]
        if method == "GET" and path in ("/v1/models", "/models"):
            return self._models_all()
        if method == "GET" and path in ("/health", "/api/health"):
            return self._health_all()
        if method == "GET" and path == "/gateway":
            body = console.render(config.ROUTER_PORT).encode("utf-8")
            return self._send(200, body, "text/html; charset=utf-8",
                             headers={"Cache-Control": "no-cache"})
        if method == "GET" and path == "/router/backends":
            return self._health_all()
        if method == "GET" and path == "/router/gpu":
            return self._json(200, gpu_free.gpu_stats())
        if method == "POST" and path == "/router/poke":
            try:
                body = json.loads(self._read_body() or b"{}")
            except ValueError:
                body = {}
            name = str(body.get("model") or "")
            b = next((x for x in backends.BACKENDS.values()
                      if x.name == name or name in x.aliases), None)
            if b is None:
                return self._json(404, {"error": {"message": "no such model"}})
            if b.resident() is not True:
                return self._json(409, {"error": {"message":
                    "that model is not resident - send it a real chat instead of a poke"}})
            ok = b.poke()
            if ok:
                events.revent("keepalive", f"{b.name} stays awake another "
                                           f"{b.cfg_facts().get('idle_unload_s') or '?'} s")
            return self._json(200 if ok else 502, {"ok": ok})
        if method == "GET" and path == "/router/release":
            from . import release_check
            return self._json(200, release_check.check())
        if method == "GET" and path == "/router/events":
            return self._json(200, {"events": [{"t": t, "kind": k, "text": x}
                                               for t, k, x in reversed(list(events.EVENTS))]})
        if method == "GET" and path == "/router/log":
            n = 200
            m2 = re.search(r"(?:^|&)n=([0-9]+)", qs)
            if m2:
                n = max(0, min(500, int(m2.group(1))))
            return self._json(200, {"lines": [[t, line] for t, line in list(events.LOG)[-n:]]})
        if method == "GET" and path == "/router/version":
            return self._json(200, {"version": console.version(),
                                      "commit": console.git_commit()})
        if method == "GET" and path == "/router/info":
            return self._json(200, backends.router_info())
        if method == "GET" and path == "/router/cards":
            return self._json(200, cards.load_cards())
        if method == "GET" and path == "/router/onboard":
            from . import setup_wizard
            want = bool(re.search(r"(?:^|&)check=1", qs))
            return self._json(200, setup_wizard.onboard(want))
        if method == "GET" and path == "/router/home":
            from . import home_probe
            return self._json(200, home_probe.current())
        if method == "GET" and path == "/router/home/probe":
            from . import home_probe
            return self._json(200, home_probe.probe())
        if method == "POST" and path == "/router/home":
            from . import home_probe, setup_wizard
            try:
                body = json.loads(self._read_body() or b"{}")
            except ValueError:
                body = {}
            p = str(body.get("path") or "")
            if body.get("auto"):
                p = str(home_probe.probe().get("auto") or "")
            if not p:
                return self._json(400, {"error": "no Strata install found to adopt; point at one manually"})
            h = home_probe.set_home(p)
            if not h:
                return self._json(400, {"error": "not a Strata engine root: needs setup.py plus serve/server.py (v0.2.16 keeps both under terminal/), or an engine binary under engine/", "path": p})
            setup_wizard._CHECK.update(state="idle", ok=None, summary=None)
            backends.rescan()
            return self._json(200, {"home": h, "valid": True})
        if method == "GET" and path == "/router/port":
            from . import home_probe
            return self._json(200, home_probe.port_state())
        if method == "POST" and path == "/router/port":
            from . import home_probe
            try:
                body = json.loads(self._read_body() or b"{}")
            except ValueError:
                body = {}
            saved = home_probe.save_port(body.get("port"))
            if saved is None:
                return self._json(400, {"error": "port must be a number between 1024 and 65535"})
            st = home_probe.port_state()
            return self._json(200, {"saved": saved, "restart_needed": True,
                                    "env_pinned": st["env_pinned"],
                                    "note": "the gateway keeps answering on the old port until it restarts"})
        if method == "GET" and path == "/router/disk":
            from . import setup_wizard
            return self._json(200, setup_wizard.disk_report())
        if method == "GET" and path == "/router/setup/models":
            from . import setup_wizard
            st, obj = setup_wizard.catalog()
            return self._json(st, obj)
        if method == "GET" and path == "/router/setup/fit":
            from . import setup_wizard
            from urllib.parse import parse_qs
            q = parse_qs(qs)
            st, cat = setup_wizard.catalog()
            if st != 200:
                return self._json(st, cat)
            fam = (cat.get("families") or {}).get(
                (q.get("family") or [""])[0]) or {}
            vis = (q.get("vision") or ["auto"])[0]
            want_vis = vis == "yes" or (vis in ("auto", "") and bool(fam.get("vision")))
            total = None
            for url in gpu_free.settings()["urls"]:
                p = gpu_free.probe(url, 2.0)
                if p and p.get("vram_total_mib"):
                    total = p["vram_total_mib"]
                    break
            if total is None:
                try:
                    total = gpu_free.nvidia_smi_mib()[1]
                except Exception:
                    total = None
            return self._json(200, setup_wizard.compute_fit(
                fam, (q.get("context") or ["0"])[0], want_vis, total))
        if method == "GET" and path == "/router/setup/status":
            from . import setup_wizard
            m3 = re.search(r"(?:^|&)since=([0-9]+)", qs)
            st, obj = setup_wizard.status(int(m3.group(1)) if m3 else 0)
            return self._json(st, obj)
        if method == "POST" and path == "/router/setup/run":
            from . import setup_wizard
            try:
                body = json.loads(self._read_body() or b"{}")
            except ValueError:
                body = None
            st, obj = setup_wizard.start(body)
            return self._json(st, obj)
        if method == "POST" and path == "/router/scan":
            return self._json(200, {"ok": True, "models": backends.rescan()})
        if method == "DELETE" and path.startswith("/router/cards/"):
            st, obj = cards.delete_card(unquote(path[len("/router/cards/"):]))
            return self._json(st, obj)
        if method == "GET" and path.startswith("/router/assets/"):
            # Static art + loop video for the console (gw-assets/).
            name = unquote(path[len("/router/assets/"):])
            if not config.ASSET_NAME.match(name):
                return self._json(404, {"error": {"message": "no such asset"}})
            return self._serve_file(name, "gw-assets")
        if method == "GET" and path.startswith("/router/uploads/"):
            # User-uploaded art: same serving pipeline, its own name whitelist.
            name = unquote(path[len("/router/uploads/"):])
            if not cards.UPLOAD_NAME.match(name):
                return self._json(404, {"error": {"message": "no such upload"}})
            return self._serve_file(name, os.path.join("gw-assets", "uploads"))
        if method == "DELETE" and path.startswith("/router/uploads/"):
            name = unquote(path[len("/router/uploads/"):])
            if not cards.UPLOAD_NAME.match(name):
                return self._json(404, {"error": {"message": "no such upload"}})
            try:
                os.remove(os.path.join(config.ROOT, "gw-assets", "uploads", name))
                return self._json(200, {"ok": True, "deleted": name})
            except OSError:
                return self._json(404, {"error": {"message": "no such upload"}})
        if method == "GET" and path == "/monitor":
            # v0.2.16 truth-up (#16): the engine serve has no /monitor -
            # a bookmark there must land on the console's Monitor section,
            # unconditionally, never forwarded to a backend.
            self.send_response(302)
            self.send_header("Location", "/gateway#sec-monitor")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if method == "GET" and path == "/":
            if not backends.any_resident():
                self.send_response(302)
                self.send_header("Location", "/gateway")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self._forward_html(backends.pick_backend(None), self.path)
        if method == "POST" and path == "/router/upload":
            ctype_hdr = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in ctype_hdr:
                return self._json(415, {"error": {"message": "multipart/form-data required"}})
            cl = int(self.headers.get("Content-Length", "0") or 0)
            if cl > cards.MAX_UPLOAD + 8192:
                return self._json(413, {"error": {"message": "too large (max 5 MB)"}})
            raw = self._read_body()
            parsed = cards.parse_multipart(raw, ctype_hdr)
            if parsed is None:
                return self._json(415, {"error": {"message": "no file part in the form"}})
            st, obj = cards.handle_upload(*parsed)
            return self._json(st, obj)
        body = self._read_body() if method == "POST" else b""
        if method == "POST" and path == "/router/gpu/free":
            force = False
            if body:
                try:
                    jj = json.loads(body)
                    force = bool(isinstance(jj, dict) and jj.get("force"))
                except ValueError:
                    pass
            res = gpu_free.free_console(force)
            if res is None:
                return self._json(503, {"error": {"message": "external VRAM holder unreachable (not running?)"}})
            return self._json(200, res)
        if method == "POST" and path == "/router/gendossier":
            try:
                jj = json.loads(body) if body else {}
            except ValueError:
                jj = {}
            if not isinstance(jj, dict):
                jj = {}
            name = str(jj.get("model") or "")
            b = next((x for x in backends.BACKENDS.values() if x.name == name), None)
            if b is None:
                return self._json(404, {"error": {"message": "unknown model"}})
            # three truths, not one catch-all 409: an engine mid-task flaps its
            # /v1/models probe — that deserves "try again", not "clock it in".
            r = b.resident()
            if r is None:
                time.sleep(1.2)
                r = b.resident()
            # master's rule: one resident operative is enough — the one on duty
            # ghost-writes the dossier of a card whose model is off post.
            author, subject = b, None
            if r is not True:
                author = next((x for x in backends.BACKENDS.values()
                               if x is not b and x.alive() and x.resident() is True), None)
                if author is None:
                    if r is None:
                        return self._json(503, {"error": {"message": "engine isn't answering the models probe (busy?) — retry shortly"}})
                    return self._json(409, {"error": {"message": "no operative is resident — clock any card in first"}})
                subject = b
            # master 2026-11-07: one click pens both tongues — two strict-JSON
            # passes, one per language; a slot that fails simply comes back
            # empty, the run succeeds if either lands.
            # master 2026-11-07 (final shape): Chinese first; English is that
            # same report translated by the same author — one voice, two
            # tongues. If only the Chinese pass falls over, English still gets
            # a solo attempt, so one working slot beats a flat 502.
            langs = {}
            g1 = author.gendossier("zh", subject=subject)
            if g1 is not None:
                langs["zh"] = {"tags": g1["tags"], "dossier": g1["dossier"]}
                g2 = author.translate_en(g1)
                if g2 is not None:
                    langs["en"] = {"tags": g2["tags"], "dossier": g2["dossier"]}
            else:
                g2 = author.gendossier("en", subject=subject)
                if g2 is not None:
                    langs["en"] = {"tags": g2["tags"], "dossier": g2["dossier"]}
            if not langs:
                return self._json(502, {"error": {"message": "engine returned no self-description — try again"}})
            return self._json(200, {"model": author.name, "langs": langs})
        if method == "POST" and path == "/router/cards":
            try:
                jj = json.loads(body) if body else {}
            except ValueError:
                jj = {}
            if not isinstance(jj, dict):
                jj = {}
            st, obj = cards.merge_card(str(jj.get("model") or ""), jj.get("card") or {})
            return self._json(st, obj)
        model = None
        if body:
            try:
                req = json.loads(body)
                if isinstance(req, dict):
                    model = req.get("model") if isinstance(req.get("model"), str) else None
            except ValueError:
                pass
        if not model and qs:
            m = re.search(r"(?:^|&)model=([^&]+)", qs)
            if m:
                model = m.group(1)
        backend = backends.pick_backend(model)
        if backend is None:
            return self._json(503, {"error": {"message": "no strata-*.json configs found"}})
        if path.startswith("/router/"):
            if method in ("GET", "POST") and path in config.PROXY_PATHS:
                return self._forward_raw(backend, method, path[len("/router"):], body)
            return self._json(404, {"error": {"message": "unknown router endpoint"}})
        if method == "POST" and path in config.GEN_PATHS:
            gpu_free.wait_gen_queue()      # queue behind a working external generator
            pre_res = backend.resident()
            backends.set_busy(backend.name, "load")   # a harness-triggered cold load shows
            try:                                     # on the console too, ring and all
                try:
                    self._prepare_load(backend)
                except gpu_free.CardNotFree as e:
                    return self._json(503, {"error": {"message": str(e) + "; let the task finish, press the console "
                                                      "\u8ba9\u5361 (give-card) button, or retry"}},
                                      headers={"Retry-After": "15"})
                except RuntimeError as e:
                    return self._json(502, {"error": {"message": str(e)}})
                if pre_res is not True:
                    events.revent("load", f"{backend.name} cold-loaded for a harness request")
                    events.note_intentional(backend.name)
                for attempt in range(6):          # the other model's unload may still be in flight
                    status = self._forward_raw(backend, method, self.path, body)
                    if status != 503 or attempt == 5:
                        return
                    if backend.resident() is not True:
                        for b in sorted(backends.BACKENDS.values(), key=lambda x: x.name):
                            if b is not backend and b.alive():
                                b.unload()
                        gpu_free.poke(gpu_free.settings())  # already waited once; just re-poke
                        time.sleep(5.0)
                    else:
                        return
                return
            finally:
                backends.clear_busy(backend.name)
        if method == "POST" and path in ("/load", "/unload"):
            op = "load" if path == "/load" else "unload"
            backends.set_busy(backend.name, op)   # visible on /router/backends until done
            pre_res = backend.resident() is True  # bridge re-pokes /unload while nothing is
            t0 = time.time()                      # resident: only a real move deserves an event
            try:
                if op == "load":
                    try:
                        self._prepare_load(backend)   # spawn 目标 + 卸其它模型 + 等外部服务放卡
                    except gpu_free.CardNotFree as e:
                        events.revent("error", f"{backend.name} load blocked: the external holder kept the card")
                        return self._json(503, {"error": {"message": str(e)}},
                                          headers={"Retry-After": "15"})
                    except RuntimeError as e:
                        events.revent("error", f"{backend.name} load blocked: {e}")
                        return self._json(502, {"error": {"message": str(e)}})
                backends.set_preferred(backend.name)
                backends.invalidate_resident()
                status = self._forward_raw(backend, method, self.path, body)
                events.note_intentional(backend.name)
                if status < 400:
                    now_res = backend.resident()
                    backends.cache_resident(backend, now_res)
                    if op == "load" and not pre_res and now_res:
                        events.revent("load", f"{backend.name} loaded via the console in {int(time.time() - t0)} s")
                    elif op == "unload" and pre_res and not now_res:
                        events.revent("unload", f"{backend.name} unloaded via the console")
                return status
            finally:
                backends.clear_busy(backend.name)
        # Catch-all: every non-/router path forwards to the backend verbatim
        # (pet chat set the precedent with v1/chat/completions; the queue
        # panel rides v1/status). The expert-heat probe (#22, T7) rides THIS
        # seam too — the console asks api/expert-heat?model= directly.
        # Spec deviation (decided in #22): spec-v0216 planned one new mapping
        # /router/expert-heat -> engine heat endpoint with a rewrite; we ship
        # zero new routes instead, because the catch-all already reaches the
        # endpoint verbatim and the path pair is pinned in
        # tests/compat-baseline.json (console_routes) + the canary — a
        # rewrite here would duplicate a working seam for no benefit.
        return self._forward_raw(backend, method, self.path, body)

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_DELETE(self):
        self._route("DELETE")

    def do_OPTIONS(self):
        self._route("OPTIONS")
