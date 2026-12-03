#!/usr/bin/env python3
"""test_console_ctl.py — Phase 6: the sticky unified control bar.
K-series asserts the console ships ONE top bar (id="ctlbar") that carries
logo/title, language, theme, video group, external-VRAM bar, version,
GitHub link and the settings popover (API key + desktop-pet controls).
Pure static analysis — no server needed. Expect: ALL PASS."""
import io
import json
import os
import subprocess
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, "console", "index.html"), encoding="utf-8").read()
css = open(os.path.join(ROOT, "console", "style.css"), encoding="utf-8").read()
js = open(os.path.join(ROOT, "console", "app.js"), encoding="utf-8").read()

F = []
def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        F.append(name)

# ---- K1/K2: the bar exists and carries the VRAM strip ----------------------
ok('id="ctlbar"' in html, "K1 sticky control bar id=ctlbar present")
cs = html.find('id="ctlbar"')
_sp = html.find('id="setpop"')
ce = min(html.find("</header>", cs if cs >= 0 else 0),
         _sp if _sp >= 0 else 1 << 30)
bar = html[cs:ce] if cs >= 0 and ce > cs else ""
ok('id="gpuhold"' in bar, "K2 #gpuhold lives inside the control bar")

# ---- K3-K5: the bar stays short — lang + video hide inside the gear -------
ok('id="langbtn"' in html and 'id="langbtn"' not in bar,
   "K3 language toggle hidden inside the gear popover, not the bar")
ok('id="theme"' in bar, "K4 theme toggle #theme on the bar")
ok('id="seg-bg"' in html and 'id="vid-sound"' in html and 'id="seg-bg"' not in bar,
   "K5 video group inside the gear popover")

# ---- K6: version + GitHub link --------------------------------------------
ok('id="gwver"' in bar and "v__VERSION__" in bar,
   "K6 version chip uses the __VERSION__ placeholder")
ok('href="__GITHUB_URL__"' in bar and 'id="bar-gh"' in bar and 'target="_blank"' in bar,
   "K6 the GitHub mark rides the bar itself now (master's S5 call) — an icon, not a drawer")

# ---- K7: settings popover keeps pet controls; the API key moved to the bar ----
ok('id="setpop"' in html, "K7 settings popover #setpop present")
sp_i = html.find('id="setpop"')
sp = html[sp_i:sp_i + 2600] if sp_i >= 0 else ""
ok('id="key"' in sp and 'id="save"' in sp and 'id="key"' not in bar,
   "K7b token input+save live inside the gear popover")
ok(all(x in sp for x in ('id="key"','id="save"','id="langbtn"','id="seg-bg"','id="vid-sound"')),
   "K7e token + language + video all reachable from one gear")
ok('id="pet-toggle"' in sp, "K7c desktop-pet toggle in popover")
ok('id="pet-size"' in sp and 'min="80"' in sp and 'max="220"' in sp,
   "K7d pet size slider 80-220 in popover")

# ---- K8: css contract -------------------------------------------------------
ok("#ctlbar" in css and "position:sticky" in css and "backdrop-filter" in css,
   "K8 ctlbar sticky + blur in css")
ok("scroll-margin-top" in css, "K8b section scroll-margin in css")

# ---- K9: app.js wiring ------------------------------------------------------
ok('getElementById("langbtn")' in js, "K9a langbtn wired in app.js")
ok("stratagw.pet" in js and "stratagw.petsize" in js,
   "K9b pet prefs persisted under stratagw.* keys")
ok('getElementById("gwver")' in js and 'fetch("router/info")' in js,
   "K9c version chip pulls engine build from /router/info")
ok('id="setgear"' in html.replace('id="setpop"', 'id="setpop"', 1) or 'id="setgear"' in bar,
   "K9d gear button opens the popover")

# ---- K10: JS parses ---------------------------------------------------------
r = subprocess.run(["node", "--check", os.path.join(ROOT, "console", "app.js")],
                   capture_output=True, text=True)
ok(r.returncode == 0, "K10 app.js parses (node --check)" + ("" if r.returncode == 0 else " :: " + r.stderr[:200]))

print("ALL PASS" if not F else "FAILED: " + ", ".join(F))

i18njs = open(os.path.join(ROOT, "console", "i18n.js"), encoding="utf-8").read()

# ---- K11 (master review): page title is "Strata 网关 / Strata gateway" ----
ok("模型加载台" not in html and "model load console" not in html.lower(),
   "K11a no old tagline in index.html")
ok("<title>Strata 网关</title>" in html, "K11b html title is Strata 网关")
ok('"pg.title": "Strata 网关"' in i18njs and '"pg.title": "Strata gateway"' in i18njs,
   "K11c i18n pg.title zh/en")

# ---- K12 (ux v7): control scale 28px chips CJK-safe + a REAL settings gear ----
ok("height:24px" not in css, "K12a the 24px cages are gone")
ok("height:28px" in css and "white-space:nowrap" in css and "height:64px" in css,
   "K12b 28px chip scale + nowrap + fixed 64px acts row")
ok("M19.14,12.94" in html, "K12c proper settings gear (notched teeth path)")
ok("M12 8.5a3.5 3.5" not in html, "K12d the old blob gear is gone")

# ---- K13 (ux v8): architecture svg is data-driven, never hardcoded --------
ok("function archBox" in js and "function archLink" in js and "tw(title,12)" in js,
   "K13a box widths measured from title/subtitle text (CJK 1em, latin 0.58em)")
ok("LASTINFO" in js and "LASTGPU" in js and "renderArch(backends)" in js,
   "K13b arch reads live /router/info + VRAM snapshot, capped backend list")
ok("M450 186 C 560 196" not in html and "C 520 30, 620 24, 668 24" not in html,
   "K13c hardcoded diagram curves fully gone")
ok('id="archsvg"' in html and not re.search(r'<rect[^>]*class="dgn"', html),
   "K13d empty svg host only — boxes are painted at runtime")

# ---- K14: edit drawer slimmed to nick + palette + art upload ----
for bad in ("ed_nick_zh", "ed_nick_en", "ed_who_zh", "ed_sub_zh", "ed_style_zh",
            "ed_tags_zh", "ed_notes_zh", 'id="ed_art"', 'id="ed_accent"'):
    ok(bad not in html, "K14a form field removed: " + bad)
ok('id="ed_nick"' in html and 'type="color" id="ed_accentc"' in html
   and 'id="ed-swatches"' in html and 'id="ed-artup"' in html,
   "K14b single nick + color input + swatches + upload button")
ok("fe.nick_zh" not in i18njs and "fe.notes_en" not in i18njs,
   "K14c old bilingual form keys purged from word table")

# ---- K15 (ux v8): stacked cascade — on / n1 / n2, each deeper layer shows a
# WIDER strip, max three cards per screen, deeper ones enter as you flip ------
ok(".page.n1" in css and ".page.n2" in css and "transition:transform" in css,
   "K15a cascade layers on/n1/n2 css")
ok('"page on"' in js and '"page n1"' in js and '"page n2"' in js
   and '"page gone-r"' in js and '"page gone-l"' in js,
   "K15b setPage uses the cascade classes")
ok("--deck-peek" in css and "var(--deck-peek)" in css
   and "calc(var(--deck-peek) * 2)" in css,
   "K15c each deeper layer steps out one more strip (the shared --deck-peek token)")
ok("pointer-events:none}" in css and "pointer-events:auto;" in css
   and "#cards .page .card{margin:0 var(--deck-margin)}" in css,
   "K15i symmetric gutters (one shared --deck-margin) keep the side strips clickable")
ok(".pagesw" not in css and 'class="pagesw"' not in html, "K15d ghost-page stacking retired")
ok("--cardbg" in css and "var(--cardbg)" in css, "K15e opaque card background token")
ok("#cards" in css and "transition:height" in css and "deckHeight" in js,
   "K15f height-stable deck container")

# ---- K18 (ux v7): training flips the card; the standalone tuning desk is gone ----
ok('data-r="train"' in js and 'id="train-src"' in html and 'id="t-save"' in html
   and 'id="t-clear"' in html, "K18a train button + shared form holder")
ok('id="sec-settings"' not in html and 'seg-models' not in html and 'buildSeg' not in js,
   "K18b standalone tuning desk retired")
ok('openTrain' in js and 'closeTrain' in js and 'flipped' in js, "K18c flip plumbing")
ok('data-r="back"' in js and 'id="t-close"' in html, "K18d card back + resume button in the bottom row")
ok('collectSampling' in js and 'collectConfig' in js and '已保存' in js,
   "K18e one save for both zones + saved toast")
ok('.cback' in css and 'rotateY(180deg)' in css and 'backface-visibility' in css,
   "K18f flip css present")

# ---- K19 (ux v7): api key pinned to the control bar; monitor guides the missing key ----
ok('id="keychip"' in bar and '<input id="key"' not in bar,
   "K19a slim token status chip (not an input) on the bar")
ok('data-i18n-title="ui.keychipnote"' in bar and '"ui.keychipnote"' in i18njs,
   "K19a2 chip tooltip tells the user the token lives in the gear")
ok('id="mon-keycta"' in html and 'mon.keycta' in i18njs, "K19b monitor key CTA + i18n key")
ok('"页脚' not in js and "footer api key" not in js, "K19c stale footer-key wording gone")
ok('mon-keycta' in js and js.count("pollMetrics()")>=3, "K19d CTA wired + key save re-polls")
ok(".keyrow" in css and "flash" in css, "K19e popover key row css with focus flash")

# ---- K20 (ux v7): the desk pet shows by default (opt out via its menu or the gear) ----
ok('_p===null?true' in js, "K20a pet defaults ON when never toggled")
ok('catch(e){petOn=true}' in js, "K20b pet defaults ON even when storage is blocked")

# ---- K21 (ux v7): cardHTML must close its page div — pages that nest inside each
# other inherit ancestor transforms and the peek strips land off-screen ----
ok("</div></div></div>';" in js, "K21 cardHTML closes page div (no page nesting)")

# ---- K22 (master review v7): taller cards so full portraits show, comfortable back
# face: min-height floor, wider art column, contain + blurred fill backdrop, acts pinned ----
ok("min-height:660px" in css, "K22a card height floor 660px")
ok("grid-template-columns:330px minmax(0,1fr)" in css, "K22b art column widened to 330px")
ok("object-fit:contain" in css, "K22c portrait fully visible (contain, not cover)")
ok('class="artfill"' in js and ".artfill" in css, "K22d blurred backdrop fills letterbox area")
ok(".acts{margin-top:auto" in css or "margin-top:auto" in css, "K22e action row pinned to card bottom")

# ---- K16: accent is a free color (hex passthrough), not just q/s ----
ok("#[0-9a-fA-F]" in js, "K16a hex accent detection in app.js")

# ---- K17 (ux v7): dossier headline + denser four-group live rows, nothing clipped ----
ok('class="dtitle"' in js and 'class="dnick"' in js and 'class="dsub"' in js,
   "K17a headline hierarchy dtitle/dnick/dsub")
ok('"特工信息","DOSSIER"' in js, "K17b dossier headline via tt()")
for needle in ("info.cfg", "cfg.quant", "cfg.max_context", "cfg.kv", "cfg.rope",
               "cfg.drafting", "cfg.idle_unload_s", "cfg.reasoning_effort", "cfg.sampling"):
    ok(needle in js, "K17c row source wired: " + needle)
ok(".dhead" in css and ".dtitle" in css and ".dnick" in css and ".dsub" in css,
   "K17d headline css present")
ok("height:58px" not in css, "K17e tags fixed-height cage gone")
ok("height:3.32em" not in css and "-webkit-line-clamp:3" in css, "K17f prose flows 3 lines")
ok('.notes' not in css and 'class="notes"' not in js,
   "K17g card note micro-list retired in v9 (merged into the operative bio)")
ok('tt("开工"' in js and 'tt("下班"' in js and 'tt("特训"' in js and
   'tt("销卡"' in js and '"set.closebtn": "回岗"' in i18njs,
   "K25a buttons speak like operatives (开工/下班/特训/销卡/回岗)")
ok('cfg.reasoning_effort!=null?cfg.reasoning_effort:tt("default"' in js,
   "K25c unset reasoning renders as 'default', never a dash")
ok('#t-close{margin-left:auto' in css and 'getElementById("t-close")' in js,
   "K25d resume button sinks into the drill action row, bottom right")
ok('setGwConn' in js and 'id="gwbanner"' in html and 'e instanceof TypeError' in js,
   "K25e dead gateway shows a retrying banner, never a raw 'Failed to fetch'")
ok('if(entry.card){var c=entry.card;' in js and 'archBox(474,y,"be",c.nick,subs)' in js,
   "K25f renderArch unpacks dgBackends {card:...} wrapper — titles never 'undefined'")
_cf18=open(os.path.join(ROOT,"gw","config.py"),encoding="utf-8").read()
ok('"STRATA_ROUTER_PORT"' in _cf18 and "def router_port" in _cf18 and "return 18075" in _cf18
   and _cf18.count("18075")>=2 and '"18080"' not in _cf18,
   "K25g open-source default port is 18075 (env > gateway.json > default) — legacy 18080 never in config (master iron rule)")
ok("grid-template-columns:1fr 1fr" in css, "K17h two-column rows on wide screens")

# ---- K24 (ux v8): training page = drawers for every section + tag/bio edit
# + model-driven auto-generation gated on "model loaded" + art moved here ----
for _i in ('id="sect-tags"','id="sect-dossier"','id="sect-portrait"','id="sect-sampling"'):
    ok(_i in html and 'class="drw"' in html, "K24a drawer section present: " + _i)
ok('id="ed_tags"' in html and 'id="ed_lore"' in html and 'id="gen-meta"' in html
   and 'id="gen-hint"' in html, "K24b editable tags + bio + auto-generate button + hint")
ok("populateTrain" in js and "refreshGenGate" in js and '"router/gendossier"' in js
   and "collectCard" in js, "K24c train drawer fills from card, gen calls the gateway, save persists card meta")
ok("details.drw" in css and "[open]" in css, "K24d drawers collapse/expand via css")
ok('data-r="train"' in js and 'id="uploadart"' not in js,
   "K24e portrait tools left the card front — they live in the drawer now")

# ---- K26 (master review ux v10): action strip rebuilt — drill + clock-in on the
# left as one style family, status chip + timer ring on the right; fixed height;
# every card equalized so the rows never float up; save renamed; burn confirms;
# events above about; deck centered with symmetric peeks ----
_a = js.find('<div class="acts">'); _tr = js.find('data-r="train"')
_tg = js.find('data-r="toggle"'); _gr = js.find('class="actr"')
ok(_a > 0 and _a < _tr < _tg < _gr,
   "K26a acts order: drill+clock-in group left, status+ring group right")
ok('.actr{margin-left:auto' in css and '.ring{display:none' in css,
   "K26b right group pinned by .actr; ring no longer self-margined")
ok("height:64px" in css and "height:40px" in css and "min-height:56px" not in css,
   "K26c fixed 64px action strip with unified 40px controls")
ok('ps[j].style.height=mx+"px"' in js, "K26d cards equalized to deck max height")
ok('id="t-close"' in html and 'getElementById("t-close")' in js,
   "K26e resume wired in the drill page bottom row")
ok("back-close" not in js and "back-close" not in css and "back-close" not in html,
   "K26f the floating sticky resume button is gone entirely")
ok('"set.saveall": "保存"' in i18njs and '"set.saveall": "Save"' in i18njs
   and 'id="t-save" data-i18n="set.saveall">保存<' in html,
   "K26g file-it renamed to plain 保存/Save (it is a save, not a risk action)")
ok('askDlg(tt("销卡"' in js and "再点一次确认" not in js,
   "K26h burn card confirms through a page-styled dialog spelling out the consequence")
ok(html.find('id="sec-monitor"') < html.find('id="sec-dyn"') < html.find('id="sec-about"'),
   "K26i events moved up, about sits at the bottom")
ok("max-width:76ch" not in css and "max-width:74ch" not in css,
   "K26j hero/lead no longer width-capped below the other sections")
ok("--deck-margin:84px" in css and "--deck-peek:28px" in css,
   "K26k deck centered: symmetric gutters + layered peeks, all from tokens")
# the reported bug: the 3rd card ran past #cardwrap{overflow:hidden}; and the
# phone rule used to retune ONLY the main card, sliding n1 behind it
ok("--deck-margin:14px" in css and "--deck-peek:6px" in css,
   "K26l every breakpoint retunes the deck tokens (phone slack)")
ok(css.count("#cards .page .card{margin:0 var(--deck-margin)}") >= 3,
   "K26m the gutter rule is shared by on/n1/n2 at every breakpoint")

# ---- K27 (flicker annihilation): 2s polling must not repaint anything unless
# the content actually changed; rebuilds are signature-gated, DOM writes are
# diff-gated, banner + fx canvas never strobe under model load ----
ok('if(dl._h!==h){dl._h=h;dl.innerHTML=h;' in js,
   "K27a live spec rows rewritten only when changed")
ok('g.getAttribute("data-sig")===asig' in js and 'g.setAttribute("data-sig",asig)' in js,
   "K27b architecture svg rebuilt only on data/language change")
ok('if(mt._h!==mh){mt._h=mh;mt.innerHTML=mh}' in js,
   "K27c monitor tile grid rewritten only on change")
ok('if(tb._h!==rh){tb._h=rh;tb.innerHTML=rh}' in js,
   "K27d request table rewritten only on change")
ok('if(chip._c!==ccls){chip._c=ccls;chip.className=ccls}' in js
   and 'chip.className="";det.textContent=""' not in js,
   "K27e monitor chip class never wiped and re-added — transition strobe killed")
ok("LANG!==appliedLang" in js and "appliedLang=LANG" in js,
   "K27f full i18n sweep runs on language change, not every poll")
ok("okrun>=2" in js, "K27g gateway banner clears only after two clean polls — never flaps")
ok("now-lastFrame<FRAME" in js and "document.hidden" in js,
   "K27h fx canvas capped ~30fps and paused when the tab is hidden")
ok("function setTxt" in js, "K27i text writes diff-gated through one helper")

# ---- K28 (master review v10b): pet chat must be clearable; the top VRAM chip
# speaks about THIS card with honest numbers, bar = real free VRAM ----
ok('id="pc-new"' in html and 'getElementById("pc-new")' in js and
   'chatMsgs=[];renderChatLog()' in js,
   "K28a new-chat button clears the pet chat log")
ok('"pet.newchat"' in i18njs and 'data-i18n-title="pet.newchat"' in html,
   "K28b new-chat tooltip localized")
ok('"gpu.name": "显存占用"' in i18njs and '"gpu.name": "VRAM use"' in i18njs
   and '>外部显存</span>' not in html,
   "K28c top-bar label is 显存占用 — the ambiguous 外部显存 wording retires from the bar")
ok('tt("未运行"' not in js
   and 'bar.style.width="100%";return}' not in js
   and 'LASTGPU=c.running?{free:free,total:total}:null;' in js,
   "K28d no fake full bar when the holder is off: real smi numbers drive it; arch keeps holder-only data")
ok('data-i18n-title="gpu.holdtit"' in html and '"gpu.holdtit"' in i18njs,
   "K28e the strip explains in its tooltip what the bar actually measures")

# ---- K29 (master review v10.1): drill-page cosmetics + lexicon sweep ----
_ti=html.find('id="sect-tags"'); _de=html.find("</details>", _ti)
ok(_ti>0 and 'id="gen-meta"' in html and html.index('id="gen-meta"')>_de
   and html.index('id="gen-meta"') < html.index('id="t-save"'),
   "K29a auto-generate left the tags drawer — it sits on the action row, ahead of Save")
ok(html.index('id="gen-hint"') > _de, "K29b the gen hint travels with its button")
ok('.poprow{display:flex' in css and '#ed-artname{' in css,
   "K29c portrait row is a real flex row — the filename no longer crowds the buttons")
ok('rows="8"' in html and "min-height:170px" in css,
   "K29d the bio textarea shows an 80-150-char dossier without hiding the tail")
ok("先点卡片上的载入" not in js and "先载入再点" not in js,
   "K29e operative lexicon: auto-generate hints never fall back to 载入")

# ---- K30 (master's bug hunt): 409 conflation triaged honestly + adopt-confirm ----
rg=open(os.path.join(ROOT,"gw","routes.py"),encoding="utf-8").read()
bk=open(os.path.join(ROOT,"gw","backends.py"),encoding="utf-8").read()
ok("no operative is resident" in rg and "engine isn" in rg
   and "self._json(503," in rg and "self._json(502," in rg and "self._json(409," in rg,
   "K30a the generate route tells three truths apart: off-post 409, engine silent 503, no answer 502")
ok("time.sleep(1.2)" in rg, "K30b a silent probe earns one patient re-probe before 503 — engines flap mid-task")
ok("if self.resident() is not True:" not in bk,
   "K30c residency is judged once, at the route — no second hidden gate inside the backend")
ok("rj[0]===503" in js and "rj[0]===502" in js,
   "K30d each truth gets its own words client-side, and the button re-arms for a retry")
ok('askDlg(tt("自述出炉"' in js and "tg.value=(cur.tags||[]).join" in js and "lo.value=cur.dossier" in js,
   "K30e the generated profile waits for the user\u0027s OK before touching the fields — Cancel keeps them as-is")

# ---- K31 (master, 2026-11-07 round 2): operative-flavored prompts, ghost-writer, styled dialog, theme sweep, launcher ----
_cmdp=os.path.join(ROOT,"strata-gw.cmd")
ok(os.path.isfile(_cmdp), "K31a the repo ships strata-gw.cmd — the launcher everyone keeps re-inventing")
_ct=open(_cmdp,encoding="utf-8",errors="replace").read()
ok("taskkill /F /T" in _ct and "Get-NetTCPConnection" in _ct and "(Get-Location).Path" in _ct,
   "K31b the launcher sweeps its own old process tree (tree-kill via taskkill) and frees the port before starting — scoped to its own folder, a router living elsewhere never bleeds")
ok("特工" in bk and "GEN_PROMPT_OTHER" in bk and "{subject}" in bk,
   "K31c both prompts speak operative: a self-report, and a ghost-write brief for an off-post colleague")
ok("[:6]" in bk and "dossier[:lim]" in bk,
   "K31d six tags at most, and the bio is clamped to what the card's three display lines can hold")
ok("x.alive()" in rg and "no operative is resident" in rg,
   "K31e generation needs only ONE resident operative on the deck — any card's button then writes that card's bio")
ok("function askDlg" in js and 'id="gw-dlg"' in html and "confirm(tt(" not in js,
   "K31f every confirmation runs through one page-styled dialog — zero native browser popups left")
ok('askDlg(tt("自述出炉"' in js and "saveTrain" in js and "直接写入卡片" in js,
   "K31g the self-portrait dialog writes into the card on the spot when confirmed — tweak-first and discard are the other two doors")
ok("anyLive" in js and "由值班同事代笔" in js,
   "K31h the gate lights up whenever anyone is on post, and the hint says who will hold the pen")
ok("accent-color:var(--ac,var(--q))" in css and "scrollbar-color" in css
   and "background:linear-gradient(135deg,var(--ac,var(--q))" in css,
   "K31i sliders, the drill-page scrollbar and the primary buttons all follow the palette the user picked in the tag drawer")

# ---- K32 (master repro 2026-11-07: 502 on BOTH cards — the thinker ate the whole budget) ----
ok('"enable_thinking": False' in bk and '"reasoning_effort": "none"' in bk,
   "K32a the self-report ask tells the engine to skip the soliloquy — both switches, engines disagree on which they honor")
ok('"max_tokens": 650' in bk, "K32b the budget outgrew 420 — a thinking model spent it all on thinking and died at finish=length")
ok('msg.get("content") or msg.get("reasoning_content")' in bk,
   "K32c if the engine monologues anyway, the parser still digs the JSON out of the reasoning")

# ---- K33 (master 2026-11-07): one click, both tongues ----
ok("author.translate_en(g1)" in rg and 'langs["zh"]' in rg,
   "K33a master's order of 2026-11-07: pass two translates the Chinese report — English is born from Chinese, not a second muse")
ok("GEN_TRANSLATE" in bk and "Translate the following Chinese operative report" in bk,
   "K33f the English pass carries a translation brief, not a fresh self-report prompt")
ok('g2 = author.gendossier("en", subject=subject)' in rg,
   "K33g if the Chinese pass alone falls over, the author still tries English on its own — one empty slot is better than a 502")
ok("genPend" in js and "t[other]=genPend.tags[other]" in js and "l[other]=genPend.lore[other]" in js,
   "K33b saving merges the language nobody edited from the generation — the English view stops showing Chinese")
ok("t.zh=o.slice()" in js and "t.en=o.slice()" in js,
   "K33c legacy flat tags seed both slots before the merge, so old cards never lose content")
ok('tt("中文标签："' in js and 'tt("英文档案：","English bio: ")' in js,
   "K33d the confirm dialog shows all four sections, labeled in the UI's language")

ok("rj[1].tags?{zh:{tags:rj[1].tags" in js,
   "K33e a half-updated pairing (new page, old backend) still renders the legacy single-tongue reply instead of blanks")

# ---- K34 (UI refresh S1): the token layer — font, status ladder, light palette ----
ok('@font-face' in css and 'jbmono-latin.woff2' in css,
   "K34a a local @font-face carries the numeric font — no CDN, the box stays offline")
ok('https://' not in css and 'http://' not in css,
   "K34b negative pin: the stylesheet references no remote source")
ok('--font-num' in css and css.count('var(--font-num)') >= 6,
   "K34c the numeric typeface ships as a token and feeds the data elements")
ok(all(t in css for t in ('--warn:', '--na:')) and 'var(--warn)' in css and 'var(--na)' in css,
   "K34d the status ladder has four rungs (--ok/--warn/--err/--na) and they are consumed")
_l = css.find('html[data-theme=light]{')
_lb = css[_l:css.find('}', _l)] if _l >= 0 else ""
ok(_l >= 0 and all(t in _lb for t in ('--q:', '--s:', '--ok:', '--warn:', '--err:', '--muted:', '--line:')),
   "K34e light is a standalone palette — brand, status and neutrals re-inked, not an inversion")
ok(':focus-visible' in css, "K34f visible keyboard focus exists on the page")
ok('html[data-theme=light] .cfback{' in css,
   "K34g the card's flipped back re-inks for light instead of keeping a hardcoded dark skin")
_font = os.path.join(ROOT, "gw-assets", "jbmono-latin.woff2")
with open(_font, "rb") as _ff:
    _magic = _ff.read(4)
ok(_magic == b"wOF2",
   "K34h the shipped font blob is a real woff2 — served locally, no download step exists to fail")
ok(os.path.isfile(os.path.join(ROOT, "gw-assets", "LICENSE-JetBrainsMono.txt")),
   "K34i the OFL license ships beside the font")

# ---- K35 (UI refresh S2): component layer — bands, honest empties, bar truth ----
ok('class="mband"' in js and '.mband{' in css,
   "K35a the twelve tiles are read in named semantic bands, not one soup")
ok('class="t-empty"' in js and '.t-empty' in css,
   "K35b an empty request table says so — fake dash rows no longer mime a breakage")
_g = html[html.find('id="gpuhold"'):]
_g = _g[:_g.find('</div>')]
ok('id="gfree"' not in _g and 'id="gforce"' not in _g and 'id="gpubtns"' in html,
   "K35c the top bar pill only reads out; the yield-VRAM actions stand outside it")
_k5d = re.search(r"#gpuhold \.bar i\{([^}]*)\}", css)
ok(_k5d and "width:0" in _k5d.group(1),
   "K35d the VRAM pill bar opens empty — a detecting state must not look like a full card")
ok('class="tick"' in js and '.pbar .tick' in css,
   "K35e the RAM rail carries its hot-level tick where the number only said it")
ok('pbar none' in js and '.pbar.none' in css,
   "K35f waiting-for-data rails read as hatched grey, never as colored full")
_i18 = open(os.path.join(ROOT, "console", "i18n.js"), encoding="utf-8").read()
ok("KV 复用 tok" in _i18 and "生成 tok" in _i18 and "gen tok" in _i18 and "reused tok" in _i18,
   "K35g the request table headers carry their units in both tongues")

# ---- K36 (UI refresh S3): health summary strip — one verdict, flagged items,
# freshness. The twelve tiles answer "what"; this answers "should I worry". ----
ok('id="mon-health"' in html and 'role="status"' in js,
   "K36a an at-a-glance health verdict sits under the monitor state bar, announced politely")
ok("HTEMP=90" in js and "HRAM=95" in js and "HPOW=95" in js,
   "K36b the worry thresholds (degC / RAM % / power % of cap) are named constants, not buried magic")
_hb = re.search(r"\.hbadge\.h-ok\{([^}]*)\}", css)
_hw = re.search(r"\.hbadge\.h-warn\{([^}]*)\}", css)
_ha = re.search(r"\.hbadge\.h-alarm\{([^}]*)\}", css)
ok(_hb and _hw and _ha and "var(--ok)" in _hb.group(1) and "var(--warn)" in _hw.group(1)
   and "var(--err)" in _ha.group(1) and "#mon-health" in css,
   "K36c the badge rides the same status ladder as everything else (ok/warn/alarm)")
ok(_i18.count('"mon.h.tit"') == 2,
   "K36d the strip explains its own thresholds in both tongues via one i18n title")
ok("h._v!==vs" in js and "ag._t!==at" in js,
   "K36e the verdict re-inks only when it changes; the ageing text is a lone textContent tick, never a repaint")
ok("MONTS=Date.now()" in js and "Math.round((Date.now()-MONTS)/1000)" in js,
   "K36f freshness is measured from the last good /metrics tick, never assumed")

# ---- K37 (UI refresh S4): the three small honesty cuts — copyable endpoint,
# the idle policy's edit door beside its read-out, and "—" that says which no. ----
ok('id="set-pcopy"' in html and 'cpText("http://127.0.0.1:"' in js,
   "K37a the settings port row hands over the OpenAI base_url in one click")
ok('execCommand("copy")' in js and "navigator.clipboard" in js,
   "K37b copy works on plain-LAN http too — clipboard API first, execCommand keeps the fall")
ok('data-act="copyport"' in js and 'data-act="cfgjump"' in js,
   "K37c the card spec lines carry their own doors: copy the port, edit the idle policy")
ok('class="sdim"' in js and "没在看" in js,
   "K37d a live figure not being watched admits 没在看 — the lone dash no longer shrugs")
ok(".crow.hl" in css and ".sdim" in css,
   "K37e the jump lands visibly (highlighted row) and the not-watched note reads calm")
ok("CFGFLASH" in js and 'closest(".crow")' in js and 'scrollIntoView({behavior:"smooth",block:"center"})' in js,
   "K37f cfgjump opens the config drawer and lands the eye on the ROW that owns the key (scroll + timed highlight; focus attempted but not asserted)")
ok(js.count("paintHomePort();wireSetHomePort()") == 2,
   "K37g the ⚙ gear itself wires the port/home controls — the panel was dead when opened that way")

# ---- K38 (#29, monitor parity): the four band groups are retired as grouping; the
# wall reads in the engine's own order, one auto-fit grid per band, with no divider
# and no proportional row split. Band names stay in the markup as per-band headers
# drawn visually hidden, so an accessible reader still hears the group. The model
# card keeps its own two labelled groups - mrow survives there, by design.
ok('section class=\"mgrp\"' in js and 'div class="mband"' in js,
   "K38a the wall assembles as band sections carrying their headers, not group rows")
ok('function bandWall(by)' in js
   and 'grid-template-columns:repeat(4,minmax(0,1fr))' in css,
   "K38b every band shares the same 4-up grid - no proportional widths, no 1px divider")
ok(not re.search(r"class=[\"']mdiv", js) and not re.search(r"class=[\"']mdiv", css)
   and ".mdiv{" not in css and ".mrow{" not in css,
   "K38c the divider and the group-row wrapper are gone from code and sheet alike")
_k38d = re.search(r"BANDS=\[(.*?)\]\s*;", js, re.S)
ok(_k38d is not None and "inference" in _k38d.group(1), "K38d the BANDS table is readable to the pin")
_k38e = [x for x in ("inference", "GPU & VRAM", "host") if x in (_k38d.group(1) if _k38d else "")]
ok(_k38e == ["inference", "GPU & VRAM", "host"],
   "K38e the wall keeps the engine order and three rows that each fill a 4-up line")

ok('.mband{position:absolute;width:1px' in css,
   "K38f band names stay in the markup, visually hidden - the group is spoken, not drawn")


# ---- K39 (master's S5 note): settings drawers — one shape language, honest
# compact prose, and the one-line GitHub drawer retires to a top-bar icon. ----
ok('id="bar-gh"' in html and 'id="set-git"' not in html,
   "K39a the GitHub drawer retires; the mark rides the top bar's tail where eyes already sweep")
_seg = re.search(r"\n\.seg\{([^}]*)\}", css)
_tbtn = re.search(r"\n\.tbtn,\.verchip\{([^}]*)\}", css)
ok(_seg and "999px" not in _seg.group(1) and "var(--r-" in _seg.group(1)
   and _tbtn and "99px" not in _tbtn.group(1) and "var(--r-" in _tbtn.group(1),
   "K39b one radius language across the drawers — pills and rectangles stop competing")
ok('#setpop input[type=text]' in css or '#setpop .poprow input' in css,
   "K39c every field in the drawers wears the house frame — no bare browser-default inputs sneak in")
ok("不认名字。挪位置二选一" in _i18 and "改完重启网关才生效" in _i18,
   "K39d the drawer prose says what it means in half the breath, in both tongues")
ok("不认文件夹名" not in _i18 and "端口改动下次启动网关才生效" not in _i18,
   "K39e the old winded wordings are gone, not parked in a corner")

# ---- K40 (master's S5 tail note): the dark settings popover was a stack of
# semi-transparent veils — 66% over page text, then 60% of that, then 50%. ----
_pop = re.search(r"#setpop\{([^}]*)\}", css)
_sec = re.search(r"#setpop \.sec\{([^}]*)\}", css)
_drw = re.search(r"details\.drw\{([^}]*)\n[^}]*\}", css)
ok(_pop and "background:var(--pop)" in _pop.group(1),
   "K40a the popover paints on a dedicated opaque panel token, not the page's translucent card veil")
_rootm = re.search(r":root\{(.{0,900})", css, re.S)
_lightm = re.search(r"html\[data-theme=light\]\{([^}]*)\}", css)
ok(_rootm and _lightm and "--pop:" in _rootm.group(1)
   and all(re.search(r"--pop[a-z]*:#[0-9a-fA-F]{3,8};", b) for b in (_rootm.group(1), _lightm.group(1))),
   "K40b both themes define the popover stack as solid hex colours — no rgba veil sneaks back in")
ok(_sec and _drw and "transparent" not in _sec.group(1) and "transparent" not in _drw.group(1),
   "K40c the inner drawer levels step lighter/darker on solids instead of stacking more transparency")
_i = css.find("#setpop .poprow input[type=password]")
_b = css.find("#setpop .poprow button{")
ok(_i >= 0 and _b >= 0
   and "var(--card)" not in css[_i:_i+320] and "var(--popfield)" in css[_i:_i+320]
   and "var(--card)" not in css[_b:_b+220] and "var(--popsec)" in css[_b:_b+220],
   "K40d fields and buttons inside the popover sit on solid pop tokens too — no var(--card) veil survives a level deeper")

# ---- T7 (v0.2): the orphan card's grey state points the way; the burn-card
# button's orphan-only visibility is load-bearing (master's zero-delete rule) --
ok('tt("未入册","not enrolled")' in js, "T7a orphan labels read 未入册, not 未安装")
ok("未安装" not in js and "未安装" not in html, "T7b the old 未安装 wording is gone from the console")
ok('del.style.display=(!b&&m)?' in js, "T7c burn-card keeps its orphan-only visibility logic")
ok('del.style.display=m?' not in js, "T7d negative pin: delete never reaches normal cards")
ok('data-r=orphanguide' in js, "T7e orphan cards carry the 未入册 guide line in cardHTML")

# ---- T9 (v0.2): the recruit entry + first-run onboarding checklist ---------
ok('id="addrow"' in html and 'id="gw-add"' in html, "T9a the recruit entry row lives under the deck")
ok('data-i18n="add_op"' in html, "T9b the entry button goes through the i18n word source")
ok('function openOnboard(' in js, "T9c the onboarding checklist renderer exists")
ok('openOnboard()' in js, "T9d zero-card users land on the checklist instead of a blank deck")
ok('qs("router/onboard' in js and 'router/onboard?check=1' in js,
   "T9e the checklist pulls /router/onboard and fires ?check=1 on demand")
ok('function openWiz(' in js, "T9f the recruit wizard entry exists (shell until T10, page must run)")

# ---- T10 (v0.2): the three-step full-screen recruit wizard ------------------
ok('ov.id="wiz"' in js and "wiz-steps" in js, "T10a full-screen wizard layer with a three-step bar")
ok("router/setup/models" in js, "T10b the wizard reads the live catalog (setup/models)")
ok("famcard" in js and "tiercard" in js, "T10c split columns: family cards left, tier cards right")
ok('tt("尝鲜","experimental")' in js, "T10d preview families carry the experimental badge")
ok('"32768"' in js and '"1048576"' in js and "k8v4" in js and '"fp16"' in js,
   "T10e step2 params: context presets + the full kv set (no raw args)")
ok('tt("本地 GGUF 目录","local GGUF dir")' in js and 'tt("数据目录","data dir")' in js,
   "T10f local gguf/data dir inputs live in step2")
ok(not re.search(r"退役|卸载模型|uninstall", js + html + css, re.I),
   "T10g zero-delete vocabulary guard (the feature does not exist)")

# ---- T11 (v0.2): live enroll view + top chip + the 重新入册 badge ----------
ok('id="wizchip"' in html and "router/setup/status" in js,
   "T11a the top bar chip exists and status polling is wired")
ok("rebadge" in js and 'tt("重新入册","recruit again")' in js,
   "T11b failed history raises the retry badge with the 重新入册 label")
ok("forgeNow" in js, "T11c done feeds forgeNow - the T12 flip animation data source")
ok('id="wiz-log"' in js and "wizpill" in js, "T11d step3 renders the terminal-style live log with a status pill")

# ---- T12 (v0.2): new-card flip + the disk map inside the gear -------------
ok("facedown" in js and "forgeNow.has" in js,
   "T12a freshly enrolled cards spawn face-down driven by forgeNow")
ok(".card.facedown .cbody" in css and "cfback" in css,
   "T12b the face-down spawn reuses the cback 3D mechanism with a forging watermark")
ok('id="dsk"' in html and "renderDisk" in js and "router/disk" in js,
   "T12c the gear drawer carries the read-only disk map, loaded lazily on open")
_db=js.split("function renderDisk",1)[1].split("\n}",1)[0] if "function renderDisk" in js else ""
ok("1e9" in _db and "1073741824" not in _db and "1024" not in _db,
   "T12d disk-map sizes use the 10^9 website GB convention (the legacy VRAM gbf stays binary - different industry, out of scope)")
ok('tt("共享"' in js and "used_by" in js and 'tt("路径找不到"' in js,
   "T12e shared packs get the 共享 annotation and dangling paths get flagged")

# ---- T13 (v0.2): i18n full-pair + whole-repo self-check guards -------------
import json as _json
try:
    _m = _json.loads(i18njs[i18njs.index("{"):i18njs.rindex("}") + 1])
except Exception:
    _m = {}
ok(_m.get("zh") and set(_m.get("zh", {})) == set(_m.get("en", {})),
   "T13a i18n zh/en key sets are exactly equal - every string ships as a pair")
ok(not re.search(r"[^.a-zA-Z]confirm\s*\(", js + html),
   "T13b zero native confirm() in the console - askDlg owns every verdict")
ok(not re.search(r"com" + r"fy", js + html + css + i18njs, re.I),
   "T13c zero legacy brand word anywhere in the console trio+table")

# ---- T20 (field feedback): anti-overflow, tune grid, setpop scroll+drawers,
#      disk map relocated to the About section with paging + per-model drawers
import re as _re2
def _rule(name):
    m=_re2.search(r"\."+_re2.escape(name)+r"\{([^}]*)\}", css)
    return m.group(1) if m else ""
_m=_re2.search(r"#setpop\{([^}]*)\}", css)
_setpop=_m.group(1) if _m else ""
_m=_re2.search(r"\.famcard,\.tiercard\{([^}]*)\}", css)
ok("line-clamp" in css and css.count("text-overflow:ellipsis")>=2 and _m and "overflow:hidden" in _m.group(1),
   "T20a wizard cards clamp long copy - line clamps, ellipsis, hidden overflow")
ok("white-space:nowrap" in _rule("wstep") and "text-overflow:ellipsis" in _rule("wstep"),
   "T20b step-bar labels can never wrap out of their pills")
ok("max-height" in _setpop and "overflow-y:auto" in _setpop,
   "T20c the gear popover scrolls - nothing hides below the fold")
_m=_re2.search(r'id="setpop".*?</header>', html, _re2.S)
_sp=_m.group(0) if _m else ""
ok("dsk" not in _sp and _sp.count('<details class="drw"')>=3,
   "T20d the settings popover dropped the disk map and folds into drawers")
ok(html.count('id="dsk"')==1 and 'id="dsk-nav"' in html and "sec-about" in html[:html.index('id="dsk"')],
   "T20e the disk map now lives inside the About section, exactly once")
_r=js[js.index("function dkPaint"):js.index("function dkPaint")+1800]
ok("<details" in _r and "<summary" in _r,
   "T20f every mapped model renders as its own drawer inside the disk card")
ok("DKPAGE" in js and "dsk-nav" in js,
   "T20g the disk card pages through models instead of one endless column")
ok("wiz-tune" in js and "wiz-sum" in js and "wiz-prms" in js,
   "T20h step 2 is a designed two-zone grid, not a left rail over blank space")
ok(".wiz-tune{" in css and ".wiz-sum{" in css and ".wiz-prms{" in css,
   "T20i the tune grid, its summary rail and the param grid all have skins")
ok("wizTier" in js,
   "T20j the summary rail reads real tier numbers (download/RAM/Arena), not guesses")
_m=_re2.search(r"function dkPaint.*?\n}\n", js, _re2.S)
ok(bool(_m) and "1e9" in _m.group(0) and "1073741824" not in _m.group(0),
   "T20k relocated disk map keeps the 10^9 website GB convention")

# ---- T21: About section = one wide card, two pages sliding into view,
#      engine dossier and disk map never share the screen
ok(html.count('inf-card wide')==1 and 'class="inftrack"' in html and 'class="infpages"' in html
   and html.index('id="dsk"')>html.index('inftrack'),
   "T21a engine page and disk page live in ONE wide card as a sliding track")
ok(".inftrack{" in css and "transition:transform" in css and "flex:0 0 100%" in css and "overflow:hidden" in _rule("infpages"),
   "T21b the slide has a real animated transform, pages sized to the card")
ok("INFPG" in js and "infPaint" in js and "translateX(-" in js,
   "T21c page flips ride one state var and repaint by transform")
ok('data-ip="0"' in html and 'data-ip="1"' in html and "about.tab.eng" in i18njs and "about.tab.disk" in i18njs,
   "T21d tabs exist with i18n keys for both pages (zh/en pair guaranteed by T13a)")
ok(html.count('id="dsk"')==1 and "dsk-nav" in html,
   "T21e the relocated disk card keeps its single mount point and pager rail")

# ---- T22: the onboarding page can find the engine itself, or be pointed at it
ok('id="onb-detect"' in js and 'id="onb-hpath"' in js and 'id="onb-hset"' in js
   and "router/home/probe" in js and 'router/home"' in js,
   "T22f the not-found row carries both routes: one-click search and manual point-at-it")
ok(".onb-act{" in css and "onb-hmsg" in css,
   "T22g the home-finding row has its own skin and a message slot")

# ---- T23: gear popover hosts the engine-home finder AND the router port knob
_m=_re2.search(r'id="setpop".*?</header>', html, _re2.S)
_sp2=_m.group(0) if _m else ""
ok('id="set-loc"' in _sp2 and 'id="set-port"' in _sp2 and _sp2.count('<details class="drw"')>=5,
   "T23a both the Strata-home finder and the port knob live as drawers in the gear popover")
ok("router/port" in js and "set-pnew" in js and "restart" in js and "set-detect" in js,
   "T23b the port round-trip and the settings-page search button are wired in app.js")
ok("set.locsec" in i18njs and "set.portsec" in i18njs and "set.porthint" in i18njs,
   "T23c the new drawer labels ship as zh/en pairs (parity guaranteed by T13a)")

# ---- T24 (field feedback): the home/port drawers redesigned, and each control
#      answers on ITS OWN message line - a hidden message is no reaction at all
_m=_re2.search(r'id="set-loc".*?</details>', html, _re2.S)
_loc=_m.group(0) if _m else ""
_m=_re2.search(r'id="set-port".*?</details>', html, _re2.S)
_prt=_m.group(0) if _m else ""
ok("set-hmsg" in _loc and "set-pmsg" in _prt and "set-hmsg" not in _prt and "set-pmsg" not in _loc,
   "T24a each drawer carries its own message slot - feedback can never hide in the other drawer")
ok("set.latauto" in _loc and "set.happly" in _loc and "set.locnote" in _loc,
   "T24b the home drawer is three labelled moves: status line, search button, manual apply")
ok("set.pnowlab" in _prt and "set.porthint" in _prt,
   "T24c the port drawer names what is live and when a new port applies")
ok("sayP" in js and "sayP(tt" in js and js.index("sayP")<js.index("function openSettings"),
   "T24d port feedback writes sayP - the message line inside the port drawer")
ok('.lrow{' in css and '.cbtn.wide{' in css,
   "T24e the status rows and the full-width search button have skins")

ok('x.families||["qw"+"en","swift"]' in js,
   "T25g wizard tier lists obey the upstream default: a tier without a families field belongs to qwen/swift only")

# ---- T26a: the enroll bar — a recruit of a 30 GB model must SHOW its percent ----
ok("function parseProg(" in js,
   "T26a1 a dedicated progress parser reads the download lines")
ok('<progress id="wizprog"' in js and "wizprog" in js,
   "T26a2 the live wizard mounts a real progress bar element")
ok("parseProg(d.lines)" in js,
   "T26a3 the live tick drives the bar from the status lines, not only the raw scroll")

# ---- T27: the wizard shows the fit, the catalog carries the table ----
ok("setup/fit" in js and 'id="w-fit"' in js,
   "T27e the tuning step asks the gateway for a fit verdict and paints one budget line")
ok("x2.ram_gb" in js,
   "T27f the tier cards surface the official RAM figures before the download starts")

# ---- T28 pins: the residency clock on the card + the phase in the ring ----
ok('"off_in_s"' in js or "off_in_s" in js,
   "T28f the console reads the countdown field off /router/backends")
ok("router/poke" in js,
   "T28g the card offers a way to keep a resident model awake")
ok("busy.phase" in js or '"phase"' in js,
   "T28h the in-flight ring shows which stage the operation is at")

# ---- T29 pins: history banners itself, live replay stays clean ----
ok("wizhist" in js,
   "T29d the wizard shows archived attempts as dated history, never as live output")

# ---- T30 pin: the release banner ----
ok("router/release" in js and "relbar" in js,
   "T30d the console listens for a newer release and has a place to say it")

# ---- T31 pins: the narrow-screen contract ----
_i = css.find("@media (max-width:760px)")
_blk = css[_i:_i + 800] if _i >= 0 else ""
ok(_blk != "", "T31a the phone breakpoint exists at all")
ok(".card{grid-template-columns:minmax(0,1fr)" in _blk,
   "T31b flip cards stack into one column instead of squeezing 330px+1fr")
ok("#ctlbar{flex-wrap:wrap" in _blk,
   "T31c the sticky control bar may wrap on a narrow face instead of overflowing")
ok(".acts{flex-wrap:wrap" in _blk,
   "T31d the action row breathes instead of cutting buttons off")

# ---- T32: a resumed download must not lie to the progress bar ----
# upstream setup.py keeps finished 32 MB pieces in <name>.part.chunks and
# prints "<have> / <total> GB (<pct>%)" counted from the WHOLE file. The
# console's parseProg must take those resumed lines as-is: no reset to 0.
import panel_harness as _ph          # the one panel seam: tests/panel_harness.py
_fn_src = _ph.fn_src              # body greps still read the real source

# T32a (issue #17 review, re-pinned on the shared harness): a resumed download
# must not reset the progress bar - upstream keeps finished 32 MB pieces and
# prints the count from the whole file, so those lines stand where they are.
_pp = _fn_src(js, "parseProg")
ok(bool(_pp), "T32a1 parseProg is extractable for a real run")
if _pp:
    _a, _e1 = _ph.expr(js, "parseProg([\"  m.gguf: 21.00 / 32.60 GB (64%)\"])")
    _b, _e2 = _ph.expr(js, "parseProg([\"  m.gguf: 21.00 / 32.60 GB (64%)\"," + "\"  m.gguf: 24.00 / 32.60 GB (74%)\"])")
    ok(_a and _b and float(_b["cur"]) > float(_a["cur"])
           and _b["tot"] == _a["tot"] and _b["pct"] == 74,
           "T32a parseProg reads resumed-download lines as standing where they are, not 0%")

# ---- Q series (issue #18, T3): the engine queue panel in Monitor ------------
# Q1 the frontend-synthesized "queued" badge is RETIRED — ADR-0001's one
# exception finally closes: the chip follows the engine's own live.state,
# the panel carries engine-reported counts, nothing is invented.
ok('if(loaded&&lv.queued>0' not in js, "Q1 synthesized queued badge is gone from app.js")
ok('queued:tt("排队中","queued")' in js and 'else if(state==="queued")' in js,
   "Q1b guard: the STATE queued entry + detail branch stay for the engine's own queued state")

# Q2 the panel shell: right after #mon, before #mon-strip (design record §0.1)
ok('id="mon-queue"' in html
   and html.index('id="mon-queue"') > html.index('id="mon"')
   and html.index('id="mon-queue"') < html.index('id="mon-strip"'),
   "Q2 #mon-queue sits in the Monitor block between the bands and the strip")

# Q3 (review fix #4 — single source): the queue screen copy lives ONLY as
# tt() literals in queuePanel; the i18n table keeps what data-i18n consumes
# (q.band). Pins: every zh/en pair on screen exists as a literal at the
# panel seam, and the dead table copies are gone (a table label nobody
# renders is a second source waiting to drift).
_qt = _json.loads(i18njs[i18njs.index("{"):i18njs.rindex("}") + 1])
def _tpairs(src, pairs):
    return all('tt("%s","%s")' % p in src for p in pairs)
_qcopy = (("排队", "queued"), ("在飞", "in flight"), ("并发", "concurrency"),
          ("准入门槛", "admission cap"),
          ("超上限时 429 admission_full · 等待超时 429 queue_wait_timeout",
           "over cap → 429 admission_full · wait timeout → 429 queue_wait_timeout"),
          ("拒收", "refused"), ("RAM 底线", "RAM floor"), (" · 预算 ", " · budget "),
          ("等待", "waiting"), ("准入中", "admitting"), ("槽位", "slots"),
          ("槽", "slot"), ("状态", "state"), ("读入 tok", "read tok"),
          ("生成 tok", "generated tok"), ("持有 tok", "held tok"),
          ("待机", "idle"), ("生成中", "generating"),
          ("并行槽位空闲", "parallel slots idle"), ("引擎未驻留", "engine off post"),
          ("排队信息在开工后点亮", "queue lights up once the engine answers metrics"),
          ("出图闸等待中 · ", "generation gate holding · "), ("秒", "s"),
          ("该引擎未报告这一字段", "this engine does not report this field"),
          ("外部出图任务仍占卡——引擎请求被挡在门外",
           "an external image job still holds the card — engine requests are held at the door"))
_qdead = sorted(k for k in _qt.get("zh", {}) if k.startswith("q.") and k != "q.band")
ok("q.band" in _qt.get("zh", {}) and "q.band" in _qt.get("en", {}),
   "Q3a the live data-i18n key (q.band) stays a zh/en pair")
ok(_tpairs(_fn_src(js, "queuePanel"), _qcopy),
   "Q3b all %d queue screen pairs ride tt() literals in queuePanel" % len(_qcopy))
ok(not _qdead, "Q3c dead q.* table copies removed (%d left over)" % len(_qdead))

# Q8 (review fix #1, red first): the fail-and-stop latch is a PAUSE, not a
# final stop. The default flow — open page, select an off-post card, clock
# in — must light in-flight/concurrency again; design §0.4 keeps the stop on
# failure but the RESUME is event-driven, like the MCP card's (:179). act()
# (clock in/out) and a saved token both re-arm the v1/status probe.
_act = _fn_src(js, "act")
ok(bool(_act) and "_v1fail=0" in _act,
   "Q8a clocking in/out re-arms the v1/status probe: act() resets the fail latch")
_svh = re.search(r'getElementById\("save"\)\.onclick=function\(\)\{(.*?)\n\};', js, re.S)
ok(bool(_svh) and "_v1fail=0" in _svh.group(1),
   "Q8b a saved token re-arms the v1/status probe (a 401 latch must not outlive the token)")

# Q8c (review fix #2, same event): the heat latch _heat1 mirrors the MCP
# line — a saved token releases it so the next scroll-in re-probes (the
# 401/no-token hidden face is a recovery face, not a permanent one).
ok(bool(_svh) and "_heat1=0" in _svh.group(1),
   "Q8c a saved token releases the heat latch: next scroll-in re-probes (the :179 event)")

# Q4 the queue renderer is a pure function; node runs it over every face variant
_qp = _fn_src(js, "queuePanel")
ok(bool(_qp), "Q4a queuePanel is extractable for a real run")
if _qp:
    def _qcase(args, lang="zh"):
        """queuePanel(args...) over the shared harness (page tables + helpers)."""
        out, err = _ph.expr(js, "queuePanel(%s)" % args, lang)
        if out is None:
            ok(False, "queuePanel node run failed: " + err[:200])
            return ""
        return out
    # engine truth drives the numbers: live.queued from /metrics, verbatim
    _h1 = _qcase('{"state":"idle","queued":3},null,null,null,true')
    ok("排队" in _h1 and ">3<" in _h1, "Q4b queued count renders from engine live.queued")
    # old engine without the field: a quiet dash, never an error
    _h2 = _qcase('{"state":"idle"},null,null,null,true')
    ok("\u2013" in _h2 and "该引擎未报告这一字段" in _h2,
       "Q4c absent live.queued degrades to dash + q.nofield title")
    # v1/status numbers: in flight + serving/requested concurrency, verbatim
    _h3 = _qcase('{"state":"generating","queued":0},{"concurrency":{"serving":2,"requested":4},'
                 '"activity":{"in_flight":5}},null,null,true')
    ok("在飞" in _h3 and ">5<" in _h3 and "并发" in _h3 and "2/4" in _h3,
       "Q4d in-flight and concurrency render from /v1/status")
    # v1/status absent (old engine 404): both stats dash, no error text
    _h4 = _qcase('{"state":"idle","queued":0},null,null,null,true')
    ok("在飞" in _h4 and "并发" in _h4 and "2/4" not in _h4
       and "429" not in _h4 and _h4.count(">–<") >= 2,
       "Q4e /v1/status missing: in-flight/concurrency dash")
    # admission cap: rendered only when set and >0; never a zero-cap
    _h5 = _qcase('{"state":"idle","queued":0},null,32,null,true')
    ok("准入门槛" in _h5 and ">32<" in _h5 and "429 admission_full" in _h5,
       "Q4f cap renders only when set + the 429 legend rides its title")
    for _caplit in ("null", "0"):
        _h6 = _qcase('{"state":"idle","queued":0},null,%s,null,true' % _caplit)
        ok("准入门槛" not in _h6, "Q4g no cap stat when unset(%s)" % _caplit)
    # refusal counters render only when the payload carries live.admission
    _h7 = _qcase('{"state":"idle","queued":0,"admission":{"total":9,"ram_floor":2,"budget":7}},null,null,null,true')
    ok("拒收" in _h7 and ">9<" in _h7 and "RAM 底线 2" in _h7 and "预算 7" in _h7,
       "Q4h refusal counters render verbatim from live.admission")
    _h8 = _qcase('{"state":"idle","queued":0},null,null,null,true')
    ok("拒收" not in _h8, "Q4i no refusal stat when the engine lacks the counters")
    # parallel: slot table + waiting/admitting only when the engine reports slots
    _h9 = _qcase('{"state":"generating","queued":1,"waiting":2,"admitting":1,'
                 '"slots":[{"slot":0,"state":"generating","prompt_read":1204,"generated":512},'
                 '{"slot":1,"state":"idle","held_tokens":8192}]},null,null,null,true')
    ok("<table" in _h9 and "1,204" in _h9 and ">512<" in _h9 and "8,192" in _h9
       and "待机" in _h9 and "等待" in _h9 and ">2<" in _h9 and "准入中" in _h9,
       "Q4j parallel slots table renders engine rows verbatim")
    _h10 = _qcase('{"state":"idle","queued":0},null,null,null,true')
    ok("<table" not in _h10 and "并行槽位空闲" not in _h10 and "槽位" not in _h10,
       "Q4k not parallel: no table, no 'no slots' text")
    _h11 = _qcase('{"state":"idle","queued":0,"waiting":0,"admitting":0,"slots":[]},null,null,null,true')
    ok("<table" in _h11 and "并行槽位空闲" in _h11,
       "Q4l parallel but slots empty: single idle-row message")
    # generation gate: the secondary line ONLY while holding — gw's own state
    _h12 = _qcase('{"state":"idle","queued":0},null,null,{"waited_s":6},true')
    ok("出图闸等待中" in _h12 and "6" in _h12 and 'role="status"' in _h12
       and "被挡在门外" in _h12, "Q4m gate line renders only while gen_gate holds")
    _h13 = _qcase('{"state":"idle","queued":0},null,null,null,true')
    ok("出图闸" not in _h13, "Q4n no gate line when not holding (never a 'gate idle' row)")
    # backend off: panel stays, stats dash, honest off-post note; no metrics: placeholder
    _h14 = _qcase('{"state":"unloaded"},null,32,null,false')
    ok("引擎未驻留" in _h14 and "准入门槛" not in _h14,
       "Q4o backend off: stats dash + q.off note, panel stays")
    _h15 = _qcase("null,null,32,null,true")
    ok("排队信息在开工后点亮" in _h15 and "<table" not in _h15,
       "Q4p no metrics yet: quiet placeholder")
    # zero synthesis: the renderer never invents a number the payload lacks
    _h16 = _qcase('{"state":"reading"},null,null,null,true')
    ok(">0<" not in _h16 and "排队" in _h16, "Q4q zero-synthesis: missing fields never become fake numbers")
    # EN mirror: the same payload speaks English
    _h17 = _qcase('{"state":"generating","queued":3,"admission":{"total":1,"ram_floor":0,"budget":1}},'
                  '{"concurrency":{"serving":1,"requested":1},"activity":{"in_flight":1}},2,'
                  '{"waited_s":3},true', lang="en")
    ok("queued" in _h17 and "in flight" in _h17 and "concurrency" in _h17
       and "admission cap" in _h17 and "refused" in _h17 and "generation gate holding" in _h17,
       "Q4r EN mirror of the whole panel")

# Q5 polling discipline: the queue rides the 2.5s tick + one small v1/status
# fetch with fail-and-stop; NO new timer is allowed anywhere (discipline guard:
# the timer count must stay exactly what it is today - 5 page loops + 2
# one-shot wizard/onboard ticks + the ONE heat 30 s timer (#22/T7), which the
# H-series pins as uniquely paired with its clearInterval and IO-scoped).
ok(js.count("setInterval") == 8,
   "Q5a the eight setInterval: page loops + wizard ticks + the single paired heat timer")
ok("v1/status" in js and "_v1fail" in js, "Q5b pollMetrics carries the v1/status fetch with fail-and-stop")

# Q6 the event stream names the gate (kind chip + status-ladder color)
ok('gate:tt("出图闸","gate")' in js, "Q6a KIND carries the canonical gate label")
ok(".ev.gate .kind" in css and "var(--warn)" in css, "Q6b .ev.gate rides the warn rung")

# Q7 the shared mcard primitives ship with the panel (design record §0.2)
for _cls in (".mcard", ".stat", ".qstats", ".sdot", ".mnote"):
    ok(_cls in css, "Q7 mcard primitive has a skin: " + _cls)

# ---- C: conversation cache card (issue #19, T4; restated by #34, T8) ------
# Design record §2: #mon-cache .mcard rides the SAME 2.5s /metrics payload
# (d.conversation_cache) — zero new requests, zero synthesis. Card presence,
# each counter group and both degraded states are pinned against the stub
# factory payloads (tests/stub_common.py _conv_cache = the SIM_STRATA_CCACHE
# tri-state shipped by T1) run through a real node execution.
# T8 restated the card in the engine's current words (#34): a summary line that
# says "N of M requests reused part of their prompt" and a reused-since-start
# cell whose share of the prompt total is marked 派生/derived. Parking words —
# 停放 / 接回 / 腾退 / 拒收 — survive the rewrite; a field the engine never sent
# stays a dash.

# C1 the card shell: right after #mon-queue, before #mon-strip (design §0.1)
ok('id="mon-cache"' in html
   and html.index('id="mon-cache"') > html.index('id="mon-queue"')
   and html.index('id="mon-cache"') < html.index('id="mon-strip"'),
   "C1 #mon-cache sits in the Monitor block right after #mon-queue")

# C2 (review fix #4): single source — the cache card's labels are tt()
# literals in cachePanel; the table keeps only what data-i18n consumes
# (cc.band label + cc.tit tooltip).
_ccopy = (("停放缓存读数在开工后点亮", "parking-cache readings light up once loaded"),
          ("引擎未上报会话停放缓存——较旧的引擎没有这些字段",
           "engine does not report the conversation cache — older build, fields absent"),
          ("未启用——引擎启动时未给停放预算",
           "disabled — no parking budget was set at engine boot"),
          ("停放", "parked"), ("停放大小", "parked size"), ("预算 ", "budget "),
          ("停放次", "parks"), ("接回次", "restores"), ("腾退", "evictions"),
          ("拒收", "refused"), ("RAM 底线", "RAM floor"),
          (" / ", " of "),
          (" 次请求复用了部分 prompt", " requests reused part of their prompt"),
          ("自启动以来前缀复用", "prefix reuse since start"),
          (" 占 prompt 总量（派生）", " of all prompt tokens (derived)"),
          ("该引擎未上报 prompt 总量", "the engine reports no prompt-token total"),
          (" tok", " tok"), ("尚未停放过会话", "nothing parked yet"),
          ("接回", "restored"), ("最近事件：", "last: "), ("前 · 上次 ", " ago · "),
          ("该引擎未报告这一字段", "this engine does not report this field"))
_cdead = sorted(k for k in _qt.get("zh", {}) if k.startswith("cc.")
                and k not in ("cc.band", "cc.tit"))
ok(all(k in _qt.get("zh", {}) and k in _qt.get("en", {}) for k in ("cc.band", "cc.tit")),
   "C2a the live cache keys (label + tooltip) stay zh/en pairs")
ok(_tpairs(_fn_src(js, "cachePanel"), _ccopy),
   "C2b all %d cache screen pairs ride tt() literals in cachePanel" % len(_ccopy))
ok(not _cdead, "C2c dead cc.* table copies removed (%d left over)" % len(_cdead))

# C3 the cache renderer is a pure function; node runs it over the stub faces.
# Helpers are extracted from app.js itself (not re-implemented here) so the
# node run exercises the real number/format rules.
_cp = _fn_src(js, "cachePanel")
ok(bool(_cp), "C3a cachePanel is extractable for a real run")
if _cp:
    import stub_common as _stub_c
    def _ccase(args, lang="zh"):
        """cachePanel(args...) over the shared harness."""
        out, err = _ph.expr(js, "cachePanel(%s)" % args, lang)
        if out is None:
            ok(False, "cachePanel node run failed: " + err[:300])
            return ""
        return out
    # happy face: the FULL stub conversation_cache object renders every group
    _cc_on = _json.dumps(_stub_c._conv_cache("on"))
    _hc1 = _ccase(_cc_on + ",true")
    ok(">2/8<" in _hc1, "C3b parked/slots render verbatim (parked 2 of 8)")
    ok("3.0 GiB" in _hc1 and "pbar warm" in _hc1 and "75.0%" in _hc1,
       "C3c parked size + budget bar ride bytes/budget_mib (binary units)")
    ok("预算 4.0 GiB" in _hc1, "C3d budget sub-line prints mibFromMiB(budget_mib)")
    ok(">12<" in _hc1 and ">9<" in _hc1,
       "C3e parks/restores counters render verbatim")
    ok("14 / 40 次请求复用了部分 prompt" in _hc1,
       "C3f the summary line says it the engine's way: 14 of 40 requests "
       "reused part of their prompt (#34, T8)")
    ok(">3.1K tok<" in _hc1 and "31.6% 占 prompt 总量（派生）" in _hc1,
       "C3f2 reused-since-start total + the prompt-total share, labelled 派生 "
       "(ADR-0002: the only arithmetic on the card, and it says so)")

    # degraded face 1 (SIM_STRATA_CCACHE=absent / cc_mode="absent"): the whole
    # key is missing from an old engine — quiet "not available", card survives
    _hc2 = _ccase("null,true")
    ok("引擎未上报会话停放缓存——较旧的引擎没有这些字段" in _hc2
       and 'class="mnote na"' in _hc2,
       "C3g field-absent state renders the cc.nodata one-liner (mnote.na)")
    ok("stat" not in _hc2 and len(_hc2) > 0,
       "C3h field-absent state invents no stats and never blanks the card")
    # degraded face 0 (no metrics at all — pre-load / engine down): placeholder
    _hc3 = _ccase("null,false")
    ok("停放缓存读数在开工后点亮" in _hc3 and "stat" not in _hc3,
       "C3i no metrics yet: cc.ph placeholder, no invented stats")
    # degraded face 2 (SIM_STRATA_CCACHE=off / cc_mode="off"): enabled:false —
    # the disabled line rides a na dot + final text; zero IS data, not absence
    _hc4 = _ccase(_json.dumps(_stub_c._conv_cache("off")) + ",true")
    ok("未启用——引擎启动时未给停放预算" in _hc4 and "sdot na" in _hc4,
       "C3j enabled:false shows cc.disabled (sdot na + text, never color alone)")
    ok(">0/8<" in _hc4 and "stat" in _hc4 and "error" not in _hc4.lower(),
       "C3k disabled state keeps the stats (0 is data) and the card alive")
    ok("尚未停放过会话" in _hc4,
       "C3l last_at:null degrades to cc.never, no phantom timestamp")
    ok("pbar warm none" in _hc4,
       "C3m zero bytes → dashed .pbar.none (parked:0 rule)")

    # ---- the three faces of the restated cell (#34, T8) --------------------
    # face 1 — 有值: the engine reported both totals, so the share is the very
    # division Strata's page does, and it is marked as derived, not as a reading.
    _hx = _ccase('{"enabled":true,"parked":1,"slots":4,"bytes":1048576,"budget_mib":4096,'
                 '"parks":3,"restores":1,"evictions":0,"requests":12,"requests_reused":5,'
                 '"reused_tokens":4200,"prompt_tokens":12000},true')
    ok("5 / 12 次请求复用了部分 prompt" in _hx
       and "35.0% 占 prompt 总量（派生）" in _hx and ">4.2K tok<" in _hx,
       "C3x value face: the N of M sentence plus the derived 35.0% share of the prompt total")
    ok("prompt_tokens" not in _hx,
       "C3x1 field names never reach the screen; only the engine's own numbers do")
    # face 2 — 引擎未上报该字段: no prompt total → the share is a dash with the
    # engine's reason, never a division by zero and never a blanked cell.
    _hy = _ccase('{"enabled":true,"parked":1,"slots":4,"bytes":1048576,"budget_mib":4096,'
                 '"parks":3,"restores":1,"evictions":0,"requests":12,"requests_reused":5,'
                 '"reused_tokens":4200},true')
    ok('title="该引擎未上报 prompt 总量"' in _hy
       and '<span class="k">自启动以来前缀复用</span><b>4.2K tok</b><span class="s">–</span>' in _hy
       and "占 prompt 总量" not in _hy,
       "C3x2 no prompt total reported → the total still reads, its share is a "
       "dash with the engine's reason, never a division invented from a missing field")
    # face 3 — 未启用: no parking budget, so every parking counter is the engine's
    # own zero, while prompt reuse keeps happening — the summary sentence and the
    # derived share ride the counts the engine reported, not the parking state.
    ok("未启用——" in _hc4 and "14 / 40 次请求复用了部分 prompt" in _hc4
       and ">0/8<" in _hc4 and "31.6% 占 prompt 总量（派生）" in _hc4
       and all(w in _hc4 for w in ("停放", "停放大小", "接回次", "腾退", "拒收")),
       "C3x3 the 未启用 face: parking counters stay 0 (data), reuse copy still "
       "speaks the engine's sentence, every parking word survives")
    # both request counts absent → the whole summary line is one dash
    _hza = _ccase('{"enabled":true,"parked":1,"slots":4,"bytes":1048576,"budget_mib":4096},true')
    ok('<p class="mnote">–</p>' in _hza and "次请求" not in _hza,
       "C3x4 counts the engine never sent leave the summary a dash, not '0 of 0'")
    # EN mirror of the restated line and of the missing-total face
    _hxe = _ccase('{"enabled":true,"parked":1,"slots":4,"bytes":1048576,"budget_mib":4096,'
                  '"parks":3,"restores":1,"evictions":0,"requests":12,"requests_reused":5,'
                  '"reused_tokens":4200,"prompt_tokens":12000},true', lang="en")
    ok("5 of 12 requests reused part of their prompt" in _hxe
       and "35.0% of all prompt tokens (derived)" in _hxe
       and "prefix reuse since start" in _hxe,
       "C3x5 EN mirror of the engine's sentence and the derived share")
    _hye = _ccase('{"enabled":true,"requests":12,"requests_reused":5,"reused_tokens":4200},true',
                  lang="en")
    ok('title="the engine reports no prompt-token total"' in _hye
       and "5 of 12 requests reused part of their prompt" in _hye,
       "C3x6 EN face 2: same dash + same reason, counts in the engine's order")

    import time as _t_c
    # refusal breakdown: refused_total>0 turns warn, the .s sub prints the two
    # counts (RAM floor / budget) — design record §2 field map row 5
    _hc5 = _ccase('{"enabled":true,"parked":1,"slots":4,"bytes":1048576,"budget_mib":4096,'
                  '"parks":3,"restores":1,"evictions":2,"refused":{"ram_floor":3,"budget":6},'
                  '"refused_total":6,"requests":9,"requests_reused":2,"reused_tokens":700,'
                  '"last_event":"parked","last_at":1000000,"last_tokens":900},true')
    ok('<div class="stat warn"><span class="k">拒收' in _hc5
       and ">6<" in _hc5 and "RAM 底线 3" in _hc5 and "预算 6" in _hc5,
       "C3n refused_total>0 rides the warn rung + RAM-floor/budget breakdown")
    ok('<div class="stat warn"><span class="k">腾退' in _hc5,
       "C3o evictions>0 (enabled) rides the warn rung")
    # refused_* absent (real v0.2.16 engine has no counters): quiet dash + title
    _hc6 = _ccase('{"enabled":true,"parked":0,"slots":8,"bytes":12582912,"budget_mib":1024,'
                  '"parks":0,"restores":0,"evictions":0,"requests":0,"requests_reused":0,'
                  '"reused_tokens":0},true')
    ok("拒收" in _hc6 and ">–<" in _hc6 and 'title="该引擎未报告这一字段"' in _hc6,
       "C3p absent refused_* → dash + q.nofield title, never a fake 0")
    ok("12 MiB" in _hc6 and "1.0 GiB" in _hc6 and " GB" not in _hc6,
       "C3q binary units: MiB <1GiB, GiB ≥1024MiB, no gbf-style 'GB' label")
    # last-event marker: a FORMAT of last_at (relm), never an invented number
    _hc7 = _ccase('{"enabled":true,"parked":1,"slots":2,"bytes":1,"budget_mib":2,'
                  '"last_event":"restored","last_at":%s,"last_tokens":1204},true' % (_t_c.time() - 120))
    ok("最近事件：接回" in _hc7 and "2 分前" in _hc7 and "1,204 tok" in _hc7,
       "C3r last row = last_event + relm(last_at) + last_tokens, zh template")
    ok(re.search(r"最近事件：停放 [0-9]{2}:[0-9]{2}前", _hc5),
       "C3s an event older than 2h prints the engine clock HH:MM, not a fake age")
    # zero-synthesis + honesty guards on the FULL stub face
    ok("1,800" not in _hc1 and "640" not in _hc1,
       "C3t last_prompt/last_reused never render (request-table detail)")
    _hc8 = _ccase('{"enabled":true},true')
    ok(">0<" not in _hc8 and "–" in _hc8 and "stat" in _hc8,
       "C3u sparse object: every absent field is a dash, never a 0")
    _he = _ccase(_cc_on + ",true", lang="en")
    ok("parked" in _he and "parked size" in _he and "budget 4.0 GiB" in _he
       and "parks" in _he and "restores" in _he and "evictions" in _he
       and "refused" in _he and "reuse" in _he and "last:" in _he and " ago" in _he
       and " GB" not in _he,
       "C3v EN mirror of the whole card (units stay binary)")
    _hd = _ccase(_json.dumps(_stub_c._conv_cache("off")) + ",true", lang="en")
    ok("disabled — no parking budget was set at engine boot" in _hd
       and "nothing parked yet" in _hd,
       "C3w EN degraded strings are the final §6 copy")

# C4 polling discipline: the card rides the EXISTING payload, adds no request
# and no timer (design §0.4 row 2; Q5a already pins setInterval==8).
_pc = _fn_src(js, "paintCache")
ok(bool(_pc) and "fetch" not in _pc,
   "C4a zero new requests: paintCache touches no fetch")
ok(bool(_pc) and "conversation_cache" in js,
   "C4b the card reads d.conversation_cache from the 2.5s pollMetrics payload")
ok(js.count("paintCache()") >= 2,
   "C4c renderMonitor repaints the card on both the no-data and data paths")
ok('id="mon-cage"' in html and 'getElementById("mon-cage")' in js,
   "C4d the card carries the dim updated-Ns-ago age like #mon-queue (§7 freshness)")
ok('data-i18n-title="cc.tit"' in html,
   "C4e cc.tit tooltip distinguishes the cache from KV/prefix on the label")

# ---- M: MCP servers card (issue #20, T5) ---------------------------------
# Design record §3: #mcp-card, a .mcard at the END of the Monitor block
# (after #mon-hint, before #train-src). Data rides the already-proxied
# /router/mcp (the T72 stub faces) and is fetched EVENT-DRIVEN ONLY (§0.4):
# first scroll into view (IO flag _mcp1), model switch, token save — no
# timer, fail-and-stop via _mcp404. Descriptions and engine error text ride
# title attributes through the attribute-safe escaper — never raw innerHTML.

# M1 the card shell: end of the monitor block (design §0.1 placement)
ok('id="mcp-card"' in html
   and html.index('id="mcp-card"') > html.index('id="mon-hint"')
   and html.index('id="mcp-card"') < html.index('id="train-src"'),
   "M1 #mcp-card sits at the end of the Monitor block, after #mon-hint")

# M2 (review fix #4): single source — the card body labels are tt()
# literals in mcpPanel; the table keeps mcp.band + mcp.tit (data-i18n).
_mcopy = (("引擎未提供 MCP 清单（或需要 token）", "engine exposes no MCP list (or needs the token)"),
          ("读取 MCP 清单…", "reading MCP list…"),
          ("未配置 MCP 服务器", "no MCP servers configured"),
          ("已连接", "connected"), ("错误", "failed"), ("已禁用", "disabled"),
          ("工具", "tools"))
_mdead = sorted(k for k in _qt.get("zh", {}) if k.startswith("mcp.")
                and k not in ("mcp.band", "mcp.tit"))
ok(all(k in _qt.get("zh", {}) and k in _qt.get("en", {}) for k in ("mcp.band", "mcp.tit")),
   "M2a the live MCP keys (label + tooltip) stay zh/en pairs")
ok(_tpairs(_fn_src(js, "mcpPanel"), _mcopy),
   "M2b all %d MCP screen pairs ride tt() literals in mcpPanel" % len(_mcopy))
ok(not _mdead, "M2c dead mcp.* table copies removed (%d left over)" % len(_mdead))

# M3 the MCP renderer is a pure function; node runs it over the stub faces
# (tests/stub_common.py _mcp_payload — the same face the gateway proxies,
# pinned by T72a-g). dgEsc is extracted from app.js itself so the node run
# exercises the REAL escaping discipline.
_mp = _fn_src(js, "mcpPanel")
ok(bool(_mp), "M3a mcpPanel is extractable for a real run")
if _mp:
    import stub_common as _stub_m
    def _mcase(args, lang="zh"):
        """mcpPanel(args...) over the shared harness (the real dgEsc, too)."""
        out, err = _ph.expr(js, "mcpPanel(%s)" % args, lang)
        if out is None:
            ok(False, "mcpPanel node run failed: " + err[:300])
            return ""
        return out
    # the happy face: one row per server, every value verbatim off the stub
    _full = _json.dumps(_stub_m._mcp_payload("full"))
    _hm1 = _mcase(_full + ",0")
    ok("strata-tools" in _hm1 and "weather" in _hm1 and "legacy-db" in _hm1
       and 'class="srvrow"' in _hm1, "M3b one .srvrow per server, names verbatim")
    ok("STDIO" in _hm1 and "HTTP" in _hm1 and "SSE" in _hm1,
       "M3c transport chips render the raw value uppercased")
    ok("已连接" in _hm1 and "sdot ok" in _hm1 and "fin ok" in _hm1,
       "M3d connected status: .fin.ok chip + sdot (never colour alone)")
    ok("错误" in _hm1 and "sdot err" in _hm1 and "fin err" in _hm1,
       "M3e error status rides the err rung (rows survive; error state is never hidden)")
    ok("upstream refused" in _hm1 and "&lt;weather.example&gt;" in _hm1
       and "<weather.example>" not in _hm1,
       "M3f engine error text renders verbatim but escaped into the title")
    ok("已禁用" in _hm1 and "sdot na" in _hm1,
       "M3g disabled status: neutral chip + sdot na")
    ok("工具 ×10" in _hm1 and "工具 ×0" in _hm1 and "工具 ×2" in _hm1,
       "M3h per-server tool count chips")
    ok("search_docs" in _hm1 and "prune_logs" in _hm1
       and "tail_live" not in _hm1 and "watch_deck" not in _hm1 and "+2" in _hm1,
       "M3i 8 visible tool chips then +N (cap 8 on the 10-tool server)")
    ok('title="full-text search over docs"' in _hm1,
       "M3j tool description rides the chip title")
    ok("&amp; parse &quot;&lt;html&gt;&quot;" in _hm1
       and 'parse "<html>"' not in _hm1,
       "M3k escaping-hostile description stays escaped inside the attribute")
    ok("in-process bundle" in _hm1, "M3l non-empty info renders as the .s line")

    # the degraded faces — the stub's empty face, and the fetch flags
    ok("未配置 MCP 服务器" in _mcase(_json.dumps(_stub_m._mcp_payload("empty")) + ",0"),
       "M3m empty servers face: mcp.none one-liner, card survives")
    ok("未配置 MCP 服务器" in _mcase('{"tools":0},0'),
       "M3n servers key absent: same mcp.none state")
    ok("读取 MCP 清单…" in _mcase("null,0"), "M3o pending: mcp.load one-liner")
    ok("引擎未提供 MCP 清单（或需要 token）" in _mcase("null,1"),
       "M3p the 404/401 face: mcp.nodata one-liner — quiet, never an error")
    _hq = _mcase(_full + ",1")
    ok("引擎未提供 MCP 清单" in _hq and "strata-tools" not in _hq
       and "srvrow" not in _hq,
       "M3q fail flag wins over stale data: no ghost rows after a failure")

    # unmapped status keeps the engine's own word in a neutral chip
    _hr = _mcase('{"servers":[{"name":"odd","transport":"ws",'
                 '"status":"handshaking"}]},0')
    ok("handshaking" in _hr and "已连接" not in _hr and "错误" not in _hr
       and "已禁用" not in _hr,
       "M3r unmapped status renders the engine value verbatim, uncolored")
    _hz = _mcase('{"servers":[{"name":"bare","status":"connected"}]},0')
    ok("工具 ×0" in _hz and "已连接" in _hz,
       "M3s sparse server: missing tools default to ×0, status still normalizes")

    # EN mirror: the same faces speak English with the §6 final copy
    _he = _mcase(_full + ",0", lang="en")
    ok("connected" in _he and "failed" in _he and "disabled" in _he
       and "tools ×10" in _he and "in-process bundle" in _he,
       "M3t EN mirror of the whole card")
    ok("reading MCP list" in _mcase("null,0", lang="en")
       and "engine exposes no MCP list" in _mcase("null,1", lang="en")
       and "no MCP servers configured" in _mcase('{"servers":[]},0', lang="en"),
       "M3u EN degraded strings are the final §6 copy")

# M4 fetch discipline (design §0.4): the already-proxied path with the model
# selector; event-driven only — IO first-in-view (_mcp1), model switch, token
# save; fail-and-stop (_mcp404) until the next event; NO new timer.
ok('router/mcp?model=' in js, "M4a fetch rides the existing /router/mcp proxy with the model selector")
ok(js.count("IntersectionObserver") == 3 and "_mcp1" in js,
   "M4b IO instances (disk map, MCP card, +1 heat section — #22 legitimate bump) gate the first fetch")
ok("_mcp404" in js and "_mcp404=0" in js,
   "M4c fail-and-stop flag: one failure ends the round, reset only by an event")
_sm = _fn_src(js, "selectModel")
ok(bool(_sm) and "fetchMcp()" in _sm, "M4d model switch re-fetches the MCP list")
_sm2 = re.search(r'getElementById\("save"\)\.onclick=function\(\)\{.*?\};', js, re.S)
ok(bool(_sm2) and "fetchMcp()" in _sm2.group(0), "M4e token save re-fetches the MCP list")
_pm = _fn_src(js, "paintMcp")
ok(bool(_pm) and "_h!==" in _pm and "fetch" not in _pm,
   "M4f paintMcp repaints under the K27 guard and touches no fetch")
_fm = _fn_src(js, "fetchMcp")
ok(bool(_fm) and ".catch(" in _fm and "setInterval" not in _fm,
   "M4g the one fetch carries its .catch (S7 balance) — no timer inside")
ok(js.count("setInterval") == 8,
   "M4h zero new setInterval: the MCP card adds nothing (Q5a's eight holds)")
ok('data-i18n="mcp.band"' in html and 'data-i18n-title="mcp.tit"' in html,
   "M4i card label + read-only tooltip ship as static i18n")
ok(".srvrow{" in css and ".srvrow:first-child{border-top:0}" in css,
   "M4j .srvrow skin with the first-row no-border rule (§3)")
ok("mcp-box" not in js + html and "loadMcp" not in js,
   "M4k negative pin: the retired MCP drawer's names never come back (T43 family)")

# ---- F: About engine facts (issue #21, T6) --------------------------------
# Design record §4: the About tab-0 card grows a SECOND .kvbar (#eng-facts)
# under the existing #eng-kv dossier. Chips ride d.engine.* off the SAME 2.5s
# pollMetrics payload — zero new fetches, zero new timers — and every field
# degrades individually: a missing fact omits its chip, never the block,
# never an error. factsPanel is pure: engine object in, chip HTML out.

# F1 the shell: #eng-facts is the second kvbar INSIDE tab 0, after #eng-kv
ok('id="eng-facts"' in html
   and html.index('id="eng-kv"') < html.index('id="eng-facts"')
   and html.index('id="eng-facts"') < html.index('id="dsk"'),
   "F1 #eng-facts sits in About tab 0 under #eng-kv and before tab 1's disk map")
ok(html.count('<div class="kvbar">') == 2 and 'data-i18n="about.facts"' in html,
   "F1b exactly two .kvbar blocks now; the new header rides about.facts")
ok('getElementById("eng-kv").innerHTML' in js,
   "F1c the legacy #eng-kv dossier keeps rendering from loadInfo (block untouched)")

# F2 (review fix #4): single source — the fact chips' labels are tt()
# literals in factsPanel; the table keeps about.facts (data-i18n header).
_fcopy = (("KV 布局", "KV layout"), ("KV 常驻", "KV resident"),
          ("投机解码", "speculation"), ("上下文", "context"),
          ("显存余量", "VRAM headroom"), ("显存竞技场", "VRAM arena"),
          ("线程池", "pool workers"), ("预填上限", "prefill cap"),
          ("引擎未上报运行事实", "engine reports no runtime facts"))
_fdead = sorted(k for k in _qt.get("zh", {}) if k.startswith("fact"))
ok("about.facts" in _qt.get("zh", {}) and "about.facts" in _qt.get("en", {}),
   "F2a the live facts header key stays a zh/en pair (F1b pins the data-i18n use)")
ok(_tpairs(_fn_src(js, "factsPanel"), _fcopy),
   "F2b all %d facts chip pairs ride tt() literals in factsPanel" % len(_fcopy))
ok(not _fdead, "F2c dead fact.*/facts.* table copies removed (%d left over)" % len(_fdead))

# F3 the renderer is a pure function; node runs it over the stub's engine
# face — tests/stub_common.py _facts_engine is the kit-mirrored field set,
# kv_resident pinned as the ratio face 0.92 there (design §4: the kit pins
# which face kv_resident speaks; the formatter's MiB fallback gets its own pin).
_fp = _fn_src(js, "factsPanel")
ok(bool(_fp), "F3a factsPanel is extractable for a real run")
if _fp:
    import stub_common as _stub_f
    def _fcase(eng, lang="zh"):
        """factsPanel(eng) over the shared harness."""
        out, err = _ph.panel(js, "factsPanel", [eng], lang=lang)
        if out is None:
            ok(False, "factsPanel node run failed: " + err[:300])
            return ""
        return out
    # the full stub face: eight chips in §4 order, values verbatim
    _fe = dict(_stub_f._facts_engine(), kv="k8v4", spec=4, max_context=524288)
    _hf = _fcase(_fe)
    ok(_hf.count('class="kvchip"') == 8, "F3b the full stub face renders eight .kvchip")
    ok(">k8v4<" in _hf and "KV 布局" in _hf, "F3c kv renders raw")
    ok(">92%<" in _hf and "KV 常驻" in _hf,
       "F3d kv_resident 0.92 (the stub-pinned ratio face) → 92%")
    ok(">4 (MTP×2)<" in _hf and "投机解码" in _hf,
       "F3e spec+mtp_max merge into one chip: 4 (MTP×2)")
    ok(">512K tok<" in _hf and "上下文" in _hf,
       "F3f max_context rides the existing ctx-tile K-tok idiom")
    ok(">21.5 GiB<" in _hf and "显存余量" in _hf and ">512 MiB<" in _hf and "显存竞技场" in _hf,
       "F3g vram_free_mib/arena_mib render through mibFromMiB (22000→GiB, 512→MiB)")
    ok(">12<" in _hf and "线程池" in _hf and ">4,096<" in _hf and "预填上限" in _hf,
       "F3h pool_workers/prefill_cap render through num()")
    _ord = ["KV 布局", "KV 常驻", "投机解码", "上下文", "显存余量",
            "显存竞技场", "线程池", "预填上限"]
    ok(all(_hf.index(a) < _hf.index(b) for a, b in zip(_ord, _ord[1:])),
       "F3i chip order matches the §4 table exactly")
    # per-field degrade, evidenced on the stub face: drop ONE key at a time —
    # only that chip is omitted, the other seven survive, the block never dies
    for _fld, _lab in (("kv", "KV 布局"), ("kv_resident", "KV 常驻"),
                       ("spec", "投机解码"), ("max_context", "上下文"),
                       ("vram_free_mib", "显存余量"), ("arena_mib", "显存竞技场"),
                       ("pool_workers", "线程池"), ("prefill_cap", "预填上限")):
        _hd = _fcase({k: v for k, v in _fe.items() if k != _fld})
        ok(_lab not in _hd and _hd.count('class="kvchip"') == 7,
           "F3j stub without engine.%s → that chip alone is omitted" % _fld)
    # spec absent but mtp_max present: the chip keys on spec, still omitted
    _hs = _fcase({k: v for k, v in _fe.items() if k != "spec"})
    ok("投机解码" not in _hs and "MTP" not in _hs and _hs.count('class="kvchip"') == 7,
       "F3k mtp_max without spec invents no speculation chip")
    # mtp_max absent: spec survives alone, no MTP suffix
    _hn = _fcase({k: v for k, v in _fe.items() if k != "mtp_max"})
    ok(">4<" in _hn and "MTP" not in _hn and _hn.count('class="kvchip"') == 8,
       "F3l mtp_max absent → the speculation chip survives without the suffix")
    # zero is data: an explicit 0 renders, it is NOT a missing field
    _hz = _fcase(dict(_fe, vram_free_mib=0, spec=0))
    ok(">0 MiB<" in _hz and "显存余量" in _hz and "投机解码" in _hz
       and _hz.count('class="kvchip"') == 8,
       "F3m zero values (vram_free_mib=0, spec=0) render — never treated as absent")
    # kv_resident fallback face: >1 goes through mibFromMiB (kit pins ratio as primary)
    ok(">14.1 GiB<" in _fcase(dict(_fe, kv_resident=14451)),
       "F3n kv_resident above 1 falls back to mibFromMiB (14451 → 14.1 GiB)")
    # engine object absent / empty → one nodata chip, nothing else, no error
    for _nul in ({}, None):
        _ho = _fcase(_nul)
        ok("引擎未上报运行事实" in _ho and _ho.count('class="kvchip"') == 1
           and "<error" not in _ho.lower() and "报错" not in _ho,
           "F3o engine %s → facts.nodata chip only — quiet, never an error" % (_nul,))
    # engine strings are escaped on the way in (kv is engine-produced text)
    _hx = _fcase(dict(_fe, kv='a<b&"c'))
    ok("a&lt;b&amp;&quot;c" in _hx and 'a<b&"c' not in _hx,
       "F3p kv value escapes — engine text never injects markup")
    # EN mirror of the whole face (labels from the §6 copy)
    _he = _fcase(_fe, lang="en")
    ok(all(x in _he for x in ("KV layout", "KV resident", "speculation", "context",
                              "VRAM headroom", "VRAM arena", "pool workers", "prefill cap"))
       and ">k8v4<" in _he and ">92%<" in _he,
       "F3q EN mirror carries the final §6 labels, values unchanged")
    ok("engine reports no runtime facts" in _fcase({}, lang="en"),
       "F3r EN nodata is the §6 final copy")

# F4 paint discipline: the block rides the existing 2.5s tick — paintFacts
# touches no fetch, repaints only when the chip HTML string changed (K27),
# and renderMonitor calls it on BOTH the no-data and data paths.
_pf = _fn_src(js, "paintFacts")
ok(bool(_pf) and "fetch" not in _pf and "setInterval" not in _pf,
   "F4a zero new requests, zero new timers: paintFacts touches no fetch/setInterval")
ok(bool(_pf) and "_h!==" in _pf,
   "F4b repaint guarded by a single facts-HTML-changed compare (K27 anti-flicker)")
ok(bool(_pf) and 'getElementById("eng-facts")' in _pf and "factsPanel(" in _pf,
   "F4c paintFacts bridges mon.data engine into factsPanel")
ok(js.count("paintFacts()") >= 2,
   "F4d renderMonitor repaints facts on both the no-data and data paths")
_ok_st = open(os.path.join(ROOT, "tests", "stub_common.py"), encoding="utf-8").read()
_ok_kt = open(os.path.join(ROOT, "tools", "sim-strata", "serve", "server.py"),
              encoding="utf-8").read()
def _fbody(src):
    i = src.index("def _facts_engine")
    j = min(src.index(x, i + 1) for x in ("\ndef ", "\nclass ") if x in src[i + 1:])
    return src[i:j]
ok(_fbody(_ok_st) == _fbody(_ok_kt),
   "F4e stub_common and the kit carry _facts_engine byte-identically (no drift)")
ok("**_facts_engine()" in _ok_st and "**_facts_engine()" in _ok_kt,
   "F4f both faces merge the fact fields into their /metrics engine dict")
# F4g/h (review fix #5): the gw suite's OWN inline Stub is the third copy —
# it must carry and merge the same factory, or the two suites drift silently.
_ok_gw = open(os.path.join(ROOT, "tests", "test_gateway_switch.py"), encoding="utf-8").read()
ok("def _facts_engine" in _ok_gw and "**_facts_engine()" in _ok_gw,
   "F4g the gw suite inline Stub defines AND merges _facts_engine (three copies, one face)")
if "def _facts_engine" in _ok_gw:
    ok(_fbody(_ok_gw) == _fbody(_ok_st),
       "F4h the gw-suite _facts_engine copy is byte-ident (stub_common / kit / gw suite)")

# F5 no formatting fork: the chips reuse the §0.3 helpers, they never format
# MiB/GiB locally (design rule 3 — values verbatim through mibFromMiB/num).
ok("mibFromMiB" in _fp and "GiB" not in _fp and " MiB" not in _fp,
   "F5a factsPanel has no local MiB/GiB formatting fork (mibFromMiB only)")

# =====================================================================
# H series (issue #22, ticket T7): the 专家热度 section.
# Design record §5/§6/§9; strata-face §51 (webui experts.js probe
# semantics: show iff 200 AND configured:true). The gateway gains NO
# route (decided deviation from the spec's /router/expert-heat mapping —
# the console rides the catch-all with the engine path verbatim; the
# comment lands in gw/routes.py and by the fetch here).
# =====================================================================

# H1 the heat factory stays byte-ident stub<->kit (F4e pattern) — the
# tri-state configured arg (#22) must not fork the two faces.
def _hbody(src):
    i = src.index("def _heat_payload")
    j = min(src.index(x, i + 1) for x in ("\ndef ", "\nclass ") if x in src[i + 1:])
    return src[i:j]
ok(_hbody(_ok_st) == _hbody(_ok_kt),
   "H1 stub_common and the kit carry _heat_payload byte-identically (no drift)")
ok('SIM_STRATA_HEAT", "on"' in _ok_kt and 'HEAT_MODE == "off"' in _ok_kt
   and '_heat_payload(HEAT_MODE != "false")' in _ok_kt,
   "H1b kit SIM_STRATA_HEAT speaks the same tri-state on|false|off as the stub")

# H2 (review fix #4): single source — the heat card/hover copy is tt()
# literals in heatCard/heatHover; the table keeps sec.experts (data-i18n).
_hcopy = (("档案存档 ", "profile saved "), ("约每 ", "auto-saves every ~"),
          (" 分自动存档", " min"),
          ("· 刷新失败，显示上次数据", "· refresh failed, showing last read"),
          ("热度数据不完整，等待下一次存档",
           "heat data incomplete \\u2014 waiting for the next save"),
          ("最热常驻", "warmest"), ("层", " layers"),
          ("专家热度档案存档于 ", "expert heat profile saved "),
          ("最亮=该层第 1 热 · 越暗排名越靠后 · 透明=无档案",
           "brightest = rank 1 in its layer \\u00b7 dimmer = later \\u00b7 clear = unranked"),
          ("滑到格上读该层的保温排名", "hover a cell to read its rank in its layer"),
          ("无档案", "no rank"), ("层 ", "layer "), (" · 专家 ", " · expert "),
          (" · 该层排名 ", " · rank "), ("", " in layer"))
_hdead = sorted(k for k in _qt.get("zh", {}) if k.startswith("heat."))
ok("sec.experts" in _qt.get("zh", {}) and "sec.experts" in _qt.get("en", {}),
   "H2a the live section-label key stays a zh/en pair (H3b pins the data-i18n use)")
ok(_tpairs((_fn_src(js, "heatCard") or "") + (_fn_src(js, "heatHover") or ""), _hcopy),
   "H2b all %d heat screen pairs ride tt() literals in heatCard/heatHover" % len(_hcopy))
ok(not _hdead, "H2c dead heat.* table copies removed (%d left over)" % len(_hdead))

# H3 the shell: hidden whole-section wrapper between the MCP card and the
# dynamic section (design §0.1 order); a 1px in-flow sentinel is the IO
# anchor — a display:none target never intersects, so the probe needs an
# always-visible neighbour at the section's position.
ok('id="experts-sec"' in html and 'id="experts-io"' in html
   and 'style="display:none"' in html[html.index('id="experts-sec"'):html.index('id="experts-sec"') + 90],
   "H3a #experts-sec ships hidden with an in-flow #experts-io sentinel")
ok('data-i18n="sec.experts"' in html and 'id="heat-body"' in html,
   "H3b section label is an i18n key and the card body is #heat-body")
ok(0 <= html.find('id="experts-sec"') and html.find('id="experts-sec"') > html.find('id="mcp-card"')
   and html.find('id="experts-sec"') < html.find('id="sec-dyn"'),
   "H3c experts sits after the monitor block and before 动态 (design §0.1)")

# H4 the gate is a pure function — hidden faces mirror the degraded table:
# 404 hidden, 200 configured:false hidden, 401 hidden, network error
# hidden; only 200+configured:true shows (§5 + strata-face probe semantics).
_hg = _fn_src(js, "heatGate")
ok(bool(_hg), "H4a heatGate is extractable for a real run")
if _hg:
    import json as _js_h
    def _hcase(fnexpr, lang="zh", extra=""):
        """heat expressions over the shared harness."""
        out, err = _ph.expr(js, (extra + fnexpr) if extra else fnexpr, lang)
        if out is None:
            ok(False, "heat node run failed: " + err[:300])
            return None
        return out
    ok(_hcase("heatGate(404,null)") == 0, "H4b 404 face: hidden (never dead UI)")
    ok(_hcase("heatGate(200,{configured:false,ranks:0,rank:[]})") == 0,
       "H4c 200 configured:false face: hidden exactly like the 404 (T70e twin)")
    ok(_hcase("heatGate(401,null)") == 0 and _hcase("heatGate(0,null)") == 0,
       "H4d 401/no-token and a failed fetch also gate closed")
    ok(_hcase("heatGate(200,{configured:true})") == 1, "H4e only 200+configured:true opens")

    # H5 pure formulas, pinned against hand-computed literals (design §5):
    # heatPos is the row-major index->cell map (§9.1 / T70c: rank[19]=1 on
    # the 4x8 face sits at l=2,e=3); heatAlpha is the 0.06+0.94*(1-r/(E-1))^2.2
    # ramp — r0 opaque, r1 ~0.730, tail washes to 0.060.
    _pos = _hcase("heatPos(19,8)")
    ok(_pos == {"l": 2, "e": 3},
       "H5a heatPos(19,8) -> l2 e3: row-major rank[19] face (T70c twin)")
    ok(_hcase("heatAlpha(0,8).toFixed(3)") == "1.000"
       and _hcase("heatAlpha(1,8).toFixed(3)") == "0.730"
       and _hcase("heatAlpha(7,8).toFixed(3)") == "0.060",
       "H5b heatAlpha known values: rank0=1.000 rank1=0.730 rank7=0.060 (E=8, exponent 2.2)")

    # H6 the card renderer is pure over the stub payload (kit-shrunken 4x8,
    # rank (e+3l)%8): meta carries L x E + every_min; digest counts rank<=1
    # per expert (E0 sits top-2 in 2 layers); legend + hover hint ship as
    # the text fallback (never colour alone); a malformed payload degrades
    # in place of the canvas with heat.bad (§5 table), and the stale flag
    # only appends to the meta row.
    import stub_common as _stub_h
    _hp = _stub_h._heat_payload()
    _hc = _hcase("heatCard(%s,0)" % _js_h.dumps(_hp)) or ""
    ok(_hc is not None and "4\u00d78" in _hc and "10" in _hc,
       "H6a meta row renders layers x experts + every_min verbatim")
    ok("E0\u00d72" in _hc and "最热常驻" in _hc and "E1\u00d71" in _hc and "E2\u00d71" in _hc
       and "E3\u00d71" not in _hc,
       "H6b digest: rank<=1 count per expert, top 3 (E0x2,E1x1,E2x1), zh copy")
    ok('id="heatgrid"' in _hc and 'id="heat-read"' in _hc
       and "滑到格上" in _hc and "最亮=" in _hc,
       "H6c canvas + readout + legend/hint text fallback in one card")
    _hcE = _hcase("heatCard(%s,0)" % _js_h.dumps(_hp), lang="en") or ""
    ok("warmest" in _hcE and "hover a cell" in _hcE and "brightest" in _hcE,
       "H6d EN mirror of the whole card")
    _hcB = _hcase("heatCard({configured:true,every_min:10,saved_at:1763560000.0,"
                  "layers:4,experts:8,ranked:0,rank:[]},0)") or ""
    ok("热度数据不完整" in _hcB and 'id="heatgrid"' not in _hcB,
       "H6e malformed payload: heat.bad in place of the canvas, no empty shell")
    _hcS = _hcase("heatCard(%s,1)" % _js_h.dumps(_hp)) or ""
    ok("刷新失败" in _hcS and "4\u00d78" in _hcS,
       "H6f stale flag appends heat.stale and keeps the grid")
    # H6g (review fix #6, red first): engine-sourced numbers never ride
    # HTML/aria raw — every_min is esc()'d, an escaping-hostile payload
    # cannot break out of the meta row (dgEsc discipline, heat's seam).
    _hcX = _hcase("heatCard({configured:true,every_min:'<i>x</i>',saved_at:1763560000.0,"
                  "layers:4,experts:8,ranked:32,rank:new Array(32).fill(0)},0)") or ""
    ok("<i>x</i>" not in _hcX and "&lt;i&gt;x&lt;/i&gt;" in _hcX,
       "H6g every_min is escaped into the meta row (no HTML injection)")
    # H6h (review fix #7, red first): a configured payload WITHOUT saved_at
    # omits the saved segment entirely — never the epoch's local clock
    # printed as fake truth (ADR-0001: absent field = silence, not a zero).
    _hcN = _hcase("heatCard({configured:true,every_min:10,layers:4,experts:8,ranked:32,"
                  "rank:new Array(32).fill(0)},0)") or ""
    ok("档案存档" not in _hcN and "profile saved" not in _hcN and "约每" in _hcN,
       "H6h missing saved_at omits the saved segment (no epoch pseudo-time)")
    # H6i (review fix #6): layers/experts go through the §0.3 num() — the
    # thousands rule is the SAME face the queue stats pinned (Q4j's 1,204).
    _hcV = _hcase("heatCard({configured:true,every_min:10,saved_at:1763560000.0,"
                  "layers:1234,experts:8,ranked:9872,rank:new Array(9872).fill(0)},0)") or ""
    ok("1,234\u00d78" in _hcV and "1234\u00d78" not in _hcV,
       "H6i layers x experts ride num() thousands formatting in meta (and aria)")

# H7 fetch seam: the catch-all path verbatim with the model selector (the
# decided deviation — NOT a /router/expert-heat mapping; gw/routes.py
# carries the matching comment). First probe on first intersect (_heat1),
# model switch re-probes like the MCP card; one fetch, one .catch (S7).
ok("api/expert-heat?model=" in js and 'router/expert-heat' not in js,
   "H7a the probe rides the catch-all (api/expert-heat?model=) — zero new gateway route")
ok("_heat1" in js and '"experts-io"' in js and '"experts-sec"' in js,
   "H7b IO gates the first probe off the in-flow sentinel then follows the section")
_hio = _fn_src(js, "heatIo")
ok(bool(_hio) and "isIntersecting" in _hio and "_heat1" in _hio
   and "setInterval(_heatTick,30000)" in _hio and "clearInterval(_heattimer)" in _hio,
   "H7c the 30 s timer lives ONLY inside the IO lifecycle (start on enter, clearInterval on leave)")
ok(js.count("setInterval(_heatTick,30000)") == 1 and "clearInterval(_heattimer)" in js
   and "clearInterval(_heattimer)" in _hio,
   "H7d the one new timer is uniquely paired with its clearInterval (Q5a's eight)")
_htk = _fn_src(js, "heatTick")
ok(bool(_htk) and "fetchHeat" in _htk and "setInterval" not in _htk and "IntersectionObserver" not in _htk,
   "H7e heatTick only re-fetches — no IO, no timer inside the tick")
_fh2 = _fn_src(js, "fetchHeat")
ok(bool(_fh2) and ".catch(" in _fh2 and "setInterval" not in _fh2,
   "H7f the one heat fetch carries its .catch (S7 balance) — no timer inside")
_sm3 = _fn_src(js, "selectModel")
ok(bool(_sm3) and "fetchHeat()" in _sm3, "H7g model switch re-probes the heat face (per-model truth)")

# H8 zero synthesis: the grid paints ONLY the engine rank[] cells through
# the pinned formulas — layers/experts/rank read from the payload, nothing
# is invented (ADR-0001).
_hd = _fn_src(js, "heatDraw")
ok(bool(_hd) and "heatAlpha(" in _hd and "d.layers" in _hd and "d.experts" in _hd
   and "rank" in _hd,
   "H8a heatDraw consumes d.layers/d.experts/d.rank via heatAlpha — engine array only")
_ph = _fn_src(js, "paintHeat")
ok(bool(_ph) and "_h!==" in _ph and "fetch" not in _ph,
   "H8b paintHeat repaints under the K27 guard and touches no fetch")
_hr = _fn_src(js, "heatRepaint")
ok(bool(_hr), "H8c heatRepaint exists for the theme/lang canvas re-read (--s)")
ok('applyTheme(root.dataset.theme==="dark"?"light":"dark")' in js
   and re.search(r'getElementById\("theme"\)\.onclick=function\(\)\{[^}]*heatRepaint', js)
   and re.search(r'function applyLang\(\)\{.*heatRepaint\(\);', js, re.S),
   "H8d repaint is hooked next to the theme click and applyLang (design §5)")


# ---- P: monitor board panels (issue #26, T1) ------------------------------
# The board face becomes pure panels - payload in, HTML out - the same shape
# the queue/cache/MCP/facts panels already had, and one harness for all of them
# (tests/panel_harness.py). What is pinned:
#   P0  the harness runs the whole board over engine-shaped faces and starts
#       no timer while doing it;
#   P1  equivalence: the board writes byte-identical markup to the capture taken
#       from the PRE-refactor app.js (tests/fixtures/monitor_face_golden.json,
#       regenerate with tests/capture_monitor_face.py) - that is the proof the
#       page output did not change, not a pair of eyes;
#   P2  every board face is a top-level function the seam can extract and run;
#   P3  discipline: a panel body holds no fetch, no timer, no DOM, and reads its
#       payload argument - while the page loops stay exactly eight;
#   P4  each panel, run on its own, produces exactly what the pre-refactor board
#       wrote into that element, plus the figures/dashes an operator reads;
#   P5  single source: every board screen pair rides a tt() literal inside a panel.
import json as _pj
import panel_harness as _ph
import monitor_faces as _faces

_gold_path = os.path.join(ROOT, "tests", "fixtures", "monitor_face_golden.json")
ok(os.path.isfile(_gold_path), "P0a the board has a golden face to be held to")
_gold = (_pj.loads(open(_gold_path, encoding="utf-8").read())
         if os.path.isfile(_gold_path) else {})


def _pdiff(got, want):
    """The first byte-level disagreement, named by element id - never a wall of diff.
    One id is skipped by name: the run-window span card, an element an older capture
    could not have had. P1d pins that every live face really carries it, so the skip
    cannot hide a lost card."""
    for _k in sorted(set(want) | set(got or {})):
        if _k == "mon-speed":
            continue
        if (got or {}).get(_k) != want.get(_k):
            _g = (got or {}).get(_k, "<element not written>")
            _w = want.get(_k, "<element not written>")
            _i = next((n for n in range(min(len(_g), len(_w))) if _g[n] != _w[n]),
                      min(len(_g), len(_w)))
            return ("\n    %s @%d\n      was: %s\n      now: %s"
                    % (_k, _i, _w[max(0, _i - 50):_i + 50], _g[max(0, _i - 50):_i + 50]))
    return ""

_runs = {}
for _fid in sorted(_faces.FACES):
    for _lang in ("zh", "en"):
        _key = _fid + "|" + _lang
        _blob, _err = _ph.board_face(js, _faces.FACES[_fid], _lang)
        ok(_blob is not None, "P0b the board renders under the shim: " + _key
           + ("" if _blob else " :: " + _err[:200]))
        if _blob:
            _runs[_key] = _blob
            ok(_blob["timers"] == [],
               "P0c load+render started no timer: " + _key)

# P1d the single id an older capture may lack is the run-window span card: a
# card added since may appear (its own W-pins guard it), but the exception is
# named here and every live face must really carry it.
ok(all("mon-speed" in (_gold.get(_kk) or {}) for _kk in _gold),
   "P1d every live face carries the span card, the only id older captures lack")

# the compared ids are the board's face; the "updated Ns ago" chips speak the
# wall clock and stay out of the comparison (monitor_faces.COMPARED says which)
for _key in sorted(_gold):
    _w = (_runs.get(_key) or {}).get("writes") or {}
    _miss = [k for k in _faces.COMPARED if k not in _w]
    ok(not _miss, "P1 face " + _key + " still writes every board element"
       + (" :: missing " + ",".join(_miss) if _miss else ""))
    _d = _pdiff({k: _w[k] for k in _faces.COMPARED if k in _w}, _gold[_key])
    ok(_key in _runs and _d == "",
       "P1 board face " + _key + " is byte-ident to the pre-refactor capture" + _d)

_PANELS = ("monState", "stateLabel", "ramPct", "ctxTile", "ctxParts", "ctxLegend", "cacheTile", "ramTile",
           "monTiles", "monTilesPh", "monTotals", "monRows", "monRowsHint",
           "modelTile", "modelRow", "modelRowPh",
           "mergedRows", "speedRows", "speedRange", "widePanel", "wideIn",
           "showAllBtn", "speedWindow", "speedAgg", "monLimit",
           "hwSample", "hwAverages", "busyPanel",
           "gpuSub", "pcieWeak", "pcieHead")
_pb = {}
for _pn in _PANELS:
    _pb[_pn] = _ph.fn_src(js, _pn)
    ok(bool(_pb[_pn]), "P2 " + _pn + " is a top-level panel the seam can drive")

for _pn in sorted(_pb):
    _b = _pb[_pn]
    if not _b:
        continue
    ok("fetch" not in _b, "P3 " + _pn + " asks for nothing: no fetch in the body")
    ok("setInterval" not in _b and "setTimeout" not in _b,
       "P3 " + _pn + " starts no timer of its own")
    ok("document." not in _b and "getElementById" not in _b,
       "P3 " + _pn + " touches no DOM - it returns markup, the board places it")
    ok("mon.data" not in _b,
       "P3 " + _pn + " reads its payload argument, not the poll global")
ok(js.count("setInterval") == 8,
   "P3a panelising the board added no loop: the eight setInterval stay eight")
# P4 a panel run on its own must produce exactly what the board wrote there
# before the extraction (golden = the pre-refactor capture), and it must carry
# the figures an operator reads: engine numbers verbatim, and a dash with the
# engine's own reason when a field is absent (ADR-0002 - never a synthesis).
def _pn_eq(name, args, face, eid, lang="zh"):
    """panel(args...) output == the pre-refactor markup for element eid."""
    got, err = _ph.panel(js, name, args, lang=lang)
    want = _gold.get(face + "|" + lang, {}).get(eid)
    if want is None:
        ok(False, "P4 no golden markup for " + face + "/" + lang + " #" + eid)
        return ""
    if got is None:
        ok(False, "P4 " + name + " run failed :: " + err[:200])
        return ""
    ok(got == want, "P4 " + name + " alone == pre-refactor #" + eid
       + " (" + face + "/" + lang + ")")
    return got

_hbusy = _faces.FACES["busy"]["payload"]
_hsparse = _faces.FACES["sparse"]["payload"]
_hoff = _faces.FACES["off"]["payload"]
_mt = _pn_eq("monTiles", [_hbusy, True, {"power": 313, "temp": 74, "span": "busy", "capPct": 86}], "busy", "mon")
if _mt:
    ok(">41.7<" in _mt and "上下文填充" in _mt and "6.9K / 256K tok" in _mt,
       "P4b live tok_s + the engine window arithmetic ride the tiles unchanged")
    ok(">7,711<" in _mt and "Gen4 x16" in _mt and ">9.8<" in _mt,
       "P4c slots, the trained PCIe link and the transfer rate stay verbatim")
    ok("SomeGPU 24G" in _mt and 'viewBox="0 0 100 32"' in _mt
       and "pbar warm" in _mt and "pbar ram" in _mt,
       "P4d the gpu name escapes, the sparklines and both band bars survive")
_pn_eq("monTiles", [_hsparse, True, {"power": None, "temp": None, "span": "忙区间均值", "capPct": None}], "sparse", "mon")
_pn_eq("monTiles", [_hoff, False, {"power": 344, "temp": 91, "span": "busy", "capPct": 98}], "off", "mon")
_mt2 = _ph.panel(js, "monTiles", [_hsparse, True, {"power": None, "temp": None, "span": "忙区间均值", "capPct": None}])[0] or ""
ok("需 psutil" in _mt2 and "\u2013" in _mt2 and "262144" not in _mt2,
   "P4e an absent field stays a dash with the engine's reason - no window, no zero")
_mtph = _pn_eq("monTilesPh", [], "nometrics", "mon")
ok("载入后点亮" in _mtph and 'viewBox="0 0 100 32"' in _mtph,
   "P4f the no-metrics face is a panel too: placeholder tiles, same band rows")
_rows = _pn_eq("monRows", [_hbusy, 12], "busy", "mon-tb")
ok(_rows.count("<tr>") == 3 and "91.2%" in _rows and "+8.4% PCIe" in _rows,
   "P4g the retained rows and the hit-rate face render as before")
ok("16:00" in _rows and 'class="fin len"' in _rows and 'class="fin stop"' in _rows,
   "P4h row times ride tstr() over the engine epoch; finish codes keep their words")
_pn_eq("monRows", [_hsparse, 12], "sparse", "mon-tb")
_pn_eq("monRows", [_hbusy, 12], "busy", "mon-tb", lang="en")
_hint = _pn_eq("monRowsHint", [_hbusy, 12], "busy", "mon-hint")
ok("留存 44 条" in _hint and "最近 3 条" in _hint,
   "P4i the run-window note states the count the engine keeps AND the rows this face really has")
_pn_eq("monRowsHint", [_hsparse, 12], "sparse", "mon-hint")
_tot = _pn_eq("monTotals", [_hbusy], "busy", "mon-strip")
ok("11月24日 10:26" in _tot and "<b>12</b> 次请求" in _tot and "<b>19,000</b>" in _tot,
   "P4j the totals line names the window it speaks for, engine numbers only")
_tot0 = _pn_eq("monTotals", [_hsparse], "sparse", "mon-strip")
ok("本次会话尚无请求" in _tot0,
   "P4k an all-zero totals window says so plainly, inventing no averages")
_toten = _pn_eq("monTotals", [_hbusy], "busy", "mon-strip", lang="en")
ok("Nov 24 10:26" in _toten and "(cached <b>22,000</b>)" in _toten,
   "P4l the EN totals mirror: same numbers, same pinned clock")
_ctx = _ph.panel(js, "ctxTile", [_hbusy, True])[0] or ""
_ctxr = _ph.panel(js, "ctxTile", [_hoff, True])[0] or ""
ok(_ctx and _ctx in _mt and "6.9K / 256K tok" in _ctx,
   "P4m ctxTile returns the very tile the board places in the speed band")
ok("24.6K / 128K tok" in _ctxr and _ctxr not in _mt,
   "P4n the reading face computes its own fill - nothing carries over")
_cc = _ph.panel(js, "cacheTile", [_hbusy])[0] or ""
_ram = _ph.panel(js, "ramTile", [_hbusy])[0] or ""
ok(_cc in _mt and _ram in _mt,
   "P4o the expert-cache and RAM tiles compose the band grid unchanged")
_st = _ph.panel(js, "monState", [_hbusy, True])[0]
_st2 = _ph.panel(js, "monState", [_hoff, False])[0]
ok(_st == "generating" and _st2 == "unloaded",
   "P4p state follows live.state; an off-post backend forces unloaded")
_rp = _ph.panel(js, "ramPct", [_hbusy])[0]
ok(isinstance(_rp, float) and abs(_rp - 89.7) < 0.05,
   "P4q the RAM level figure is the engine's own ratio, not a second reading")

# P5 single source: the board's copy lives as tt() pairs inside the panels -
# the rule the Q/C/M/F series already hold, now for the board itself.
_psrc = ("\n".join(_b for _b in _pb.values() if _b) + _ph.var_src(js, "TILES")
         + _ph.var_src(js, "BANDS") + _ph.var_src(js, "FIN")
         + _ph.var_src(js, "MF_TT") + _ph.var_src(js, "MFLOWS"))
_pcopy = (("解码速度","decode speed"),("预填速度","prefill speed"),("GPU 负载","GPU load"),("显存占用","VRAM use"),("GPU 温度","GPU temp"),("GPU 功耗","GPU power"),("PCIe→显存","PCIe→VRAM"),("磁盘读取","disk read"),("上下文填充","ctx fill"),("最近请求占窗口比","recent req / window"),("显存专家缓存","expert cache"),("槽","slots"),("热专家占显存比","hot experts / VRAM"),("系统内存","system RAM"),("载入后点亮","lights up once loaded"),("利用率","util"),("负载","load"),("需 psutil","psutil needed"),("共 ","total "),("上限 ","cap "),("阈值 90°C","thresh 90°C"),(" 核 · "," cores · "),(" 线程"," threads"),("写 ","write "),("% 显存","% VRAM"),(" GB · 水位 "," GB · floor "),("待机","standby"),("读提示词","prompt decode"),("生成中","generating"),("排队中","queued"),("已卸载","offloaded"),("异常","stale"),("decode · 运行均值","decode · run mean"),("运行均值","run mean"),("上次请求","last req"),("等待首次","awaiting first"),("prefill · 运行均值","prefill · run mean"),("当前 decode","current decode"),("当前 prefill","current prefill"),("自 ","since "),(" 起：<b>"," · <b>"),("</b> 次请求 · 读取 prompt <b>","</b> reqs · prompt reads <b>"),("（复用 <b>"," (cached <b>"),("</b>） · 生成 <b>","</b>) · generated <b>"),("启动","booted"),("本次会话尚无请求——统计从引擎启动起累计","no requests this session — counters run since engine start"),("尚无请求记录 —— 开工后，每一次生成都会逐行落在这张表里","no requests yet — every generation lands here, one row at a time"),("留存 ","kept "),(" 条 · 表内显示最近 "," rows · the table shows the newest "),(" 条 · 表内显示全部取回的 "," rows · the table shows every row in hand: "),(" 条",""),("推理速度","inference"),("主机","host"),("GPU 与显存","GPU & VRAM"),("模型名","model"),("模型","model"),("GPU 与显存","GPU & VRAM"),("引擎版本","engine version"),("每次请求","per request"),("前缀复用","prefix reuse"),("统计窗口","run window"),("上下文 · 引擎自报","context · as the engine reports"),(" 进"," in"),(" 出"," out"),(" 请求"," reqs"),("引擎自报","as the engine reports"),("读入中","reading"),("生成中","answer"),("余量","free"),(" 显存"," vram"),("卡 ","card "),("PCIe 最弱链路 ","weakest PCIe link "),("（低于该卡槽位能力）"," (below this card slot capability)"),("显示全部","show all"),("只看最近","show fewer"),("起","since"),(" 请求"," reqs"),("显示全部","show all"),("只看最近","show fewer"),("窗口保留","rows kept"),("样本","samples"),("保留窗口 · 引擎自报上限","retained window"),("最低","min"),("最高","max"))
ok(_tpairs(_psrc, _pcopy),
   "P5 all %d board screen pairs ride tt() literals in the panels/tables" % len(_pcopy))
# P6 the anchor: the board now opens with the model card, and the card is the
# engine's own words only - no fallback, no literal (ADR-0002).
_oldp = os.path.join(ROOT, "tests", "fixtures", "monitor_face_pre_t3.json")
ok(os.path.isfile(_oldp), "P6a the pre-anchor golden is kept beside the live one")
_pre = json.load(io.open(_oldp, encoding="utf-8")) if os.path.isfile(_oldp) else {}
_DASH = "\u2013"
_mr = _ph.panel(js, "modelRow", [_hbusy, True])[0] or ""
ok("stub:aaa-m1" in _mr and "v0.1.56" in _mr and "ctxwin" not in _mr
   and "引擎自报" in _mt and "K tok" in _mt,
   "P6c the card names the model and version; the window is stated once, on the gauge")
_mt_en = _ph.panel(js, "monTiles", [_hbusy, True, {"power": 313, "temp": 74, "span": "busy", "capPct": 86}], lang="en")[0] or ""
ok(">41.7<small>tok/s</small>" in _mt and "当前 decode" in _mt and "prefill · 运行均值" in _mt
   and "最低 41.6" in _mt and "45.7" in _mt and "984" in _mt and "2042" in _mt
   and "min 41.6 – max 45.7" in _mt_en and "min 984 – max 2042" in _mt_en,
   "P6d-1 one speed tile carries current, run mean and the window span together")
ok("运行均值 40.2" in _mt and "运行均值 1980.4" in _mt
   and "run mean 40.2" in _mt_en and "run mean 1980.4" in _mt_en,
   "P6d-2 the speed subs carry the engine own means 40.2 and 1980.4, not just the words")
_mtr = _ph.panel(js, "monTiles", [_hoff, True, {}])[0] or " "
ok("运行均值 2110" in _mtr and _mtr.count("运行均值") == 1 and "上次请求" in _mtr,
   "P6d-3 the reading face names the one mean the engine reports and claims no other")
_mtp = _ph.panel(js, "monTiles", [_hsparse, True, {}])[0] or " "
ok("运行均值" not in _mtp and "最低" not in _mtp and "按窗口合计" not in _mtp,
   "P6d-4 a live with no *_mean fields claims no mean, prints no span, no bare label")
_idle = dict(_hbusy, live=dict(_hbusy["live"], state="idle", tok_s=None, tok_s_mean=None, prefill_tok_s_mean=None))
_mtidle = _ph.panel(js, "monTiles", [_idle, True, {}])[0] or " "
ok("运行均值" not in _mtidle and ">41.8<small>tok/s</small>" in _mtidle
   and "按窗口合计" not in _mtidle and "463" not in _mtidle and "1980.4" not in _mtidle,
   "P6d-5 the idle face aggregates its own rows (41.8 t/s over the retained rows), never the whole-window total nor a mean it has no field for")
ok("ctxwin" not in _mr and "perreq" not in _mr and "by.reuse=" not in js
   and ">41.6 t/s<" not in _mr and ">463 t/s<" not in _mr and ">3.4K" not in _mr,
   "P6d nothing on the board says the window, the reuse share or an average twice")
_mrs = _ph.panel(js, "modelRow", [_hsparse, True])[0] or ""
_mtsp = _ph.panel(js, "monTiles", [_hsparse, True, {}])[0] or ""
ok(_mtsp.count(">" + _DASH + "<") >= 4,
   "P6e an older engine leaves every absent figure a dash, not a guess (%d seen)" % _mtsp.count(">" + _DASH + "<"))
ok("v0.1.40" in _mrs and "262.1K" not in _mrs and "262.1K" not in _mt,
   "P6f the version still reads, and no number is stated twice on the board")
_mrp = _ph.panel(js, "modelRowPh", [])[0] or ""
ok(_mrp.count(">" + _DASH + "<") >= 2 and "载入后点亮" in _mrp,
   "P6g the pre-load face carries the same two card cells, every figure quiet")
# K45 (defect 1, the owner rule): one definition end to end on a speed card. The
# printed value IS the aggregate over the very rows the printed 最低/最高 walk, so
# it can never land outside the figures beside it - the property read by eye.
def _k45_cards(markup):
    """the two speed cards as {label: (printed value, printed min, printed max, sub)}"""
    out = {}
    for _m in re.finditer('<div class="lab">(解码速度|预填速度)</div>.*?'
                          '<div class="val">(.*?)</div><div class="sub">(.*?)</div>',
                          markup, re.S):
        def _fig(txt, pat):
            _r = re.search(pat, txt)
            return None if not _r else float(_r.group(1).replace(",", ""))
        out[_m.group(1)] = (_fig(_m.group(2), r"(-?[0-9][0-9,]*(?:\.[0-9]+)?)"),
                            _fig(_m.group(3), r"最低 (-?[0-9][0-9,]*(?:\.[0-9]+)?)"),
                            _fig(_m.group(3), r"最高 (-?[0-9][0-9,]*(?:\.[0-9]+)?)"),
                            _m.group(3))
    return out


def _k45_outside(cards, eps):
    """a value outside its own span, allowing for the rounding that card does"""
    bad = {}
    for _lab, (_v, _lo, _hi, _sub) in cards.items():
        if _v is None or _lo is None or _hi is None:
            continue
        if _v + eps[_lab] < _lo or _v - eps[_lab] > _hi:
            bad[_lab] = (_v, _lo, _hi)
    return bad


_K45_EPS = {"解码速度": 0.05, "预填速度": 0.5}
_k45b = _k45_cards(_mt)
_k45i = _k45_cards(_mtidle)
ok(not _k45_outside(_k45b, _K45_EPS),
   "K45a the busy card value lies between the 最低 and 最高 beside it: %s" % _k45b)
ok(not _k45_outside(_k45i, _K45_EPS),
   "K45b the no-mean face keeps the same invariant: %s" % _k45i)
# the aggregate recomputed here, over the rows the span walks: arithmetic over the
# engine own fields (prompt_read / prompt_ms, decode_tok_s / decode_ms), never a
# second reading of the same window (ADR-0002).
_k45_rows = [r for r in _hbusy["requests"] if r.get("prompt_ms")]
_k45_pre = (sum(r["prompt_read"] if r.get("prompt_read") is not None
                else r["prompt_tokens"] - r["reused"] for r in _k45_rows)
            / (sum(r["prompt_ms"] for r in _k45_rows) / 1000.0))
_k45_dec = (sum(r["decode_tok_s"] * r["decode_ms"] for r in _k45_rows)
            / sum(r["decode_ms"] for r in _k45_rows))
_k45ag = _ph.panel(js, "speedAgg", [_hbusy["requests"]])[0]
ok(abs(_k45ag["prefill"] - _k45_pre) < 1e-6 and abs(_k45ag["decode"] - _k45_dec) < 1e-6,
   "K45c the aggregate is read-tokens over the engine prompt_ms (%.2f t/s) and the same "
   "weighing over decode_ms (%.2f t/s)" % (_k45_pre, _k45_dec))
ok(_k45i["预填速度"][0] == round(_k45_pre)
   and _k45i["解码速度"][0] == round(_k45_dec * 10) / 10.0,
   "K45d the tile value IS that aggregate over the same rows: %.0f prefill, %.1f decode"
   % (_k45_pre, _k45_dec))

# K46 (defect 2): a phrase in the sub-line never ships without its number.
ok("按窗口合计" not in js and "from the window totals" not in js,
   "K46a the label that carried no figure is out of the source for good")
ok(_k45b["解码速度"][3] == "当前 decode · 运行均值 40.2 – 最低 41.6 – 最高 45.7"
   and _k45b["预填速度"][3] == "prefill · 运行均值 1980.4 – 最低 984 – 最高 2042",
   "K46b the busy subs name every figure they print: %r / %r"
   % (_k45b["解码速度"][3], _k45b["预填速度"][3]))
ok(_k45i["解码速度"][3] == "最低 41.6 – 最高 45.7"
   and _k45i["预填速度"][3] == "最低 984 – 最高 2042",
   "K46c the no-mean subs hold no bare label, only the span they can figure: %r / %r"
   % (_k45i["解码速度"][3], _k45i["预填速度"][3]))
ok(_k45_cards(_mtsp)["解码速度"][3] == "等待首次"
   and _k45_cards(_mtsp)["预填速度"][3] == "等待首次",
   "K46d with nothing measured the sub states the state, never a phrase over a dash")
# a face the aggregate cannot weigh: the engine rated the rows but never stated
# their seconds, so the newest row own figure has to stand on its own.
_nfw = dict(_hbusy,
            live=dict(_hbusy["live"], state="idle", tok_s=None, tok_s_mean=None,
                      prefill_tok_s_mean=None),
            requests=[{"id": 92, "gen": 3, "time": 1764000200.0, "finish": "cancel",
                       "prompt_tokens": 100, "reused": 0, "output_tokens": 30,
                       "decode_ms": None, "decode_tok_s": 60.0, "duration_s": 1.0,
                       "hit_rate": None},
                      {"id": 93, "gen": 3, "time": 1764000100.0, "finish": "cancel",
                       "prompt_tokens": 80, "reused": 0, "output_tokens": 20,
                       "decode_ms": None, "decode_tok_s": 30.0, "duration_s": 1.0,
                       "hit_rate": None}],
            totals={"requests": 2, "prompt_tokens": 180, "reused": 0, "output_tokens": 50,
                    "prompt_ms": 0.0, "decode_ms": 0.0, "since": 1763980000.0})
_k45n = _k45_cards(_ph.panel(js, "monTiles", [_nfw, True, {}])[0] or " ")
ok(_k45n["解码速度"][0] == 60.0 and _k45n["解码速度"][3] == "最低 30 – 最高 60",
   "K45e an unweighable window falls back to the newest row own figure, beside its own span: %r"
   % (_k45n["解码速度"],))
ok(not _k45_outside(_k45n, _K45_EPS),
   "K45f the value-in-span invariant holds on that face too: %s" % _k45n)
ok('grid-template-columns:repeat(4,minmax(0,1fr))' in css and 'gap:14px' in css
   and 'grid-template-columns:repeat(2,minmax(0,1fr))' in css,
   "K43a the wall is a fixed 4-up grid (2-up narrow) with one gap rhythm")
def _k44_spans(markup):
    """the cards of one band section, in markup order, as the columns each takes"""
    out = []
    for _cls in re.findall(r'<div class="(tile[^"]*)"', markup):
        _w = _cls.split()
        if "span2" in _w:
            out.append(2)
        elif any(_x.startswith("span") for _x in _w):
            out.append(0)                     # a third size: never legal here
        else:
            out.append(1)
    return out


def _k44_rows(spans, cols):
    """pack the cards into rows of `cols` columns and report what each row carries,
    so a row left short reads as a hole instead of passing unnoticed"""
    rows, cur = [], 0
    for _s in spans:
        if _s == 0 or _s > cols:
            return [-1]
        if cur + _s > cols:
            rows.append(cur)
            cur = _s
        else:
            cur += _s
    rows.append(cur)
    return rows

_k43b = re.findall(r'<section class="mgrp"[^>]*>(.*?)</section>', _mt, re.S)
_k43c = [_k44_spans(_s) for _s in _k43b]
ok(_k43c == [[2, 2], [1, 1, 2], [2, 2], [1, 1, 1, 1], [1, 1, 1, 1]],
   'K43b five bands, and each one says how wide its cards are: the two model cards, the '
   'three inference cards (the gauge is a half-row), the window paired with the samples, '
   'then the GPU row and the host row of four quarters')
ok(all(all(_r == 4 for _r in _k44_rows(_sp, 4)) for _sp in _k43c),
   'K43c every band fills its 4-column rows completely: no hole, no full-row card')
ok(not re.findall('<em>([^<]*)</em>', _mt + _mtsp) or all(
    re.fullmatch('[-0-9.,KM\u2013\u2014]+', x)
    for x in re.findall('<em>([^<]*)</em>', _mt + _mtsp)),
   'K43d every legend figure is a number or a dash, never an unevaluated expression')
# a quote-splice that never evaluates must never reach the page, in any captured face
_k43e = [v for _f in _gold.values() for k2, v in (_f or {}).items() if 'pre' not in k2 and 'anchor' not in k2]
ok(not any(('+ DASH +' in v or 'dashTxt(' in v or '+ tt(' in v) for v in _k43e),
   'K43e no captured face carries an unevaluated expression of any kind')

# K44 (the owner rule, pinned as an INVARIANT rather than as today's numbers): the wall
# is a tidy grid of exactly two card sizes - a quarter of the row or half of it - and no
# row starts before the one above it is completely filled. Walks the #mon markup of every
# captured face, the quiet placeholder faces included.
_k44bad = {}
for _fk in sorted(_gold):
    _fmark = (_gold[_fk] or {}).get('mon') or ''
    _fsecs = re.findall(r'<section class="mgrp"[^>]*>(.*?)</section>', _fmark, re.S)
    if not _fsecs:
        _k44bad[_fk] = 'the face carries no band section at all'
        continue
    for _si, _s in enumerate(_fsecs):
        _sp = _k44_spans(_s)
        if not _sp:
            _k44bad['%s#%d' % (_fk, _si)] = 'a band with no cards'
        elif 0 in _sp:
            _k44bad['%s#%d' % (_fk, _si)] = 'a card spans more than half the row: %s' % _sp
        elif any(_r != 4 for _r in _k44_rows(_sp, 4)):
            _k44bad['%s#%d' % (_fk, _si)] = 'a row is left short: cards=%s rows=%s' % (
                _sp, _k44_rows(_sp, 4))
ok(not _k44bad,
   'K44a all %d captured faces tile their bands into complete 4-column rows'
   % len(_gold)
   + ('' if not _k44bad else ' :: ' + '; '.join('%s: %s' % _kv for _kv in sorted(_k44bad.items())[:4])))
_k44sizes = sorted({x for _fk in sorted(_gold)
                    for _s in re.findall(r'<section class="mgrp"[^>]*>(.*?)</section>',
                                         (_gold[_fk] or {}).get('mon') or '', re.S)
                    for x in _k44_spans(_s)})
ok(_k44sizes == [1, 2],
   'K44b only two card sizes exist anywhere on the wall, a quarter and a half (saw %s)'
   % _k44sizes)
_k44shape = {tuple(tuple(_k44_spans(_s)) for _s in
                  re.findall(r'<section class="mgrp"[^>]*>(.*?)</section>',
                             (_gold[_fk] or {}).get('mon') or '', re.S))
             for _fk in sorted(_gold)}
ok(len(_k44shape) == 1 and next(iter(_k44shape)) ==
   ((2, 2), (1, 1, 2), (2, 2), (1, 1, 1, 1), (1, 1, 1, 1)),
   'K44c every face, live or placeholder, composes the same five bands at the same sizes: %s'
   % sorted(_k44shape))
_k44thin = {}
for _fk in sorted(_gold):
    for _si, _s in enumerate(re.findall(r'<section class="mgrp"[^>]*>(.*?)</section>',
                                        (_gold[_fk] or {}).get('mon') or '', re.S)):
        _sp = _k44_spans(_s)
        if any(_r != 2 for _r in _k44_rows(_sp, 2)):
            _k44thin['%s#%d' % (_fk, _si)] = 'cards=%s rows=%s' % (_sp, _k44_rows(_sp, 2))
ok(not _k44thin,
   'K44d the wall stays full at the 2-up breakpoint too (a half-row card simply takes the '
   'whole narrow row, so nothing orphans)'
   + ('' if not _k44thin else ' :: ' + '; '.join('%s: %s' % _kv for _kv in sorted(_k44thin.items())[:4])))
ok('.mgrp .tile.span2{grid-column:span 2}' in css and '.mgrp.wide' not in css
   and '.mgrp>div{' not in css and 'style="--c:' not in js and '<div class="mrow">' not in js,
   'K44e the span rides in the markup, not in a wrapper: the wide / mrow / --c scaffolding is gone')


# W series (T4): the run window — the engine's own retained count drives the
# table size, the widened pull merges rows without inventing them, and the
# min/max are arithmetic over the rows the engine reported (ADR-0002).
_pre4 = json.load(io.open(os.path.join(ROOT, "tests", "fixtures", "monitor_face_pre_t4.json"),
                          encoding="utf-8"))
_tb_new = (_gold.get("busy|zh") or {}).get("mon-tb") or ""
_tb_old = (_pre4.get("busy|zh") or {}).get("mon-tb") or ""
ok(_tb_new.count("<tr>") == _tb_old.count("<tr>") == 3,
   "W1 the busy face has fewer requests than either cap, so the table itself did not grow")
_hint_new = (_gold.get("busy|zh") or {}).get("mon-hint") or ""
ok("44" in _hint_new and "最近 3 条" in _hint_new and "最近 12 条" not in _hint_new,
   "W2 the hint states the engine kept 44 and the 3 rows this face really has in hand")
_mr3 = _ph.panel(js, "mergedRows", [_hbusy, _hbusy["requests"]])[0]
ok(len(_mr3) == 3, "W3a no widened pull: the merged set is exactly the payload rows")
_wide3 = [dict(_hbusy["requests"][0]),
          {"id": 91, "time": 1764000060.0, "finish": "stop", "prompt_tokens": 10,
           "reused": 5, "output_tokens": 2, "prompt_ms": 100.0, "decode_ms": 500.0,
           "decode_tok_s": 4.0, "duration_s": 1.0, "hit_rate": 0.5}]
_mr4 = _ph.panel(js, "mergedRows", [_hbusy, _wide3])[0]
ok(len(_mr4) == 4 and _mr4[0]["id"] == 91,
   "W3b widened rows join the set, newest first")
_mr5 = _ph.panel(js, "mergedRows", [_hbusy, list(_hbusy["requests"])[::-1]])[0]
ok(len(_mr5) == 3, "W3c merging a payload with itself adds no phantom rows")
_bb = _ph.panel(js, "showAllBtn", [_hbusy, False, 12])[0]
ok(_bb["visible"] and "显示全部" in _bb["label"] and "44" in _bb["label"],
   "W0a a bigger retained window shows the toggle with the engine own count")
_bb2 = _ph.panel(js, "showAllBtn", [_hbusy, True, 12])[0]
ok(_bb2["open"] and "只看最近" in _bb2["label"], "W0b the open face reads show-fewer")
_bb3 = _ph.panel(js, "showAllBtn", [dict(_hbusy, requests_kept=3), True, 12])[0]
ok(not _bb3["visible"] and not _bb3["open"] and "(" not in _bb3["label"],
   "W0c a small window hides the toggle: the board never invents a count")
# W0d/W0e (defect 3): the run-window toggle is a real control - the open face
# renders every kept row, the collapsed face the newest dozen, and the note under
# the table says which face the reader is looking at.
_w20 = [{"id": 300 + _i, "gen": 3, "time": 1764000300.0 + _i, "finish": "stop",
         "prompt_tokens": 500, "reused": 100, "prompt_read": 400, "prompt_total": 500,
         "output_tokens": 50, "prompt_ms": 200.0, "decode_ms": 1000.0,
         "decode_tok_s": 50.0, "duration_s": 1.2, "hit_rate": 0.2} for _i in range(20)]
_d20 = dict(_hbusy, requests=_w20, requests_kept=20)
_w0lim = _ph.panel(js, "monLimit", [_d20, False, _w20])[0]
_w0open = _ph.panel(js, "monLimit", [_d20, True, _w20])[0]
_w0r1 = (_ph.panel(js, "monRows", [_d20, _w0lim])[0] or "").count("<tr>")
_w0r2 = (_ph.panel(js, "monRows", [_d20, _w0open])[0] or "").count("<tr>")
ok(_w0lim == 12 and _w0open == 20 and _w0r1 == 12 and _w0r2 == 20 and _w0r2 != _w0r1,
   "W0d the toggle moves the table: 20 kept rows land as %d collapsed, %d open"
   % (_w0r1, _w0r2))
_w0h1 = _ph.panel(js, "monRowsHint", [_d20, _w0lim, False])[0]
_w0h2 = _ph.panel(js, "monRowsHint", [_d20, _w0open, True])[0]
ok("最近 12 条" in _w0h1 and "全部取回的 20 条" in _w0h2 and _w0h1 != _w0h2,
   "W0e the note states which face is showing: %r vs %r" % (_w0h1, _w0h2))
ok(_ph.panel(js, "monRows", [_d20, _w0open])[0].count("<tr>")
   == (_gold.get("busy|zh") or {}).get("mon-tb", "").count("<tr>") + 17,
   "W0f the open face really carries the rows the collapsed one hides")
_sr = _ph.panel(js, "speedRange", [_hbusy["requests"]])[0]
ok(abs(_sr["decode"]["min"] - 41.6) < 0.05 and abs(_sr["decode"]["max"] - 45.7) < 0.05
   and _sr["decode"]["n"] == 3,
   "W4a the decode span is the slowest/fastest of the reported rows, not a guess")
ok(_sr["prefill"]["n"] == 3 and _sr["prefill"]["min"] > 0,
   "W4b the prefill span counts the tokens the engine read over its own prompt time")
_sr0 = _ph.panel(js, "speedRange", [[]])[0]
ok(_sr0["decode"] is None and _sr0["prefill"] is None,
   "W4c no samples → no span, never a zero-width one")
_pre_cells = _ph.panel(js, "monRows", [_hbusy, 12])[0] or " "
ok(abs(_sr["prefill"]["min"] - 984) < 0.5 and abs(_sr["prefill"]["max"] - 2042) < 0.5
   and abs(_ph.panel(js, "preRate", [_hbusy["requests"][0]])[0] - 984) < 0.5
   and ">984<" in _pre_cells and ">2042<" in _pre_cells and ">2000<" in _pre_cells,
   "W4d the 预填 column and the tile span are the same helper: 984 / 2000 / 2042")
_read_row = [{"id": 91, "gen": 3, "time": 1764000060.0, "finish": "cancel", "prompt_tokens": 1204,
              "reused": 1024, "prompt_read": 90, "output_tokens": 64, "prompt_ms": 90.0,
              "decode_ms": 1400.0, "decode_tok_s": 45.7, "duration_s": 1.6}]
_sr2 = _ph.panel(js, "speedRange", [_read_row])[0]
_cells2 = _ph.panel(js, "monRows", [{"requests": _read_row}, 12])[0] or " "
ok(abs(_sr2["prefill"]["min"] - 1000) < 0.05 and abs(_sr2["prefill"]["max"] - 1000) < 0.05
   and ">1000<" in _cells2 and ">2000<" not in _cells2,
   "W4e a mid-read stop rates on the tokens the engine read (90 tok / 0.09 s = 1000 t/s), not on the ones it would have read")
_wp = _ph.panel(js, "widePanel", [_sr])[0]
ok("最低 41.6" in _mt and "最高 45.7" in _mt and "样本" in _wp and "41.6" not in _wp,
   "W5 the window span rides the speed tile, the wide card keeps only the sample count")
_wp0 = _ph.panel(js, "widePanel", [_sr0])[0]
ok("2048 – 2048" not in _mt2 and "min" not in _mt2 and "样本" in _wp0,
   "W5b a window we never widened adds no span to the tile")
ok('id="mon-showall"' in html and '"mon.showall"' in i18njs,
   "W6 the show-all control ships with its static label in the word source")
_sw = _fn_src(js, "fetchWide")
ok(bool(_sw) and "requests=all" in _sw and "_widefail" in _sw and "setInterval" not in _sw,
   "W7 the widened pull is one on-demand fetch, fail-and-stop, no timer")
ok(js.count("_widefail=0") >= 3, "W7b events re-arm it: token save, lifecycle op, model switch")

# W8/W9 (T5): the busy-run average — only working seconds weigh in, capped by
# a declared gap; an empty window yields no figure, never a zero.
ok(_ph.panel(js, "hwSample", [[], 100, 102, {"gpu_power": 300, "gpu_temp": 70}, False])[0] == [],
   "W8a an idle/unloaded state adds no sample")
_w8 = _ph.panel(js, "hwSample", [[], 100, 105, {"gpu_power": 300, "gpu_temp": 70}, True])[0]
ok(len(_w8) == 1 and _w8[0]["w"] == 2, "W8b a long gap is capped at the declared 2 s")
_w8b = _ph.panel(js, "hwSample", [[], 100, 100, {"gpu_power": 300, "gpu_temp": 70}, True])[0]
ok(_w8b == [], "W8c no elapsed seconds since the last sample adds no weight")
_w8c = _ph.panel(js, "hwSample", [[], None, 100, {"gpu_power": 300, "gpu_temp": 70}, True])[0]
ok(len(_w8c) == 1 and _w8c[0]["w"] == 1, "W8d the first watched sample stands for one second")
_av = _ph.panel(js, "hwAverages", [[{"w": 2, "p": 300, "t": [70]}, {"w": 1, "p": 280, "t": [80]}]])[0]
ok(abs(_av["power"] - 293.33) < 0.05 and abs(_av["temps"][0] - 73.33) < 0.05,
   "W9a seconds, not polls, weigh the mean (2 s at 300 W + 1 s at 280 W)")
_av0 = _ph.panel(js, "hwAverages", [[]])[0]
ok(_av0["power"] is None and _av0["seconds"] == 0, "W9b no watched time means no figure")
_bp = _ph.panel(js, "busyPanel", [{"seconds": 40, "power": 301.2, "temps": [74.4]}, 350])[0]
ok(_bp["power"] == 301 and _bp["temp"] == 74 and "观察 40" in _bp["span"] and _bp["capPct"] == 86,
   "W9c the figure says what span it watched and how near the cap it ran")
_bp0 = _ph.panel(js, "busyPanel", [_av0, 0])[0]
ok(_bp0["power"] is None and _bp0["capPct"] is None, "W9d an unwatched window draws nothing")
# K40 (T7): multi-card readings and the weakest PCIe link, both from the
# engine's own per-card fields; a single-card engine says nothing at all.
_gs = _ph.panel(js, "gpuSub", [_hoff])[0] or ""
ok(_gs.count("gpucard") == 2 and "#0" in _gs and "#1" in _gs,
   "K40a a two-card engine lists one line per card, indexed as the engine names them")
_gs1 = _ph.panel(js, "gpuSub", [_hbusy])[0] or ""
ok(_gs1 == "", "K40b no gpus array means no invented per-card lines")
_pw = _ph.panel(js, "pcieWeak", [_hoff["hardware"]])[0]
ok(_pw and _pw.get("index") == 1,
   "K40c the weak link is the card the engine reports as below its slot")
_pw0 = _ph.panel(js, "pcieWeak", [_hsparse["hardware"]])[0]
ok(_pw0 is None, "K40d a link at its capability raises no note")
_phx = _ph.panel(js, "pcieHead", [_hoff["hardware"]])[0] or ""
ok("Gen3/Gen4" in _phx and "x8x16" in _phx and "卡 1" in _phx,
   "K40e the headline states the link against its capability, per card")
ok(_ph.panel(js, "pcieHead", [_hsparse["hardware"]])[0] == "",
   "K40f no weak link, no headline")
ok("最弱链路" in _phx, "K40g the note is bilingual copy, not a machine name")

# K41 (#29/#33 shape): the per-card lines live inside the GPU tile, and the
# context card shares a row with the request table on a wide screen.
_k41a = _ph.panel(js, "monTiles", [_hoff, False, {}])[0] or ""
_k41b = _k41a.find('</div><div class="tile', _k41a.index("GPU 负载"))
ok(_k41b > -1 and _k41a.index("gpucard") > _k41a.index("GPU 负载")
   and _k41a.index("gpucard") < _k41b,
   "K41a the per-card lines live inside the GPU tile, not beside the wall")
ok("class=\"monwrap\"" in html
   and ".monwrap{display:flex;flex-direction:column;gap:20px}" in css
   and "grid-column:2" not in css,
   "K41b the whole monitor section is one full-width column at every width")
# K42 (#35 first step): the captured faces can be rendered into a real styled
# page, which is what makes a browser check possible at all.
ok(os.path.isfile(os.path.join(ROOT, "tests", 
   "render_monitor_sample.py"))
   and os.path.isfile(os.path.join(ROOT, "docs", "monitor-sample.html")),
   "K42a faces render into a real styled page - the route to a visual check")
ok("ctxwrap" in js and "padding-bottom:34px" in css,
   "K42b the ctx tile reserves its own room - the sparkline cannot paint over it")
# T6 the context tile is one bar in four parts, and a part never invented.
_cp = _ph.panel(js, "ctxParts", [_hbusy, True])[0]
ok(_cp["cached"] == 3050 and _cp["read"] == 3050 and _cp["answer"] == 812,
   "T6a the busy face splits the reported prompt into reuse / reading / answer")
ok(_cp["cached"] + _cp["read"] + _cp["answer"] + _cp["free"] == _cp["ctx"],
   "T6b the four parts are a partition of the window, not four separate readings")
_cph = _ph.panel(js, "ctxParts", [_hsparse, True])[0]
ok(_cph["cached"] == 0 and _cph["read"] == 0 and _cph["answer"] == 0,
   "T6c an idle engine with no reported cache reads as no segments, not zeros-of-invention".replace("of-invention","of-invention"))
_ctxm = _ph.panel(js, "ctxTile", [_hbusy, True])[0] or ""
ok(_ctxm.count('class="pbar seg"') == 1 and "前缀复用" in _ctxm and "余量" in _ctxm,   "T6d one segmented bar, a legend naming each part in the current language")
ok("cache" not in _ctxm.lower().replace("prefix reuse",""),
   "T6e the first segment is never called a cache in either tongue")

for _pn in sorted(_pb):
    _b = _pb[_pn]
    if not _b:
        continue
    _bad = []
    for _ln in _b.splitlines():
        _t = _ln.strip()
        if _t.startswith("//"):
            continue
        _mk = re.sub(r'(?:\btt|\bt)\("[^"]*","[^"]*"\)', "TT()", _t)
        for _m2 in re.finditer(r'"([^"\n]*)"', _mk):
            if not re.search(r"[\u4e00-\u9fff]", _m2.group(1)):
                continue
            if 'LANG==="zh"' in _t:
                continue
            _bad.append(_m2.group(1))
    ok(not _bad, "P5b " + _pn + " keeps every Chinese literal inside a tt() pair: "
       + str(_bad[:3]))

# P7 the deliberate face changes, named instead of hidden — four slices have
# changed the board on purpose: T3 added the anchor row (inside #mon), T6 re-drew
# the context tile (inside #mon), T8 restated the parking-cache card (#mon-cbody).
# Everything else, on every one of the eight faces, is byte-ident across the four
# captured faces: pre-T3, post-T3 (anchor), post-T7 (= pre-T8) and live. The two
# markup lines T6's four-segment bar replaced are spelled out below rather than
# waved away, so a fourth face change trips P7 instead of sliding past it — and
# P7 runs BEFORE the verdict, because a tripwire behind sys.exit is no tripwire.
_p7a = os.path.join(ROOT, "tests", "fixtures", "monitor_face_anchor_golden.json")
_p7b = os.path.join(ROOT, "tests", "fixtures", "monitor_face_pre_t8.json")
_p7c = os.path.join(ROOT, "tests", "fixtures", "monitor_face_pre_t4.json")
_p7d = os.path.join(ROOT, "tests", "fixtures", "monitor_face_pre_t5.json")
ok(os.path.isfile(_p7a), "P7a the anchor-only golden is kept beside the live one")
ok(os.path.isfile(_p7b), "P7b the pre-T8 golden is kept beside the live one")
ok(os.path.isfile(_p7c), "P7c the pre-T4 golden is kept beside the live one")
ok(os.path.isfile(_p7d), "P7d the pre-T5 golden is kept beside the live one")
if os.path.isfile(_p7a) and os.path.isfile(_p7b) and os.path.isfile(_p7c) and os.path.isfile(_p7d):
    _anch = json.load(io.open(_p7a, encoding="utf-8"))
    _pre8 = json.load(io.open(_p7b, encoding="utf-8"))
    _pre4 = json.load(io.open(_p7c, encoding="utf-8"))
    _pre5 = json.load(io.open(_p7d, encoding="utf-8"))
    # the lines T6 replaced, spelled out one by one: the one-bar ctx fill and the
    # widths it carried (busy/off faces had a bar; the sparse face an empty one).
    # The four-segment bar draws its own widths, so these exact lines are gone.
    # T5 replaced the bare threshold/cap sub-lines with ones carrying the busy
    # mean; those exact texts are named here, not waved away (whole-line form,
    # since the split at "><" yields fragments).
    # the retired band-group scaffolding: the row wrapper, the divider and the
    # proportional group boxes no longer exist anywhere on the wall. This cut took the
    # last of it: the model row stopped being a div.mrow holding a style="--c:2" box and
    # became a band section whose two cards each carry their span in their own class.
    _P7_GONE = ('div class="pbar"', 'div class="pbar none"',
            '<path class="area" d="M0,32L0.0,9.8L50.0,9.2L100.0,8.6L100,32Z">',
            '<path class="line" d="M0.0,9.8L50.0,9.2L100.0,8.6">',
            '<path class="area" d="M0,32L0.0,9.8L50.0,9.2L100.0,8.6L100,32Z">',
            '<path class="line" d="M0.0,9.8L50.0,9.2L100.0,8.6">',
                'span class="mdiv"', 'div class="mrow"',
                'div class="mgrp" style="--c:1"', 'div class="mgrp" style="--c:2"',
                'div class="mgrp" style="--c:3"', 'div class="mgrp" style="--c:5"',
                'div class="sub">thresh 90°C</div',
                'div class="sub">阈值 90°C</div',
                'div class="sub">cap 350 W</div',
                'div class="sub">上限 350 W</div',
                'i style="width:2.6%"', 'i style="width:18.8%"')
    # parking vocabulary the restatement may rephrase but must not drop (both
    # tongues; a word the earlier cell never carried is skipped by the check)
    _P7_WORDS = ("停放", "停放大小", "停放次", "接回次", "腾退", "拒收",
                 "parked", "parked size", "parks", "restores", "evictions", "refused")
    _p7bad = {}
    for _k in sorted(_gold):
        _g = _gold.get(_k) or {}
        _a = _anch.get(_k) or {}
        _t = _pre8.get(_k) or {}
        _p3 = _pre.get(_k) or {}
        for _eid in _faces.COMPARED:
            _now = _g.get(_eid) or ""
            _anc = _a.get(_eid) or ""
            _t8x = _t.get(_eid) or ""
            _p3x = _p3.get(_eid) or ""
            if _eid == "mon-cbody":
                # T8's declared cell. It moved exactly where the engine carries
                # numbers, and it did NOT touch a degraded one-liner face (the
                # two quiet lines are unchanged copy); it had not moved in
                # T2..T7; and the parking words of the old cell still read.
                _had_stats = 'class="qstats"' in _t8x
                if (_now != _t8x) != _had_stats:
                    _p7bad[_k + "/" + _eid] = ("the parking-cache restatement did not land"
                                               if _had_stats else
                                               "restatement touched a face with no engine numbers")
                if _anc != _t8x:
                    _p7bad[_k + "/" + _eid] = "this cell also moved outside T8"
                for _w in _P7_WORDS:
                    if _w in _t8x and _w not in _now:
                        _p7bad[_k + "/" + _eid] = "parking word lost: " + _w
                continue
            if _eid in ("mon-tb", "mon-hint", "mon-speed"):
                # T4 declared cells: the run window (the newest dozen, the
                # toggle, the derived spans). mon-speed is new with T4, so only
                # table and hint have a pre-T4 face to be unchanged against.
                if _eid != "mon-speed":
                    _t4 = _pre4.get(_eid) or ""
                    if _t4 and _t4 != _t8x:
                        _p7bad[_k + "/" + _eid] = "this cell moved between T8 and T4"
                    if _t4 and _t4 == _now and "44" in _t4:
                        _p7bad[_k + "/" + _eid] = "the run window change did not land"
                else:
                    if _now and ("样本" not in _now and "samples" not in _now):
                        _p7bad[_k + "/" + _eid] = "the span card did not ship its own id"
                if _t8x and _eid != "mon-speed" and _t8x != _anc and _eid in ("mon-tb", "mon-hint"):
                    _p7bad[_k + "/" + _eid] = "this cell moved before T4 too"
                continue
            if _eid != "mon":
                # mon-chip is the "updated Ns ago" chip: it speaks the wall clock, so
                # it is compared nowhere in this chain (P1/P4 pin its shape instead).
                if _eid == "mon-chip":
                    continue
                # an id an older era never wrote cannot be compared: that stage is
                # guarded by its own pins (P4/_pn_eq), never by a hole here.
                if not (_eid in _anch and _eid in _pre8 and _eid in _pre):
                    continue
                if _now != _anc or _now != _t8x or _now != _p3x:
                    _p7bad[_k + "/" + _eid] = "moved outside the three declared faces"
                continue
            # opening-tag containment: every structural tag the older capture
            # carried must still be there, unless the changed-line list names it.
            for _ln in set(re.findall(r"<[/!a-zA-Z][^>]*>?", _anc)):
                # path geometry is not structure: the spark shapes are pinned by
                # the exact-face pins (P1/P4), and a tile that changes band changes
                # its sampled polyline legitimately.
                if _ln.startswith("<path"): continue
                if " " in _ln and _ln not in _now and not any(_g in _ln for _g in _P7_GONE):
                    _p7bad[_k + "/mon"] = "anchor row tag lost: " + _ln[:80]
                    break
            for _ln in set(re.findall(r"<[/!a-zA-Z][^>]*>?", _p3x)):
                if _ln.startswith("<path"): continue
                if " " in _ln and _ln not in _now and not any(_g in _ln for _g in _P7_GONE):
                    _p7bad[_k + "/mon"] = "pre-anchor tag lost: " + _ln[:80]
                    break
            _p5 = _pre5.get(_eid) or ""
            # the chain is: pre-T3 -> anchor (T3) -> pre-T8 (T6) -> pre-T4 (T8)
            # -> pre-T5 (T4) -> live (T5). Each capture came from its own commit,
            # so #mon must be unchanged from pre-T5 through T4 and only the busy
            # means may move it now.
            # an id the older capture never had cannot be compared
            if _eid in _pre8 and _p5 != _t8x:
                _p7bad[_k + "/mon"] = "the tiles moved before T5, not by it"
            if _p5 == _now:
                _p7bad[_k + "/mon"] = "the busy-run average did not land on the tiles"
    ok(not _p7bad, "P7 only the anchor row, the context tile, the parking-cache card, the run window, the busy means"
       + " moved; every other board line is byte-ident to the three earlier goldens"
       + (" :: " + str(list(_p7bad.items())[:2]) if _p7bad else ""))

sys.exit(0 if not F else 1)
