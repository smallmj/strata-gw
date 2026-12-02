#!/usr/bin/env python3
"""panel_harness.py - one seam for every console panel pin (issue #26, T1).

The console suite has always pinned a panel the same way: pull the function
body out of console/app.js, run it under a node shim over an engine-shaped
payload, assert on the HTML it returns. That scaffold used to be re-typed for
every panel (the Q/C/M/F series each carried their own copy). This module is
the one place it lives, so a later slice adds a pin instead of a scaffold.

Two modes, one fake DOM:

  panel(js, name, args, lang)   drive ONE pure panel: payload in, HTML out.
  board_face(js, env, lang)     drive the WHOLE board: run renderMonitor over a
                                fake DOM and collect every markup write the
                                board made, keyed by element id - how a
                                refactor is held to byte-identical output
                                (tests/fixtures/monitor_face_golden.json and
                                the P-series pins in test_console_ctl.py).

Both take console/app.js as TEXT (a baseline copy straight out of git works
too) and run the page's OWN tables and helpers: the shim never re-implements
num()/esc()/tt(), it loads app.js's top-level var tables and function bodies.

Determinism, so a golden face reads the same on the box and on macOS:
  * every local Date getter is re-pinned to its UTC twin and the one locale
    format the board uses is replaced by a fixed month table - an epoch in a
    payload formats one string, on every host, in every timezone;
  * the page boots in the asked-for language through the stub navigator and
    localStorage, like a browser does (TILES/BANDS labels are built at load,
    so "boot in EN" IS the EN face); the run throws if that did not happen.

No server, no browser, no network: fetch() and the timer calls are recorded,
never run - the returned "timers" list says how many timers load+render
started. Expect node on PATH (K10/Q4a/C3a already do).
"""

import json
import os
import re
import subprocess
import tempfile


def load(path):
    with open(path, encoding="utf-8") as f:
        return f.read()



# ---- source slice: the page's top-level tables and functions --------------

_CODE_BEFORE_RE = set("(,=:[!&|?{};+-*/%<>~^")


def _skip_literal(text, j):
    """If text[j] opens a string, comment or regex literal, return the index
    just past it; otherwise return j. Apostrophes inside comments and quotes
    inside regexes are the two ways a naive brace walk goes wrong, so this
    walk is what keeps the slice honest."""
    c = text[j]
    n = len(text)
    if c in "\"'":
        q, k = c, j + 1
        while k < n:
            if text[k] == "\\":
                k += 2
                continue
            if text[k] == q:
                return k + 1
            k += 1
        return n
    if c == "/" and j + 1 < n:
        nc = text[j + 1]
        if nc == "/":
            k = text.find("\n", j)
            return n if k < 0 else k
        if nc == "*":
            k = text.find("*/", j + 2)
            return n if k < 0 else k + 2
    if c == "/":
        # a regex literal only where a value can start (not after an operand)
        p = j - 1
        while p >= 0 and text[p] in " \t\r\n":
            p -= 1
        if p < 0 or text[p] in _CODE_BEFORE_RE:
            k, in_cls = j + 1, False
            while k < n:
                ch = text[k]
                if ch == "\\":
                    k += 2
                    continue
                if ch == "[":
                    in_cls = True
                elif ch == "]":
                    in_cls = False
                elif ch == "/" and not in_cls:
                    return k + 1
                elif ch == "\n":
                    break
                k += 1
    return j


def _walk_body(text, i):
    """From the "{" at i, return the index just past its match."""
    depth, j, n = 0, i, len(text)
    while j < n:
        k = _skip_literal(text, j)
        if k > j:
            j = k
            continue
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def _scan(text):
    """Yield ("function"|"var", start, end, name) for every declaration that
    sits directly inside the page IIFE (brace depth 1)."""
    n, j, depth = len(text), 0, 0
    while j < n:
        k = _skip_literal(text, j)
        if k > j:
            j = k
            continue
        c = text[j]
        if c == "{":
            depth += 1
            j += 1
            continue
        if c == "}":
            depth -= 1
            j += 1
            continue
        before = text[j - 1] if j else "\n"
        if depth == 1 and before in " \t\n\r;{}" and text.startswith("function", j):
            m = j + len("function")
            while m < n and text[m] in " \t\n":
                m += 1
            e = m
            while e < n and (text[e].isalnum() or text[e] in "_$"):
                e += 1
            name = text[m:e]
            b = text.find("{", e)
            if name and b > 0:
                end = _walk_body(text, b)
                yield ("function", j, end, name)
                j = end
                continue
        if depth == 1 and before in " \t\n;{}" and text.startswith("var ", j):
            p, d2 = j + 4, 0
            while p < n:
                q = _skip_literal(text, p)
                if q > p:
                    p = q
                    continue
                c2 = text[p]
                if c2 in "([{":
                    d2 += 1
                elif c2 in ")]}":
                    d2 -= 1
                    if d2 < 0:
                        break
                elif c2 == ";" and d2 == 0:
                    break
                p += 1
            yield ("var", j, min(p + 1, n), None)
            j = p + 1
            continue
        j += 1


def fn_src(js, name):
    """Source of the top-level function named name ("" when the page has none).
    The static body greps use this: fetch/timer absence, tt() copy pairs."""
    for kind, a, b, nm in _scan(js):
        if kind == "function" and nm == name:
            return js[a:b]
    return ""


def page_slice(js):
    """(tables, functions): every top-level var statement and every top-level
    function body of the page, in file order."""
    vars_, fns = [], []
    for kind, a, b, _ in _scan(js):
        (fns if kind == "function" else vars_).append(js[a:b])
    return "\n".join(vars_), "\n".join(fns)

def var_src(js, name):
    """The top-level var statement that declares name ("" when none does).
    Panels read no globals, so a pin that needs the page's own label tables
    (TILES/BANDS/FIN) pulls them from the source instead of retyping them."""
    import re as _re
    for kind, a, b, _ in _scan(js):
        if kind != "var":
            continue
        chunk = js[a:b]
        first = _re.match(r"var\s+([A-Za-z_$][\w$]*)", chunk)
        names = [first.group(1)] if first else []
        names += _re.findall(r"[,{]\s*([A-Za-z_$][\w$]*)\s*=", chunk)
        if name in names:
            return chunk
    return ""


# ---- the node shim: fake DOM + pinned clock, real page code ---------------

PRELUDE = r"""
/* ---- harness prelude (node): a fake DOM, a pinned clock, no network ---- */
var __WRITES__={},__CHANNEL__={},__TIMERS__=[],__SEEN__={};
function __rec(id,kind,v){
  var key=id+"#"+kind;
  if(__SEEN__[key]!==undefined && __SEEN__[key]!==v)
    throw new Error("the board wrote "+key+" twice with different markup in one render");
  __SEEN__[key]=v;__WRITES__[id]=v;__CHANNEL__[id]=kind;}
function __qstub(){return {style:{setProperty:function(){},width:"",display:""},
  setAttribute:function(){},getAttribute:function(){return null;},
  textContent:"",_v:undefined,_t:undefined,_h:undefined,
  querySelector:function(){return __qstub();}};}
function __el(id){
  var e={id:id,_v:undefined,_h:undefined,_t:undefined,tagName:"DIV",checked:false,
    value:"",content:"",hidden:false,disabled:false,scrollTop:0,
    style:{setProperty:function(){},display:""},dataset:{},children:[],
    setAttribute:function(k,v){(e.__a||(e.__a={}))[k]=v;},
    getAttribute:function(k){return (e.__a||{})[k]===undefined?null:(e.__a||{})[k];},
    removeAttribute:function(k){delete (e.__a||{})[k];},
    addEventListener:function(){},removeEventListener:function(){},
    appendChild:function(c){e.children.push(c);return c;},
    removeChild:function(c){return c;},remove:function(){},insertBefore:function(){},
    contains:function(){return false;},focus:function(){},click:function(){},
    blur:function(){},scrollIntoView:function(){},
    querySelector:function(sel){return e.__q||(e.__q=__qstub());},
    querySelectorAll:function(){return [];},
    getBoundingClientRect:function(){return {top:0,left:0,right:0,bottom:0,width:0,height:0};}};
  e.classList={add:function(){},remove:function(){},toggle:function(){},contains:function(){return false;}};
  e.getContext=function(){return {canvas:e,measureText:function(t){return {width:String(t).length*6};},
    setTransform:function(){},clearRect:function(){},fillRect:function(){},fillText:function(){},
    drawImage:function(){},beginPath:function(){},closePath:function(){},moveTo:function(){},
    lineTo:function(){},arc:function(){},fill:function(){},stroke:function(){},scale:function(){},
    save:function(){},restore:function(){},translate:function(){},
    createLinearGradient:function(){return {addColorStop:function(){}};},
    getImageData:function(){return {data:new Uint8ClampedArray(4)};},
    putImageData:function(){}};};
  Object.defineProperty(e,"innerHTML",{set:function(v){__rec(id,"html",v);},
    get:function(){return __WRITES__[id]||"";}});
  Object.defineProperty(e,"textContent",{set:function(v){__rec(id,"text",String(v));},
    get:function(){return __WRITES__[id]||"";}});
  return e;}
var __BY_ID__={};
var document={title:"",documentElement:__el("<html>"),body:__el("<body>"),head:__el("<head>"),
  getElementById:function(id){return __BY_ID__[id]||(__BY_ID__[id]=__el(id));},
  createElement:function(t){
    var d={tagName:String(t).toUpperCase(),_html:"",_txt:""};
    Object.defineProperty(d,"textContent",{set:function(v){d._txt=String(v);
      d._html=String(v).replace(/[&<>"]/g,function(ch){
        return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[ch];});},
      get:function(){return d._txt;}});
    Object.defineProperty(d,"innerHTML",{set:function(v){d._html=v;},get:function(){return d._html;}});
    d.setAttribute=function(){};d.getAttribute=function(){return null;};
    d.appendChild=function(){};d.remove=function(){};d.style={setProperty:function(){},display:""};
    return d;},
  querySelector:function(sel){return document.getElementById("#"+sel);},
  querySelectorAll:function(){return [];},
  addEventListener:function(){},removeEventListener:function(){}};
var window={__I18N__:{zh:{},en:{}},devicePixelRatio:1,innerWidth:1280,innerHeight:900,
  addEventListener:function(){},matchMedia:function(){return {matches:false,addListener:function(){}};},
  getComputedStyle:function(){return {getPropertyValue:function(){return "";}};},
  localStorage:{getItem:function(){return null;},setItem:function(){},removeItem:function(){}}};
var LANG_BOOT=__LANG__;
var localStorage={getItem:function(k){return k==="stratagw.lang"?LANG_BOOT:null;},
  setItem:function(){},removeItem:function(){}};
var navigator={language:__NAV__};
var location={href:"http://127.0.0.1:18075/gateway",hash:"",search:""};
var __PROMISE__={then:function(){return __PROMISE__;},catch:function(){return __PROMISE__;}};
function fetch(){return __PROMISE__;}
function setInterval(f,ms){__TIMERS__.push(ms);return 0;}
function clearInterval(){}
function setTimeout(f,ms){__TIMERS__.push("t"+ms);return 0;}
function clearTimeout(){}
function requestAnimationFrame(){return 0;}
function alert(){}
function confirm(){return true;}
function matchMedia(){return {matches:false,addListener:function(){}};}
/* the pinned clock: every local getter becomes its UTC twin, and the one
   locale format the board uses carries a fixed month table - so one epoch in a
   payload is one string on every host (a golden face, not a machine reading) */
var __RD=globalThis.Date;   // the real clock, kept for now()/UTC()
var __MON=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
function __pin(d){
  d.getHours=function(){return d.getUTCHours();};
  d.getMinutes=function(){return d.getUTCMinutes();};
  d.getSeconds=function(){return d.getUTCSeconds();};
  d.getMonth=function(){return d.getUTCMonth();};
  d.getDate=function(){return d.getUTCDate();};
  d.getFullYear=function(){return d.getUTCFullYear();};
  d.getDay=function(){return d.getUTCDay();};
  d.getTimezoneOffset=function(){return 0;};
  d.toLocaleDateString=function(){return __MON[d.getUTCMonth()]+" "+d.getUTCDate();};
  return d;}
globalThis.Date=function(){
  if(!(this instanceof Date))return __pin(new __RD());
  var a=Array.prototype.slice.call(arguments);
  if(!a.length)return __pin(new __RD());
  if(a.length===1)return __pin(new __RD(a[0]));
  return __pin(new __RD(a[0],a[1]||0,a[2]===undefined?1:a[2],a[3]||0,a[4]||0,a[5]||0));};
Date.prototype=__RD.prototype;
Date.now=function(){return __RD.now();};
Date.parse=__RD.parse;
Date.UTC=__RD.UTC;
"""


def _prelude(lang):
    return (PRELUDE.replace("__LANG__", json.dumps(lang))
            .replace("__NAV__", json.dumps("zh-CN" if lang == "zh" else "en-US")))


def _script(js, lang, driver):
    tables, fns = page_slice(js)
    if not fns:
        raise RuntimeError("panel_harness: the slice found no top-level functions")
    return _prelude(lang) + "\n" + tables + "\n" + fns + "\n" + driver


def _run(script, tag):
    path = os.path.join(tempfile.gettempdir(), "sgw_%s_%d.js" % (tag, os.getpid()))
    with open(path, "w", encoding="utf-8") as f:
        f.write(script)
    try:
        r = subprocess.run(["node", path], capture_output=True, text=True, timeout=30)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    if r.returncode != 0:
        return None, (r.stderr or r.stdout or "node exited %d" % r.returncode).strip()[:900]
    return r.stdout, ""


# ---- the seams ------------------------------------------------------------

def panel(js, name, args, lang="zh"):
    """Run the pure panel named name(args...) in node over app.js's own tables
    and helpers. Returns (html, err); html is None when the run failed."""
    if not fn_src(js, name):
        return None, "no top-level function %s in app.js" % name
    call = ", ".join(json.dumps(a) for a in args)
    out, err = _run(_script(js, lang, "console.log(JSON.stringify(%s(%s)));" % (name, call)),
                    "panel_%s_%s" % (name, lang))
    if out is None:
        return None, err
    try:
        return json.loads(out), ""
    except ValueError:
        return None, "%s printed non-JSON: %s" % (name, out[:200])

def expr(js, expression, lang="zh"):
    """Evaluate any JS expression over the page slice - how the older pins
    (queue/cache/MCP/heat) drive a panel with hand-written argument literals.
    Returns (value, err)."""
    out, err = _run(_script(js, lang,
                          "console.log(JSON.stringify(%s));" % expression),
                    "expr_" + re.sub(r"\W+", "_", expression)[:40] + "_" + lang)
    if out is None:
        return None, err
    try:
        return json.loads(out), ""
    except ValueError:
        return None, "expression printed non-JSON: " + out[:200]


DRIVER = r"""
mon.data=__PAYLOAD__;
selName=__MODEL__;
modelsList=[{model:__MODEL__,loaded:__LOADED__,alive:__LOADED__,port:18101}];
keyEl.value=__KEY__;
_v1st=__V1__;capMaxQ=__CAP__;GATE=__GATE__;MONTS=1700000000000;
if(LANG!==__WANT__)throw new Error("shim booted as "+LANG+", wanted "+__WANT__);
renderMonitor();
console.log(JSON.stringify({writes:__WRITES__,channels:__CHANNEL__,timers:__TIMERS__}));
"""


def board_face(js, env, lang="zh"):
    """Run the whole monitor board (renderMonitor) over the fake DOM and return
    the markup it wrote, keyed by element id.

    env keys: payload (the /metrics object, or None = no metrics yet), model,
    loaded, key (the token bar), v1 (the /v1/status face), cap (run-config
    max_queue), gate (the gateway generation gate).
    Returns (blob, err) with blob = {"writes": {id: markup},
    "channels": {id: "html"|"text"}, "timers": [...]}."""
    driver = (DRIVER
              .replace("__PAYLOAD__", json.dumps(env.get("payload")))
              .replace("__MODEL__", json.dumps(env.get("model", "m-a")))
              .replace("__LOADED__", "true" if env.get("loaded") else "false")
              .replace("__KEY__", json.dumps(env.get("key", "")))
              .replace("__V1__", json.dumps(env.get("v1")))
              .replace("__CAP__", json.dumps(env.get("cap")))
              .replace("__GATE__", json.dumps(env.get("gate")))
              .replace("__WANT__", json.dumps(lang)))
    out, err = _run(_script(js, lang, driver), "face_%s" % lang)
    if out is None:
        return None, err
    try:
        return json.loads(out), ""
    except ValueError:
        return None, "board printed non-JSON: " + out[:200]
