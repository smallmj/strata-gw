"""backends.py - discover strata-*.json configs, manage lazy backend processes,
residency answers, the preferred-model stickiness and engine info aggregation."""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import threading
import time

from urllib import request as urlrequest
from urllib.error import HTTPError, URLError

from . import config
from . import events

_lock = threading.Lock()                      # guards BACKENDS and port state
_spawn_locks: dict[str, threading.Lock] = {}  # one spawn at a time per config
_CFG_FACTS: dict[str, dict] = {}              # static card facts, per config path
_LAST_REQ_CACHE: dict[str, tuple[float, float | None]] = {}   # (monotonic, last_request_at) per config path


def managed_config(cfg_path: str, out_dir: str | None = None) -> str:
    """engine_source "component": a managed copy of the scanned run config
    whose "exe" is the upstream component reference (and, when there is one,
    the picture reader from the same package folder). Everything else is
    inherited untouched. The copy lives under ROOT/runtime/ - a folder
    scan_dirs() never visits - so it cannot become a backend; server.py does
    the authoritative resolution and verifies the package at start. The
    scanned JSON stays read-only: discovery, card facts and the log tail all
    keep the original path. out_dir overrides the destination for tests.

    server.py derives its sidecar state from the CONFIG PATH it is given
    (shared chat settings, .tool-media, the web Settings view), so the copy
    owns that state in runtime/. Regeneration is mtime-based, which keeps
    both edit surfaces honest without either writing the other's file: a
    hand-edited scanned config (newer) re-inherits on the next spawn, and
    settings saved through the engine's own page (copy newer) survive it.
    A store update regenerates too (the sidecar records the package the
    copy was made for), so the picture reader follows engine updates."""
    dest = out_dir or os.path.join(config.ROOT, "runtime")
    os.makedirs(dest, exist_ok=True)
    out = os.path.join(dest, os.path.basename(cfg_path))
    stamp_path = out + ".stamp.json"
    pkg = config.component_engine_dir()
    regen = True
    try:
        with open(stamp_path, encoding="utf-8-sig") as f:
            regen = (f.read() or "").strip() != os.path.basename(pkg or "")
    except OSError:
        regen = True
    if os.path.isfile(out) and os.path.isfile(cfg_path) \
            and os.path.getmtime(cfg_path) >= os.path.getmtime(out):
        regen = True
    if regen or not os.path.isfile(out):
        with open(cfg_path, encoding="utf-8-sig") as f:
            cfg = json.load(f)
        if not isinstance(cfg, dict) or not cfg.get("model_name"):
            raise ValueError("not a run config: model_name missing")
        # shape engines (e.g. component:strata-q4-lite) name their own component; only normalise
        # plain paths / the main-engine reference to the main engine.
        _src_exe = cfg.get("exe")
        if not (isinstance(_src_exe, str) and _src_exe.startswith("component:") and _src_exe != config.COMPONENT_REFERENCE):
            cfg["exe"] = config.COMPONENT_REFERENCE
        vision = cfg.get("vision")
        if isinstance(vision, dict):
            old = vision.get("exe")
            # a shape engine (component:strata-q4-lite) builds its picture reader
            # against ITS OWN trunk: take strata-vision.exe from the same shape
            # package, never the main engine's (another build's binary).
            reader_pkg = pkg
            _exe_ref = cfg.get("exe")
            if isinstance(_exe_ref, str) and _exe_ref.startswith("component:") \
                    and _exe_ref != config.COMPONENT_REFERENCE:
                shape = _exe_ref.split(":", 1)[1].replace("strata-", "").replace("-", "_")
                reader_pkg = config.component_shape_engine_dir(shape) or pkg
            reader = os.path.join(reader_pkg, "strata-vision.exe") if reader_pkg else None
            if reader and os.path.isfile(reader) and isinstance(old, str) and old \
                    and not old.startswith("component:") and os.path.isabs(old):
                vision["exe"] = reader
        tmp = out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=1, ensure_ascii=False)
        os.replace(tmp, out)
        tmp = stamp_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(os.path.basename(pkg or ""))
        os.replace(tmp, stamp_path)
    # the chat settings the engine's page saved last time: mirror the
    # original's into the copy's namespace when the original is the newer
    # one, so gw-side starts see the same defaults a plain terminal start
    # would (the two files then evolve on their own surfaces).
    src_shared = os.path.splitext(cfg_path)[0] + ".shared-settings.json"
    dst_shared = os.path.splitext(out)[0] + ".shared-settings.json"
    try:
        if os.path.isfile(src_shared) and (not os.path.isfile(dst_shared)
                or os.path.getmtime(src_shared) > os.path.getmtime(dst_shared)):
            shutil.copyfile(src_shared, dst_shared)
    except OSError:
        pass
    return out


# The quant fact reads the GGUF filenames the user's own config points at: a
# tier token (ecosystem-wide bit-size shape, I/Q-prefixed) optionally preceded
# by all-caps method tokens. No model or tier name is ever written into this
# repo - only the shape is recognized. Multi-part split suffixes are stripped;
# lowercase words (variant tags) are skipped; the walk stops at the first
# mixed-case token (a model-name word).
_QUANT_TIER_RE = re.compile(r"^(?:IQ|Q)\d+(?:_[A-Za-z0-9]+)*$")
_QUANT_SPLIT_RE = re.compile(r"-\d{4,6}-of-\d{4,6}$")


def _vision_fact(arg, cfg):
    """Whether the config declares a picture reader, in the gateway's own
    vocabulary (same values as Backend.vision_mode): "resident", "on-demand"
    or "none".  Shape engines (NemoChonk, Qwen4) put the reader on the command
    line as --vision PATH (plus --vision-mode cpu|gpu) instead of a "vision"
    object, so the card would otherwise claim no image input while the engine
    can read pictures."""
    if arg("--vision"):
        mode = (arg("--vision-mode") or "").lower()
        return "on-demand" if mode == "elastic" else "resident"
    vis = cfg.get("vision")
    if isinstance(vis, dict):
        return "on-demand" if vis.get("elastic") is True else "resident"
    return "none"


def _quant_from_gguf(arg, cfg):
    """Method+tier from the GGUF filenames in the config, or None."""
    cands = [v for v in (arg(f) for f in ("--native", "--native-dense-gguf", "--ple-gguf")) if v]
    vm = (cfg.get("vision") or {}).get("model")
    if vm:
        cands.append(str(vm))
    for c in cands:
        stem = str(c).replace("\\", "/").rsplit("/", 1)[-1]
        if stem.lower().endswith(".gguf"):
            stem = stem[:-5]
        stem = _QUANT_SPLIT_RE.sub("", stem)
        toks = stem.split("-")
        if not toks or not _QUANT_TIER_RE.match(toks[-1]):
            continue
        method = []
        for t in reversed(toks[:-1]):
            if t.isupper() and not any(ch.isdigit() for ch in t):
                method.insert(0, t)
            elif t.islower():
                continue
            else:
                break
        return "-".join(method + [toks[-1]])
    return None


class Backend:
    def __init__(self, cfg_path: str, cfg: dict, port: int):
        self.cfg_path = cfg_path
        self.name = cfg.get("model_name") or os.path.basename(cfg_path)
        self.aliases = [a for a in (cfg.get("aliases") or []) if isinstance(a, str)]
        self.key = cfg.get("api_key", "")
        self.port = port
        self.last_spawn = 0.0
        self.last_fwd = 0.0        # last inference the gateway carried for this
                                   # model: the residency countdown counts from here
        self.proc: subprocess.Popen | None = None

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def matches(self, model: str) -> bool:
        return model in (self.name, *self.aliases)

    def cfg_facts(self) -> dict:
        """Curated static facts straight from the model json (works offline).
        Every value is read from the user's own config file - never hardcoded,
        never a tier name written into this repo."""
        hit = _CFG_FACTS.get(self.cfg_path)
        if hit is not None:
            return hit
        try:
            with open(self.cfg_path, encoding="utf-8-sig") as f:
                cfg = json.load(f)
        except (OSError, ValueError):
            cfg = {}
        a = [str(x) for x in (cfg.get("args") or [])]

        def arg(flag):
            i = a.index(flag) if flag in a else -1
            return a[i + 1] if 0 <= i and i + 1 < len(a) else None

        quant = _quant_from_gguf(arg, cfg)
        pack = arg("--pack")
        if not quant and pack:
            quant = str(pack).replace("\\", "/").rstrip("/").rsplit("/", 1)[-1] or None
        if not quant and "-" in self.name:
            tail = self.name.rsplit("-", 1)[-1]
            if any(ch.isdigit() for ch in tail):      # tier-ish suffix only
                quant = tail or None
        if not quant:
            # Shape engines (NemoChonk) name their pack <Model>.strata with no
            # tier token in it; the launcher's own shape_title (or the model
            # path's file name) carries the build: ...-Compact / -Balanced /
            # -Ultra.  Report that build word as the quant fact.
            src = str(arg("--model") or cfg.get("shape_title") or "")
            stem = src.replace("\\", "/").rsplit("/", 1)[-1]
            for suf in (".strata", ".gguf"):
                if stem.lower().endswith(suf):
                    stem = stem[: -len(suf)]
            toks = [t for t in stem.replace("_", "-").split("-") if t]
            if toks and toks[-1].lower() in ("compact", "balanced", "ultra", "lite", "full", "nano", "mini"):
                quant = toks[-1]
        mc = arg("--max-context")
        if not mc:
            # NemoChonk's launcher writes its context as --ctx (not
            # --max-context); the engine reports the same number at READY.
            mc = arg("--ctx")
        rope = arg("--rope-scaling")
        rope_scale = arg("--rope-scale")
        if rope and rope_scale:
            rope = rope + " x" + rope_scale
        drafting = cfg.get("drafting") or ("mtp" if arg("--mtp") else None)
        if not drafting or drafting == "off":
            # Shape engines keep the draft layer in a sidecar key ("*_mtp" holds
            # the drafter's path, "*_mtp_mode" its switch) instead of the classic
            # "drafting" value: report the sidecar so the card does not say "off"
            # while the drafter runs. The app's "mtp": false switch and a mode of
            # "off" still win, exactly as the serve layer resolves them at start.
            if cfg.get("mtp") is not False:
                for k, v in cfg.items():
                    if k.endswith("_mtp") and isinstance(v, str) and v.strip() \
                            and str(cfg.get(k + "_mode") or "auto").lower() != "off":
                        drafting = "mtp"
                        break
        # NemoChonk: --dmtp5 names its draft shard (the DMTP-5 layer); the
        # launcher writes drafting "off" because --mtp is not the flag it uses.
        if (not drafting or drafting == "off") and arg("--dmtp5") and cfg.get("mtp") is not False:
            drafting = "dmtp5"
        kv = arg("--kv")
        if not kv:
            # NemoChonk takes its KV quantisation from the environment
            # (NCX_KV_TYPE=q8_0), never from the command line.
            envd = cfg.get("env") if isinstance(cfg.get("env"), dict) else {}
            kv = envd.get("NCX_KV_TYPE") or None
        facts = {
            "quant": quant,
            "max_context": int(mc) if mc and mc.isdigit() else None,
            "kv": kv,
            "rope": rope,
            "drafting": drafting,
            "spec": arg("--spec"),
            "idle_unload_s": cfg.get("idle_unload_s"),
            "reasoning_effort": cfg.get("reasoning_effort"),
            "sampling": cfg.get("sampling") or {},
            "vision": _vision_fact(arg, cfg),
        }
        # ux v8: keep the SAME key set for every model — missing entries stay
        # as None so the console renders one fixed row schema, never
        # "present on one card, absent on the next".
        _CFG_FACTS[self.cfg_path] = facts
        return facts

    def alive(self) -> bool:
        try:
            with config.OPENER.open(f"{self.base}/health", timeout=3):
                return True
        except HTTPError as e:
            return e.code in (401, 403)          # the API is up; it only wants the key
        except (URLError, OSError):
            return False

    def resident(self) -> bool | None:
        """True/False: is the model loaded; None: the backend is down or slow."""
        try:
            req = urlrequest.Request(
                f"{self.base}/v1/models",
                headers={"Authorization": f"Bearer {self.key}"} if self.key else {})
            with config.OPENER.open(req, timeout=5) as r:
                data = (json.loads(r.read() or b"{}") or {}).get("data") or []
        except (URLError, OSError, ValueError):
            return None
        for m in data:
            if m.get("id") == self.name:
                return ((m.get("status") or {}).get("value")) == "loaded"
        return False

    def last_request_at(self) -> float | None:
        """Strata's OWN idle-clock anchor (GET /v1/status activity.last_request_at):
        the engine refreshes it for activity the gateway never sees - a /load, a
        vision encode, an engine-side poke - so our last_fwd under-reports and the
        countdown would show an earlier clock-out than the engine keeps. Cached
        for RESIDENT_TTL_S: the console polls /router/backends every 2 s and this
        is a whole status document. None when the endpoint is absent (older engine,
        the stub) so the caller falls back to last_fwd."""
        now = time.monotonic()
        hit = _LAST_REQ_CACHE.get(self.cfg_path)
        if hit is not None and now - hit[0] < config.RESIDENT_TTL_S:
            return hit[1]
        val = None
        try:
            req = urlrequest.Request(
                f"{self.base}/v1/status",
                headers={"Authorization": f"Bearer {self.key}"} if self.key else {})
            with config.OPENER.open(req, timeout=5) as r:
                doc = json.loads(r.read() or b"{}")
            act = doc.get("activity") if isinstance(doc, dict) else None
            if isinstance(act, dict):
                raw = act.get("last_request_at")
                if isinstance(raw, (int, float)) and raw > 0:
                    val = float(raw)
        except (URLError, OSError, ValueError):
            val = None
        _LAST_REQ_CACHE[self.cfg_path] = (now, val)
        return val

    def vision_mode(self) -> str:
        """The vision capability as the model's own config declares it, without
        touching the engine: 'none' (no vision section), 'on-demand' (vision.elastic:
        the encoder starts with the first picture and stops after elastic_idle_s),
        or 'resident' (an encoder that lives and dies with the engine). Elastic is
        a different creature from resident - a two-state 有/无 would claim the encoder
        always holds VRAM under on-demand, which is false - so the console shows
        three. Read straight from the config file (offline-safe, like cfg_facts)."""
        try:
            with open(self.cfg_path, encoding="utf-8-sig") as f:
                cfg = json.load(f)
        except (OSError, ValueError):
            return "none"
        if isinstance(cfg, dict):
            args = [str(x) for x in (cfg.get("args") or [])]
            if "--vision" in args:
                mode = ""
                if "--vision-mode" in args:
                    i = args.index("--vision-mode")
                    mode = args[i + 1].lower() if i + 1 < len(args) else ""
                return "on-demand" if mode == "elastic" else "resident"
        vis = cfg.get("vision") if isinstance(cfg, dict) else None
        if not isinstance(vis, dict):
            return "none"
        return "on-demand" if vis.get("elastic") is True else "resident"

    def spawn(self) -> None:
        lock = _spawn_locks.setdefault(self.cfg_path, threading.Lock())
        if not lock.acquire(blocking=False):
            return                               # another thread is spawning it
        try:
            if self.alive():
                return
            if time.time() - self.last_spawn < config.SPAWN_COOLDOWN_S:
                return
            self.last_spawn = time.time()
            py = config.resolve_python()
            srv = config.server_py()
            if not os.path.isfile(srv):
                print("[router] cannot spawn %s: serve/server.py missing under %s "
                      "(v0.2.16 keeps it under <home>/terminal/serve/) - "
                      "Strata engine not found; set STRATA_HOME or gateway.json \"strata_home\" "
                      "(未找到 Strata 引擎，请配置 STRATA_HOME / gateway.json)"
                      % (self.name, config.strata_home()), flush=True)
                return
            if not py or not os.path.isfile(py):
                print("[router] cannot spawn %s: Strata python env missing - set STRATA_PYTHON "
                      "(looked for .venv under %s) (未找到引擎 Python 环境)"
                      % (self.name, config.strata_home()), flush=True)
                return
            # Foreground child: the backend shares this console, so its startup
            # narrator and engine lines stream into the same window as the
            # router's. winjob.contain ties it (and its engine, vision encoder,
            # everything it starts later) to this process's lifetime: whatever
            # ends the router - Ctrl+C, the window's X, taskkill, a crash - the
            # job's kill-on-close takes the whole tree with it.
            serve_cfg = self.cfg_path
            if config.engine_source() == config.ENGINE_SOURCE_COMPONENT:
                try:
                    serve_cfg = managed_config(self.cfg_path)
                    stamp = (config.engine_stamp() or {}).get("version")
                    print(f"[router] {self.name}: engine source \"component\" "
                          f"(store stamp {stamp}) - server.py resolves and "
                          f"verifies the package at start", flush=True)
                except (OSError, ValueError) as e:
                    print(f"[router] {self.name}: managed engine config failed "
                          f"({e}); the scanned config's own exe path is used",
                          flush=True)
            self.proc = subprocess.Popen(
                [py, srv, "--engine", "strata", "--config", serve_cfg,
                 "--host", "0.0.0.0", "--port", str(self.port),
                 "--api-key", self.key, "--lazy"],
                cwd=config.ROOT, stdin=subprocess.DEVNULL)
            from . import winjob as _winjob
            if not _winjob.contain(self.proc):
                print("[router] note: job-object tie-in unavailable here; "
                  "Ctrl+C / console close still stop the tree via the "
                  "signal handlers", flush=True)
            print(f"[router] spawned {self.name} on :{self.port} (lazy)", flush=True)
            events.revent("backend", f"{self.name} backend process started on :{self.port}")
        finally:
            lock.release()

    def engine_log_tail(self, chars: int = 1600) -> str:
        """When a serve wrapper stays up but its engine died, the engine's own
        log (the config's "log" path) holds the real reason. Return its last
        error-looking line for 502 bodies and the live feed; "" when there is
        nothing to surface. Never raises — diagnostics must not break requests."""
        try:
            with open(self.cfg_path, encoding="utf-8-sig") as f:
                log = (json.load(f) or {}).get("log")
            if not isinstance(log, str) or not log:
                return ""
            with open(log, "rb") as f:
                size = f.seek(0, 2)
                f.seek(max(size - chars, 0))
                raw = f.read().decode("utf-8", "replace")
        except (OSError, ValueError):
            return ""
        bad = [ln.strip()[:300] for ln in raw.splitlines()
               if re.search(r"not enough|no space left|cannot|failed|refus",
                            ln, re.I)]
        return bad[-1] if bad else ""

    def wait_alive(self, timeout: float) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.alive():
                return True
            time.sleep(2.0)
        return False

    GEN_PROMPT = {
        "zh": "你现在是特工台上的一名特工，代号 {me}。请以特工口吻做一次自我述职，"
              "展示在特工卡片上。只输出严格 JSON，不要任何其他文字："
              '{"tags": ["最多6个短标签，每个2-8字"], '
              '"dossier": "不超过65字（含标点）的第一人称特工述职"}。'
              "标签覆盖能力域与风格特征；述职讲能力与局限，不写营销话。",
        "en": "You are an operative codenamed {me} on the operative console. Deliver a "
              "first-person operative self-report for your card. Reply with strict JSON only: "
              '{"tags": ["up to 6 short tags"], "dossier": "a first-person self-report, '
              'at most 140 characters"}. Tags cover capability domains and style traits.',
    }
    GEN_PROMPT_OTHER = {
        "zh": "你是特工台的值班特工，代号 {me}。同僚特工 {subject} 不在位，无法自述。"
              "请根据它的代号、命名惯例与你对这类模型的了解，为它的特工卡片撰写第三人称档案；"
              "不确定的能力一律不写。只输出严格 JSON，不要任何其他文字："
              '{"tags": ["最多6个短标签，每个2-8字"], '
              '"dossier": "不超过65字（含标点）的第三人称特工档案"}。',
        "en": "You are the on-duty operative codenamed {me}. Your colleague {subject} is "
              "off post and cannot describe itself. From its codename, naming conventions and "
              "your general knowledge of such models, write its third-person card dossier; "
              "never claim abilities you are unsure of. Strict JSON only: "
              '{"tags": ["up to 6 short tags"], "dossier": "a third-person dossier, '
              'at most 140 characters"}.',
    }

    def gendossier(self, lang: str = "zh", subject=None) -> dict | None:
        """This resident model pens a dossier -> {tags, dossier}. No subject: an
        operative self-report. With a subject: the on-duty operative ghost-writes
        the card bio of a colleague that is off post (master's rule: one resident
        model is enough to generate for any card). None if the author can't
        answer — residency itself is judged up in the route, never probed here."""
        tpl = self.GEN_PROMPT_OTHER if subject is not None else self.GEN_PROMPT
        content = tpl.get(lang, tpl["zh"]).replace("{me}", self.name)
        if subject is not None:
            content = content.replace("{subject}", subject.name)
        txt = self._ask(content)
        if txt is None:
            return None
        tags, dossier = self._parse(txt, lang)
        if not tags and not dossier:
            return None
        return {"model": self.name, "tags": tags, "dossier": dossier}

    # ---- shared machinery behind gendossier / translate_en ----
    def _ask(self, content: str) -> str | None:
        """One non-streaming chat pass with the monologue switched off: a
        thinking model burns the whole budget on its own narration and dies at
        finish=length without ever emitting the JSON (master's 502 repro,
        2026-11-07) — skip the soliloquy in both dialects (engines disagree on
        which they honor), raise the budget, and dig the answer out of
        reasoning_content anyway if it insists on monologuing regardless."""
        body = {"model": self.name, "stream": False, "max_tokens": 650, "temperature": 0.8,
                "reasoning_effort": "none",
                "chat_template_kwargs": {"enable_thinking": False},
                "messages": [{"role": "user", "content": content}]}
        req = urlrequest.Request(
            f"{self.base}/v1/chat/completions", method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.key}"},
             data=json.dumps(body).encode())
        try:
            with config.OPENER.open(req, timeout=120) as r:
                msg = (json.loads(r.read() or b"{}").get("choices") or [{}])[0].get("message") or {}
                return msg.get("content") or msg.get("reasoning_content") or ""
        except (URLError, OSError, ValueError):
            return None

    @staticmethod
    def _parse(txt: str, lang: str):
        """Strict JSON in, (tags, dossier) out — six tags at most; the bio is
        clamped to what the card's three display lines can hold."""
        tags, dossier = [], ""
        m = re.search(r"\{.*\}", txt, re.S)
        if m:
            try:
                j = json.loads(m.group(0))
                dossier = str(j.get("dossier") or "").strip()
                t = j.get("tags")
                if isinstance(t, list):
                    tags = [str(x).strip() for x in t if str(x).strip()][:6]
            except ValueError:
                pass
        if not dossier:
            dossier = txt.strip()
        lim = 160 if lang == "en" else 80
        return tags, dossier[:lim]

    GEN_TRANSLATE = (
        "Translate the following Chinese operative report into idiomatic English "
        "for an operative card. Tags become short English labels (at most 3 words "
        "each); keep the bio natural and under 140 characters. Strict JSON only, "
        'no other text: {"tags": [...], "dossier": "..."}\nOriginal: {src}')

    def translate_en(self, src: dict) -> dict | None:
        """Pass two of generation (master, 2026-11-07): the English report is
        the SAME operative translating its own Chinese one — one voice, two
        tongues, not two different moods."""
        prompt = self.GEN_TRANSLATE.replace(
            "{src}", json.dumps({"tags": src.get("tags") or [],
                                 "dossier": src.get("dossier") or ""},
                                ensure_ascii=False))
        txt = self._ask(prompt)
        if txt is None:
            return None
        tags, dossier = self._parse(txt, "en")
        if not tags and not dossier:
            return None
        return {"model": self.name, "tags": tags, "dossier": dossier}

    def poke(self, timeout: float = 240.0) -> bool:
        """One-token inference to rewind the engine's own idle timer:
        cost is one decode step (unless the engine cold-loaded it meanwhile,
        which is exactly what waiting for this timeout covers)."""
        body = json.dumps({"model": self.name,
                           "messages": [{"role": "user", "content": "x"}],
                           "max_tokens": 1}).encode("utf-8")
        req = urlrequest.Request(self.base + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"},
                                 method="POST")
        if self.key:
            req.add_header("Authorization", "Bearer " + self.key)
        try:
            with config.OPENER.open(req, timeout=timeout) as r:
                r.read()
                ok = r.code == 200
        except (HTTPError, URLError, OSError):
            ok = False
        if ok:
            self.last_fwd = time.time()
        return ok

    def unload(self, timeout: float = 60.0) -> None:
        """Best effort: stop the engine to free RAM/VRAM. busy (409) is fine here:
        the load's own min_free_vram check + the router's retry catch it."""
        try:
            req = urlrequest.Request(
                f"{self.base}/unload", method="POST",
                headers={"Content-Type": "application/json",
                         "Authorization": f"Bearer {self.key}"}, data=b"{}")
            with config.OPENER.open(req, timeout=timeout) as r:
                print(f"[router] unload {self.name}: {r.status} {r.read()[:120]!r}", flush=True)
        except HTTPError as e:
            print(f"[router] unload {self.name}: HTTP {e.code}", flush=True)
        except (URLError, OSError) as e:
            print(f"[router] unload {self.name}: {e}", flush=True)
        invalidate_resident()
        events.note_intentional(self.name)


def scan_dirs() -> list[str]:
    """Config homes in trust order: the Strata install first (where setup.py
    writes), then the gateway ROOT (embedded installs, legacy copies). v0.2.16
    moved the install one level down under terminal/, so each home's terminal/
    subfolder is scanned too - AFTER the home itself, which keeps the old
    layout's higher trust when the same config sits in both places."""
    out, seen = [], set()
    homes: list[str] = []
    for d in (config.strata_home(), config.ROOT):
        homes.append(d)
        sub = os.path.join(d, "terminal")
        if os.path.isdir(sub):
            homes.append(sub)
    for d in homes:
        try:
            rp = os.path.realpath(d)
        except OSError:
            continue
        if rp not in seen:
            seen.add(rp)
            out.append(rp)
    return out


def scan_configs() -> dict[str, Backend]:
    """strata-*.json under the config homes (scan_dirs trust order) ->
    backends. Same model_name in two homes: the first-scanned (higher-trust)
    config wins, the other is skipped with a shadow notice. Ports: a config's
    own port (when it is not the router's) wins, else the saved mapping, else
    the next free backend port. The mapping is persisted so restarts keep the
    same ports."""
    saved: dict[str, int] = {}
    try:
        with open(config.PORTS_FILE, encoding="utf-8") as f:
            saved = {k: int(v) for k, v in (json.load(f) or {}).items()}
    except (OSError, ValueError):
        pass
    taken = {config.ROUTER_PORT}
    backends: dict[str, Backend] = {}
    entries = []
    claimed: set[str] = set()
    for d in scan_dirs():
        for path in sorted(glob.glob(os.path.join(d, "strata-*.json"))):
            base = os.path.basename(path)
            if re.search(r"\.bak|\.tmp|\.log|\.runtime", base):
                continue                               # .runtime = the managed spawn copies, never a backend
            try:
                with open(path, encoding="utf-8-sig") as f:
                    cfg = json.load(f)
                if not isinstance(cfg, dict) or not cfg.get("model_name"):
                    continue
            except (OSError, ValueError) as e:
                print(f"[router] skipping {base}: {e}", flush=True)
                continue
            name = cfg["model_name"]
            if name in claimed:
                print(f"[router] {base}: shadowed by a higher-trust config, "
                      f"skipped", flush=True)
                continue
            claimed.add(name)
            entries.append((path, cfg))
    for path, cfg in sorted(entries, key=lambda x: x[1]["model_name"]):
        name = cfg["model_name"]
        port = saved.get(name)
        own = cfg.get("port")
        if not port and isinstance(own, int) and own not in taken and own != config.ROUTER_PORT:
            port = own
        if not port:
            port = config.FIRST_BACKEND_PORT
            while port in taken:
                port += 1
        taken.add(port)
        backends[path] = Backend(path, cfg, port)
    with _lock:
        new_saved = {b.name: b.port for b in backends.values()}
        if new_saved != saved:
            try:
                with open(config.PORTS_FILE, "w", encoding="utf-8") as f:
                    json.dump(new_saved, f, indent=1)
            except OSError as e:
                print(f"[router] cannot save {config.PORTS_FILE}: {e}", flush=True)
    return backends


BACKENDS: dict[str, Backend] = {}


def rescan() -> int:
    """Re-read configs, keeping live process/spawn state for configs that stayed."""
    found = scan_configs()
    with _lock:
        for path, b in found.items():
            old = BACKENDS.get(path)
            if old is not None:
                b.last_spawn, b.proc = old.last_spawn, old.proc
        BACKENDS.clear()
        BACKENDS.update(found)
    _CFG_FACTS.clear()     # a hand-edited json must reach the card facts too:
                           # the cache is keyed by cfg_path, so keeping it across
                           # rescans would serve pre-edit facts forever (T3d)
    _LAST_REQ_CACHE.clear()  # same law for the engine's clock: a rescan must not
                             # trust a last_request_at read against the old config
    invalidate_resident()
    return len(BACKENDS)


_FP: dict = {"sig": None}


def fingerprint() -> str:
    parts = []
    for d in scan_dirs():
        try:
            for p in sorted(glob.glob(os.path.join(d, "strata-*.json"))):
                parts.append(f"{p}\x00{os.path.getmtime(p)}")
        except OSError:
            pass
    return "\n".join(parts)


def watch_scan() -> None:
    """Daemon thread: a hand-edited config lands or vanishes without a restart."""
    while True:
        time.sleep(float(os.environ.get("GW_SCAN_WATCH_S", "20")))
        try:
            fp = fingerprint()
        except Exception:
            continue
        if _FP["sig"] is not None and fp != _FP["sig"]:
            n = rescan()
            events.revent("backend", f"config change picked up: {n} model(s)")
        _FP["sig"] = fp
        try:                                # the recruit timeout tripwire
            from . import setup_wizard
            setup_wizard.timeout_check()
        except Exception:
            pass

_resident_cache: dict[str, tuple[float, bool | None]] = {}


def resident_of(b: Backend) -> bool | None:
    """b.resident() with a short cache: the webUI polls /metrics every second,
    and each answer costs a backend round trip."""
    now = time.monotonic()
    hit = _resident_cache.get(b.cfg_path)
    if hit is not None and now - hit[0] < config.RESIDENT_TTL_S:
        return hit[1]
    r = b.resident()
    _resident_cache[b.cfg_path] = (now, r)
    return r


_preferred: dict = {"name": None}       # 最近一次用户点名加载/卸载的模型（粘性）


def invalidate_resident() -> None:
    """状态刚被改变（load/unload/换装）: 丢掉 3s 驻留缓存，让跟随即时生效。"""
    _resident_cache.clear()


def cache_resident(b: Backend, value: bool | None) -> None:
    """Store a freshly-read residency answer, so the next any_resident() within
    the TTL window does not pay for another round trip - and never answers
    from a stale entry written mid-load."""
    _resident_cache[b.cfg_path] = (time.monotonic(), value)


def set_preferred(name: str | None) -> None:
    if _preferred["name"] != name:
        _preferred["name"] = name
        print(f"[router] preferred model: {name}", flush=True)
        events.revent("switch", "preferred model: " + str(name))


def preferred_backend() -> Backend | None:
    name = _preferred["name"]
    if not name:
        return None
    return next((b for b in BACKENDS.values() if b.name == name), None)


def any_resident() -> bool:
    return any(resident_of(b) is True for b in BACKENDS.values())


def default_backend() -> Backend | None:
    """无 model 字段请求的跟随顺序: 先跟驻留的模型（About/Monitor 说的是正在跑的引擎），
    再跟用户最近点选的模型（webUI 的 Load 按钮不再只能加载名字序第一档），
    最后回落名字序第一。"""
    ranked = sorted(BACKENDS.values(), key=lambda x: x.name)
    for b in ranked:
        if resident_of(b) is True:
            return b
    pref = preferred_backend()
    if pref is not None and pref.alive():
        return pref
    return next(iter(ranked), None)


def pick_backend(model: str | None) -> Backend | None:
    if model:
        for b in sorted(BACKENDS.values(), key=lambda x: x.name):
            if b.matches(model):
                return b
    return default_backend()


_busy: dict[str, dict] = {}    # model -> {"op","since"}: an in-flight load/unload.
                               # The gateway console draws its ring progress from here,
                               # so refreshing the page mid-load keeps the timer going.


def set_busy(name: str, op: str, phase: str | None = None) -> None:
    cur = _busy.get(name)
    since = cur["since"] if cur and cur["op"] == op else time.time()
    _busy[name] = {"op": op, "phase": phase, "since": since}


def clear_busy(name: str) -> None:
    _busy.pop(name, None)


def busy_info(name: str):
    b = _busy.get(name)
    if not b:
        return None
    return {"op": b["op"], "phase": b.get("phase"),
            "elapsed_s": int(time.time() - b["since"])}


_APPVER: dict = {}


def app_version() -> dict:
    """The Strata checkout's own tag, read once per gateway start."""
    if _APPVER:
        return _APPVER
    out = {}
    try:
        r = subprocess.run(["git", "-C", config.ROOT, "describe", "--tags"],
                           capture_output=True, text=True, timeout=6)
        if r.returncode == 0:
            out["version"] = r.stdout.strip().lstrip("v")
        r = subprocess.run(["git", "-C", config.ROOT, "log", "-1", "--format=%h"],
                           capture_output=True, text=True, timeout=6)
        if r.returncode == 0:
            out["commit"] = r.stdout.strip()
    except (OSError, ValueError):
        pass
    if not out.get("version"):
        # no git: fall back to the checkout's CMakeLists project version
        try:
            with open(os.path.join(config.ROOT, "CMakeLists.txt"), encoding="utf-8-sig") as f:
                m = re.search(r"project\(strata\s+VERSION\s+([0-9.]+)", f.read())
                if m:
                    out["version"] = m.group(1)
        except OSError:
            pass
    _APPVER.update(out)
    return _APPVER


def router_info() -> dict:
    """/router/info: the engine BUILD.json plus a per-backend /health snapshot.
    An embedded install reads the stamp from its own tree; v0.2.16 puts it under
    terminal/engine/, older installs at engine/ (a non-embedded deployment's
    launcher copies it into the gateway tree every start). engine_source
    "component" reads the component store's in-use package instead - the same
    resolution server.py does at spawn, minus the deep integrity checks."""
    build = None
    if config.engine_source() == config.ENGINE_SOURCE_COMPONENT:
        build = config.engine_stamp()
    else:
        for cand in ("terminal/engine/BUILD.json", "engine/BUILD.json", "BUILD.json"):
            p = os.path.join(config.ROOT, cand)
            if os.path.isfile(p):
                try:
                    with open(p, encoding="utf-8-sig") as f:
                        build = json.load(f)
                except (OSError, ValueError):
                    build = None
                break
    models = {}
    for b in sorted(BACKENDS.values(), key=lambda x: x.name):
        try:
            with config.OPENER.open(b.base + "/health", timeout=5) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            facts = b.cfg_facts()
            # The engine's /health is authoritative once it is up; before a lazy
            # engine has loaded, control <= 0.1.87 answers max_context 4096 for a
            # NemoChonk start (its ctx_flag list lacks --ctx) - fall back to the
            # config's own figure so the card never shows a false 4K.
            mc = d.get("max_context")
            if not mc:
                mc = facts.get("max_context")
            elif d.get("loaded") is False and isinstance(facts.get("max_context"), int) \
                    and facts["max_context"] > mc:
                mc = facts["max_context"]
            models[b.name] = {"alive": True, "max_context": mc,
                              "images": d.get("images"), "loaded": d.get("loaded"),
                              "vision_mode": b.vision_mode(),
                              "image_generation": d.get("image_generation"),
                              "cfg": facts}
        except (HTTPError, URLError, OSError, ValueError):
            models[b.name] = {"alive": False, "cfg": b.cfg_facts(),
                              "vision_mode": b.vision_mode()}
    from . import gpu_free
    st = gpu_free.settings()
    return {"build": build, "app": app_version(), "models": models, "port": config.ROUTER_PORT,
            "gpu_free_target_mib": gpu_free.effective_target(st),
            "gpu_free_urls": st["urls"]}
