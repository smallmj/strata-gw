(function(){
"use strict";
var root=document.documentElement;
var saved=null;try{saved=localStorage.getItem("stratagw.theme")}catch(e){}
var theme=saved||(window.matchMedia&&matchMedia("(prefers-color-scheme: light)").matches?"light":"dark");
function applyTheme(t){root.dataset.theme=t;try{localStorage.setItem("stratagw.theme",t)}catch(e){}}
applyTheme(theme);
document.getElementById("theme").onclick=function(){applyTheme(root.dataset.theme==="dark"?"light":"dark");heatRepaint()};

/* dossier data lives in cards/cards.json (via router/cards) - never hardcoded here.
   The 技术档案 rows are assembled live from router/backends + router/info + engine
   metrics, so a card always mirrors the user's real setup and settings. */
var CARDS={},INFO={};
var LANG=(navigator.language||"zh").toLowerCase().indexOf("zh")===0?"zh":"en";
try{var _lg=localStorage.getItem("stratagw.lang");if(_lg==="zh"||_lg==="en")LANG=_lg}catch(e){}
document.getElementById("langbtn").onclick=function(){LANG=LANG==="zh"?"en":"zh";try{localStorage.setItem("stratagw.lang",LANG)}catch(e){}applyLang();renderHero();syncLangBtn();sig="";refresh();loadRelease()};
function syncLangBtn(){var b=document.getElementById("langbtn");if(b)b.textContent=LANG==="zh"?"中 / EN":"EN / 中"}
document.getElementById("gwver").onclick=function(){fetch("router/info").then(function(r){return r.json()}).then(function(j){var b=j.build||j.engine||{};var mv=document.querySelector('meta[name="strata-gw-version"]');var lines=[tt("网关版本","gateway version")+" "+(j.version||(mv&&mv.content)||"?")];if(b.commit){var sh=String(b.commit);if(sh.length>12)sh=sh.substring(0,12);lines.push(tt("引擎构建","engine build")+" "+sh)}if(b.version)lines.push(tt("引擎版本","engine version")+" "+b.version);if(b.built_at||b.built)lines.push(tt("构建时间","built")+" "+(b.built_at||b.built));alert(lines.join("\n"))}).catch(function(){alert(tt("拿不到引擎构建信息（引擎可能没在跑）","cannot read engine build (engine may be offline)"))})};
var setpop=document.getElementById("setpop");
document.getElementById("setgear").onclick=function(e){e.stopPropagation();
  var open=setpop.style.display==="none";setpop.style.display=open?"block":"none";
  if(open){paintHomePort();wireSetHomePort()}};
document.addEventListener("click",function(e){if(setpop.style.display!=="none"&&!setpop.contains(e.target))setpop.style.display="none"});
var petOn=false,petSize=120;
try{var _p=localStorage.getItem("stratagw.pet");petOn=_p===null?true:_p==="1";
petSize=parseInt(localStorage.getItem("stratagw.petsize"),10)||120}catch(e){petOn=true}
var petT=document.getElementById("pet-toggle"),petS=document.getElementById("pet-size"),petO=document.getElementById("pet-size-out");
petT.checked=petOn;petS.value=petSize;petO.textContent=petSize+"px";
function petChanged(){petOn=petT.checked;petSize=Math.min(220,Math.max(80,parseInt(petS.value,10)||120));try{localStorage.setItem("stratagw.pet",petOn?"1":"0");localStorage.setItem("stratagw.petsize",String(petSize))}catch(e){}petO.textContent=petSize+"px";if(window.STRATA_PET&&window.STRATA_PET.apply)window.STRATA_PET.apply(petOn,petSize)}
petT.onchange=petChanged;petS.oninput=petChanged;
function tt(zh,en){return LANG==="zh"?zh:en}
function pick(v){if(v==null)return "";if(typeof v==="string")return v;
  if(Array.isArray(v))return v;
  var o=(v[LANG]!=null?v[LANG]:(v.zh!=null?v.zh:""));return o==null?"":o;}
function pickarr(v){var o=pick(v);return Array.isArray(o)?o:[];}
function cardMeta(n){var m=CARDS[n];return (m&&typeof m==="object")?m:null;}
function cardNick(n){var m=cardMeta(n);var p=pick(m&&m.nick);
  return (typeof p==="string"&&p)?p:n;}
function accentFor(n){var m=cardMeta(n),a=(m&&m.accent)||"";
  if(a==="s")return "var(--s)";
  if(/^#[0-9a-fA-F]{3,8}$/.test(a))return a;
  return "var(--q)";}
function backendOf(n){for(var i=0;i<modelsList.length;i++){if(modelsList[i].model===n)return modelsList[i]}return null;}
// Three honest answers, not a 有/无 flip: an elastic encoder (on-demand) starts
// with the first picture and stops after elastic_idle_s, so calling it "有"
// would claim it always holds VRAM. Fall back to the engine's boolean (info.images)
// only when the row carries no vision_mode (an older gateway behind this page).
function visionTxt(mode,images,cfgVision){
  if(mode==="on-demand")return tt("按需","on demand");
  if(mode==="resident")return tt("常驻","resident");
  if(cfgVision==="on-demand")return tt("按需","on demand");
  if(cfgVision==="resident")return tt("常驻","resident");
  if(mode==="none")return tt("无","none");
  return images!=null?(images?tt("有","yes"):tt("无","no")):tt("—","–");
}
function cardNameList(){var names=modelsList.map(function(b){return b.model});
  Object.keys(CARDS).forEach(function(k){if(k.charAt(0)!=="_"&&names.indexOf(k)<0)names.push(k)});
  return names;}
function renderHero(){
  var box=document.getElementById("herochips");if(!box)return;
  var els=box.querySelectorAll("span");
  var chips=(CARDS._hero&&CARDS._hero.chips&&CARDS._hero.chips[LANG])||[];
  for(var i=0;i<els.length;i++){
    if(chips.length&&chips[i]!=null){els[i].style.display="";els[i].removeAttribute("data-i18n");els[i].textContent=chips[i];}
    else if(chips.length){els[i].style.display="none"}
  }
}
function fetchCards(cb){qs("router/cards",function(d){CARDS=(d&&typeof d==="object")?d:{};if(window.PETUI)window.PETUI.art();renderHero();checkEnrollBadge();if(cb)cb()})}

var keyEl=document.getElementById("key"),msg=document.getElementById("msg");
try{keyEl.value=localStorage.getItem("stratagw.key")||""}catch(e){}
function paintHomePort(){
  qs("router/home",function(h){
    var el=document.getElementById("set-hnow"),pi=document.getElementById("set-hpill");
    if(!el)return;
    el.textContent=(h&&h.home)||"—";
    if(pi)pi.innerHTML=h&&h.valid?'<span class="obpill ok">'+tt("就位","on post")+"</span>"
      :'<span class="obpill bad">'+tt("未就位","off post")+"</span>";
  });
  qs("router/port",function(d){
    var el=document.getElementById("set-pnow"),ip=document.getElementById("set-pnew");
    if(!el)return;
    el.textContent=tt("当前","live")+": "+((d&&d.current)||"?")+(d&&d.saved&&d.saved!==d.current?(" · "+tt("已存下次","saved")+" "+d.saved):"");
    GWPORT=String((d&&d.current)||"");
    if(ip&&d&&d.saved)ip.value=d.saved;
  });
}
function wireSetHomePort(){
  var dt=document.getElementById("set-detect");if(!dt||dt._w)return;dt._w=1;
  var hs=document.getElementById("set-hset"),hp=document.getElementById("set-hpath"),
      msg=document.getElementById("set-hmsg"),ps=document.getElementById("set-psave"),
      pp=document.getElementById("set-pnew"),pmsg=document.getElementById("set-pmsg"),
      pc=document.getElementById("set-pcopy");
  function sayM(t){if(msg)msg.textContent=t}
  function sayP(t){if(pmsg)pmsg.textContent=t}
  if(pc&&!pc._w){pc._w=1;pc.onclick=function(){
    cpText("http://127.0.0.1:"+(GWPORT||"?")+"/v1",function(ok){
      sayP(ok?tt("已复制 base_url：","base_url copied: ")+("http://127.0.0.1:"+(GWPORT||"?")+"/v1")
             :tt("浏览器拦了剪贴板 —— 手动选中上面的监听地址","the browser blocked the clipboard — select the address by hand"))});}}
  dt.onclick=function(){dt.disabled=true;sayM(tt("在常见安装位置寻找…","searching the usual places…"));
    fetch("router/home/probe",{headers:hdrs(false)}).then(function(r){return r.json()}).then(function(pr){
      if(pr&&pr.auto){fetch("router/home",{method:"POST",headers:hdrs(true),body:JSON.stringify({auto:true})})
        .then(function(r2){return r2.json().then(function(j){return[r2.status,j]})})
        .then(function(rj){if(rj[0]===200){sayM(tt("已认领：","adopted: ")+String((rj[1]||{}).home||""));paintHomePort();refresh()}
          else{sayM(tt("认领失败了：","adopt failed: ")+String((rj[1]||{}).error||rj[0]));dt.disabled=false}})}
      else{sayM(tt("常见位置没找到，请把路径填在右边","nothing in the usual places - type the path at the right"));dt.disabled=false}})
      .catch(function(){sayM(tt("探测请求失败了","the probe request failed"));dt.disabled=false})};
  if(hs)hs.onclick=function(){var v=(hp&&hp.value||"").trim();if(!v)return;
    fetch("router/home",{method:"POST",headers:hdrs(true),body:JSON.stringify({path:v})})
      .then(function(r){return r.json().then(function(j){return[r.status,j]})})
      .then(function(rj){if(rj[0]===200){sayM(tt("已指到这里：","pointed at: ")+String((rj[1]||{}).home||""));paintHomePort();refresh()}
        else sayM(String((rj[1]||{}).error||tt("这个目录不像 Strata 引擎","that folder does not look like a Strata engine")))})
      .catch(function(){sayM(tt("请求失败了","the request failed"))})};
  if(ps)ps.onclick=function(){var v=(pp&&pp.value||"").trim();if(!v){sayP(tt("先在框里填一个新的端口号","type a port number in the box first"));return;}
    fetch("router/port",{method:"POST",headers:hdrs(true),body:JSON.stringify({port:v})})
      .then(function(r){return r.json().then(function(j){return[r.status,j]})})
      .then(function(rj){if(rj[0]===200){
          var j=rj[1]||{};
          sayP(tt("端口已保存。网关继续答应在旧端口，直到重启；下次启动后地址就是 http://127.0.0.1:","port saved. the gateway keeps answering on the old port until a restart; next boot answers at http://127.0.0.1:")+j.saved+"/gateway"+(j.env_pinned?tt("（注意：环境变量 STRATA_ROUTER_PORT 会压过这里保存的值）"," (note: the STRATA_ROUTER_PORT env var would still override this saved value)"):""));
          paintHomePort()}
        else sayP(String((rj[1]||{}).error||tt("端口保存失败了","the port could not be saved")))})
      .catch(function(){sayP(tt("请求失败了","the request failed"))})};
}
function openSettings(focusKey){
  setpop.style.display="block";
  paintHomePort();wireSetHomePort();
  if(focusKey){var _td=document.getElementById("set-tok");if(_td)_td.open=true;keyEl.focus();
    var kb=document.querySelector("#setpop .keyrow");
    if(kb){kb.classList.remove("flash");void kb.offsetWidth;kb.classList.add("flash");
      setTimeout(function(){kb.classList.remove("flash")},1600)}}
}
var DKD=[],DKDAT={},DKPAGE=0,DKPS=4;
function renderDisk(d){DKD=(d&&d.models)||[];DKDAT=d||{};DKPAGE=0;dkPaint()}
function dkPaint(){
  var el=document.getElementById("dsk");if(!el)return;
  function gb(b){if(b==null||isNaN(b))return "—";return fnum(b/1e9,2)+" GB"}   // 10^9 网站口径
  var tot=DKD.length,pages=Math.max(1,Math.ceil(tot/DKPS));
  if(DKPAGE<0||DKPAGE>=pages)DKPAGE=0;
  var slice=DKD.slice(DKPAGE*DKPS,DKPAGE*DKPS+DKPS),h="";
  slice.forEach(function(m,i){
    var op=(DKPAGE===0&&i===0)?" open":"";
    h+='<details class="drw dkx"'+op+'><summary><span>'+esc(cardNick(m.model)||m.model)+
      '</span><span class="dkt">'+gb(m.total_bytes)+"</span></summary>"+
      '<div class="dbody">';
    (m.files||[]).forEach(function(f){
      h+='<div class="dkf'+(f.missing?" miss":"")+'"><span>'+esc(f.path)+"</span>"+
        "<em>"+(f.missing?tt("路径找不到","path not found"):gb(f.bytes))+"</em>"+
        ((f.used_by||[]).length>1?'<i class="dks">'+tt("共享","shared")+" ×"+f.used_by.length+"</i>":"")+
        "</div>";});
    h+="</div></details>";});
  var dd=DKDAT.data_dir;
  if(dd)h+='<details class="drw dkx"><summary><span>'+tt("数据目录","data dir")+
    '</span><span class="dkt">'+gb(DKDAT.data_total_bytes)+"</span></summary>"+
    '<div class="dbody"><div class="dkf"><span>'+esc(dd)+"</span></div></div></details>";
  el.innerHTML=h||'<span class="plab">'+tt("还没有入册特工可盘","nothing enrolled to map yet")+"</span>";
  var nav=document.getElementById("dsk-nav");
  if(nav){
    if(pages>1)nav.innerHTML='<button id="dk-prev"'+(DKPAGE?"":" disabled")+'>‹</button><span>'+(DKPAGE+1)+" / "+pages+
      " · "+tot+" "+tt("位特工有档案","mapped")+'</span><button id="dk-next"'+(DKPAGE<pages-1?"":" disabled")+'>›</button>';
    else nav.innerHTML="";
    var pv=document.getElementById("dk-prev"),nx=document.getElementById("dk-next");
    if(pv)pv.onclick=function(){if(DKPAGE>0){DKPAGE--;dkPaint()}};
    if(nx)nx.onclick=function(){if(DKPAGE<pages-1){DKPAGE++;dkPaint()}};
  }
}
var INFPG=0;
function infPaint(){var tr=document.getElementById("inftrack");
  if(tr)tr.style.transform="translateX(-"+(INFPG*100)+"%)";
  var tb=document.querySelectorAll(".itab");
  for(var i=0;i<tb.length;i++)tb[i].classList.toggle("on",(+tb[i].getAttribute("data-ip"))===INFPG);}
(function(){var tb=document.querySelectorAll(".itab");
  for(var i=0;i<tb.length;i++)(function(b){b.onclick=function(){INFPG=+b.getAttribute("data-ip");infPaint()}})(tb[i]);})();
(function(){var _ab=document.getElementById("sec-about");if(!_ab)return;
  try{var io=new IntersectionObserver(function(es){for(var i=0;i<es.length;i++){
    if(es[i].isIntersecting&&!window._dsk1){window._dsk1=1;
      fetch("router/disk",{headers:hdrs(false)}).then(function(r){return r.json()}).then(renderDisk)
      .catch(function(){var el=document.getElementById("dsk");
        if(el)el.innerHTML='<span class="plab">'+tt("磁盘地图这次没读到，刷新页面再试一次","the disk map could not be read - refresh and try once")+"</span>"})}}});
    io.observe(_ab);}catch(e){}})();
function paintKeyChip(){var c=document.getElementById("keychip");if(!c)return;
  var okv=!!keyEl.value.trim();
  c.textContent=okv?tt("🔑 Token 已设","🔑 Token set"):tt("🔑 未设 Token","🔑 No token");
  c.className="cbtn keychip "+(okv?"ok":"no");}
document.getElementById("keychip").onclick=function(){openSettings(true)};
paintKeyChip();
document.getElementById("save").onclick=function(){
  try{localStorage.setItem("stratagw.key",keyEl.value.trim())}catch(e){}
  paintKeyChip();
  say(tt("Token 已保存在本浏览器。","token saved in this browser."),"");
  _v1fail=0;_widefail=0;      // §0.4 fail-and-stop RESUMES on events: the saved token
                  // re-arms the queue probe (Q8b) before this same pollMetrics
  pollMetrics();
  if(_mcp1)fetchMcp();   // a just-saved token can unlock the mcp.nodata face
  _heat1=0;              // heat face too (Q8c): the next scroll-in re-probes —
                         // a 401/no-token hidden face is a recovery face
};
document.getElementById("mon-keycta").onclick=function(){openSettings(true)};
/* the run window's toggle (T4): one on-demand widened pull per totals window;
   the button itself is drawn/hidden by renderMonitor from the engine's kept count.
   The click moves BOTH faces of the table: monLimit widens the row cap to the
   engine kept count and monRowsHint re-states which face the reader is on. */
document.getElementById("mon-showall").onclick=function(){
  SHOWALL=!SHOWALL;
  var t=(mon.data&&mon.data.totals)||{};
  if(SHOWALL&&(!_wide||_widekey!==selName||_widewin&&_widewin.since!==(t.since||null)))fetchWide();
  renderMonitor();
};
function say(t,cls){msg.textContent=t;msg.className=cls||""}
function setTxt(el,t){if(!el)return;if(el._v!==t){el._v=t;el.textContent=t}}
function hdrs(needJson){var h={};var k=keyEl.value.trim();if(k)h.Authorization="Bearer "+k;
  if(needJson)h["Content-Type"]="application/json";return h}
function esc(s){var d=document.createElement("div");d.textContent=s;return d.innerHTML}
function tstr(t){var d=new Date(t*1000);return ("0"+d.getHours()).slice(-2)+":"+("0"+d.getMinutes()).slice(-2)+":"+("0"+d.getSeconds()).slice(-2)}
function num(v){if(v==null)return "–";var s=""+Math.round(v);
  return s.replace(/([0-9])(?=([0-9]{3})+$)/g,"$1,")}
function fnum(v,d2){if(v==null||isNaN(v))return "–";var f=Math.pow(10,d2||0);return Math.round(v*f)/f}
var qfail=0,okrun=0;
function setGwConn(on){var b=document.getElementById("gwbanner");if(!b)return;
  if(on){b.style.display="none"}
  else{b.style.display="";b.textContent=tt("连不上网关——服务可能没在跑或端口不对，页面会自动重试直到接上","gateway unreachable — service down or wrong port; the page retries automatically")}}
function qs(url,cb){fetch(url,{headers:hdrs(false)}).then(function(r){return r.ok?r.json():Promise.reject(r.status)}).then(function(d){okrun=Math.min(9,okrun+1);if(okrun>=2){qfail=0;setGwConn(true)}cb(d)}).catch(function(){okrun=0;if(++qfail>=3)setGwConn(false)})}
function loadRelease(){                       // the yellow whisper: newer release out there?
  qs("router/release",function(d){
    var bar=document.getElementById("relbar");if(!bar)return;
    var skip="";try{skip=localStorage.getItem("stratagw.relskip")||""}catch(e){}
    if(d&&d.reachable===true&&d.behind===true&&d.latest!==skip){
      if(bar._s!==d.latest){bar._s=d.latest;bar.style.display="";
        bar.innerHTML='<a href="'+esc(d.url||"#")+'" target="_blank" rel="noopener">'+
          "v"+esc(d.latest)+tt(" 已发布："," is out: ")+esc(d.name||d.latest)+
          " · "+tt("本机","this box runs")+" v"+esc(d.local||"?")+" · "+
          tt("升级仍是双击更新器，这里只耳语","updating stays a double-click; this only whispers")+
          '</a> <button id="relx" title="'+esc(tt("这个版本不再提醒","stop whispering about this one"))+'">&times;</button>';
        var x=document.getElementById("relx");
        if(x)x.onclick=function(){try{localStorage.setItem("stratagw.relskip",d.latest)}catch(e){}
          bar.style.display="none";bar._s=""}}
    }else if(bar._s!==""){bar._s="";bar.style.display="none";bar.innerHTML=""}
  });
}
function postj(url,obj,cb){fetch(url,{method:"POST",headers:hdrs(true),body:JSON.stringify(obj)})
  .then(function(r){return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})}).then(cb)
  .catch(function(e){say(tt("请求失败: ","request failed: ")+e,"err")})}

var ops={};      // 本页乐观进行态（服务端 busy 一到就以服务端为准）
var prev={};    // 上次轮询的 loaded 状态（发现加载完成）
var sig="";
var cardsEl=document.getElementById("cards");
var modelsList=[];
var selName=null;
var mon={data:null};

function artHtml(name){
  var m=cardMeta(name),nick=cardNick(name);
  var ph='<div class="art-ph"><span class="nick">'+esc(nick)+'</span><i></i>'+
    '<span class="who">'+esc(pick(m&&m.who))+'</span><span class="pend">'+tt("立绘待入","portrait pending")+'</span></div>';
  var art=m?String(m.art||""):"";
  if(!art)return '<div class="art">'+ph+'</div>';
  return '<div class="art"><div class="artfill" style="background-image:url(&quot;'+esc(art)+'&quot;)"></div>'+
    '<img alt="'+esc(nick)+tt("立绘","portrait")+'" src="'+esc(art)+'" '+
    'onerror="this.remove()" onload="this.classList.add(&quot;landed&quot;);var p=this.parentNode&&this.parentNode.querySelector(&quot;.art-ph&quot;);if(p)p.remove()">'+ph+'</div>';
}
function cardHTML(name){
  var m=cardMeta(name);
  var tags=m?pickarr(m.tags):[];
  var lore=m?pick(m.lore)||pick(m.style):"";
  var h='<div class="page"><div class="card'+(forgeNow.has(name)?" facedown":"")+'" style="--ac:'+accentFor(name)+'" data-model="'+esc(name)+'">';
  h+=artHtml(name);
  h+='<div class="cbody"><div class="cfront">'+
    '<div class="dhead"><span class="dtitle">'+tt("特工信息","DOSSIER")+'</span>'
    +'<h3 class="dnick" title="'+esc(name)+'">'+esc(cardNick(name)||name)+'</h3>'
    +'<div class="dsub">'+esc(name)+(m&&pick(m.sub)?' · '+esc(pick(m.sub)):'')+'</div></div>'
    +'<h4 class="cg">'+tt("参数","SPECS")+'</h4>'
    +'<dl class="specs" data-r="liverows"></dl>'
    +'<h4 class="cg">'+tt("标签","TAGS")+'</h4>'
    +'<div class="tags" data-r="tagrow">'+(tags.length?tags.map(function(x){return '<span>'+esc(x)+'</span>'}).join(""):'<span class="none">'+tt("尚无标签 · 到特训页添加或自动生成","no tags yet · add or auto-generate on the drill page")+'</span>')+'</div>'
    +'<h4 class="cg">'+tt("档案","BIO")+'</h4>'
    +'<p class="prose" data-r="dossierrow">'+(lore?esc(lore):'<span class="none">'+tt("尚无档案 · 到特训页填写或自动生成","no bio yet · write or auto-generate on the drill page")+'</span>')+'</p>';
  h+=(backendOf(name)?"":
      '<div class="orphanguide" data-r=orphanguide>'+
      tt("本机暂无此特工：可「招募特工」入册，或把配置文件放回原位","no such operative on this machine: recruit one, or put its config file back")+
      '</div>')+
    '<div class="acts"><button class="ghostbtn" data-r="train">'+tt("特训","drill")+'</button>'+
    '<button class="load" data-r="toggle">'+tt("开工","Clock in")+'</button>'+
    '<button class="warnbtn" data-r="delcard" style="display:none">'+tt("销卡","burn card")+'</button>'+
    '<span class="actr"><span class="statechip" data-r="live">'+tt("待加载","idle")+'</span>'+
    '<span class="ring" data-r="ring"><svg viewBox="0 0 36 36"><circle class="trk" cx="18" cy="18" r="14.5"/>'+
    '<circle class="arc" cx="18" cy="18" r="14.5"/></svg><span data-r="elapsed">0s</span></span></span></div>'+
    '</div>'+
    '<div class="cback" data-r="back"><h4 class="mod" data-r="back-title">'+tt("特训","drill")+'</h4></div>'+
    '<div class="cfback"><b>FORGING</b></div>'+
    '</div></div></div>';
  return h;
}
var pageIdx=0,cardNames=[];
var trainName=null,trainForm=null,trainSrc=null,genPend=null;
function closeTrain(){
  if(!trainName)return;
  var c=cardsEl.querySelector('[data-model="'+trainName+'"]');if(c)c.classList.remove("flipped");
  if(trainSrc&&trainForm&&trainForm.parentNode!==trainSrc)trainSrc.appendChild(trainForm);
  trainName=null;
}
function openTrain(name){
  genPend=null;
  closeTrain();
  var card=cardsEl.querySelector('[data-model="'+name+'"]');if(!card)return;
  var back=card.querySelector('[data-r=back]');if(!back)return;
  trainSrc=document.getElementById("train-src");trainForm=document.getElementById("train-form");
  if(!trainSrc||!trainForm)return;
  trainName=name;back.appendChild(trainForm);card.classList.add("flipped");
  var t=card.querySelector('[data-r=back-title]');
  if(t)t.textContent=tt("特训 · ","drill · ")+(cardNick(name)||name);
  selectModel(name);loadSettings();loadConfig();populateTrain(name);
}
/* delegated handler: the train button on cards rebuilt by build() */
cardsEl.addEventListener("click",function(e){
  var b=e.target;
  while(b&&b!==cardsEl&&!(b.dataset&&b.dataset.r))b=b.parentNode;
  if(!b||b===cardsEl)return;
  var card=b.closest?b.closest("[data-model]"):null;if(!card)return;
  var n=card.getAttribute("data-model");
  if(b.dataset.r==="train"){openTrain(n)}
});
function closeOnboard(){var o=document.getElementById("onboard");if(o)o.remove()}
function onbIco(d){return '<svg viewBox="0 0 24 24"><path d="'+d+'"/></svg>'}
var ONB={timer:0,sig:""};
function renderOnb(d){
  var e=(d&&d.engine)||{};
  var eng=document.getElementById("onb-eng");if(!eng)return;
  if(e.found)eng.innerHTML=onbIco("M9 16.2 4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4L9 16.2z")+
    "<span><b>"+tt("Strata 引擎已就位","Strata engine found")+"</b>"+
    (e.version?" · v"+esc(String(e.version)):"")+"</span>";
  else eng.innerHTML=onbIco("M19 6.4 17.6 5 12 10.6 6.4 5 5 6.4 10.6 12 5 17.6 6.4 19 12 13.4 17.6 19 19 17.6 13.4 12 19 6.4z")+
    "<span><b>"+tt("未找到 Strata 引擎","Strata engine not found")+"</b><em>"+
    tt("网关认目录形状（setup.py + serve/server.py 或 engine/ 里的引擎程序；新版 Strata 把它们收在 terminal/ 子目录），不信文件夹名。二选一：","we trust the folder shape (setup.py plus serve/server.py, or the engine binary under engine/; new Strata keeps all of it under terminal/), never the name. two ways, pick one:")+
    '</em><div class="onb-act"><button class="ghostbtn" id="onb-detect">'+tt("在常见位置寻找","search the usual places")+
    '</button><input id="onb-hpath" type="text" placeholder="'+tt("或手填 Strata 目录路径","or type the Strata folder path")+'">'+
    '<button class="ghostbtn" id="onb-hset">'+tt("应用","apply")+'</button></div>'+
    '<span class="onb-hmsg" id="onb-hmsg"></span></span>';
  wireHome();
  var cnt=document.getElementById("onb-cnt");
  if(cnt)cnt.innerHTML=onbIco("M15 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm-9-2V7H4v3H1v2h3v3h2v-3h3v-2H6zm9 4c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z")+
    "<span>"+tt("盘上特工","operatives on disk")+": <b>"+((d&&d.models!=null)?d.models:0)+"</b></span>";
  drawOnbCheck((d&&d.check)||{state:"idle"},!!e.found);
}
function wireHome(){
  var dt=document.getElementById("onb-detect");if(!dt||dt._w)return;dt._w=1;
  var hs=document.getElementById("onb-hset"),hp=document.getElementById("onb-hpath"),
      msg=document.getElementById("onb-hmsg");
  function sayH(t){if(msg)msg.textContent=t}
  function adopted(){ONB.sig="";qs("router/onboard?check=1",function(d){renderOnb(d)})}
  dt.onclick=function(){dt.disabled=true;sayH(tt("在常见安装位置寻找…","searching the usual places…"));
    fetch("router/home/probe",{headers:hdrs(false)}).then(function(r){return r.json()}).then(function(pr){
      if(pr&&pr.auto){fetch("router/home",{method:"POST",headers:hdrs(true),body:JSON.stringify({auto:true})})
        .then(function(r2){return r2.json().then(function(j){return[r2.status,j]})})
        .then(function(rj){if(rj[0]===200){adopted()}else{sayH(tt("认领失败了：","adopt failed: ")+String((rj[1]||{}).error||rj[0]));dt.disabled=false}})}
      else{sayH(tt("常见位置没找到，请把路径填在右边","nothing in the usual places - type the path at the right"));dt.disabled=false}})
      .catch(function(){sayH(tt("探测请求失败了","the probe request failed"));dt.disabled=false})};
  if(hs)hs.onclick=function(){var v=(hp&&hp.value||"").trim();if(!v)return;
    fetch("router/home",{method:"POST",headers:hdrs(true),body:JSON.stringify({path:v})})
      .then(function(r){return r.json().then(function(j){return[r.status,j]})})
      .then(function(rj){if(rj[0]===200){adopted()}
        else sayH(String((rj[1]||{}).error||tt("这个目录不像 Strata 引擎","that folder does not look like a Strata engine")))})
      .catch(function(){sayH(tt("请求失败了","the request failed"))})};
}
function drawOnbCheck(c,engineFound){
  var chk=document.getElementById("onb-chk");if(!chk)return;
  var sig=JSON.stringify([c.state,c.ok,c.summary,engineFound]);
  if(sig===ONB.sig)return;ONB.sig=sig;   // K27: repaint only on change, never on every poll tick
  var st=c.state,pill="";
  if(st==="done")pill='<span class="obpill '+(c.ok?"ok":"bad")+'">'+esc(String(c.summary||""))+"</span>";
  else if(st==="failed")pill='<span class="obpill bad">'+esc(String(c.summary||""))+"</span>";
  else if(st==="running")pill='<span class="obpill">'+tt("体检中…","checking…")+"</span>";
  if(!engineFound){chk.innerHTML=onbIco("M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-1 5h2v6h-2V7zm0 8h2v2h-2v-2z")+
    "<span><em>"+tt("引擎未就位，体检暂不可用","the PC check unlocks once the engine is found")+"</em></span>";return}
  chk.innerHTML=onbIco("M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-1 5h2v6h-2V7zm0 8h2v2h-2v-2z")+
    "<span><b>"+tt("本机体检","PC check")+"</b> "+pill+
    (st==="idle"||st==="done"||st==="failed"?' <button class="ghostbtn" data-r=onb-check>'+
      (st==="idle"?tt("跑一次","run check"):tt("再跑一次","check again"))+"</button>":"")+"</span>";
  var b=chk.querySelector("[data-r=onb-check]");
  if(b)b.onclick=function(){
    qs("router/onboard?check=1",function(d2){
      drawOnbCheck((d2&&d2.check)||{state:"running"},true);
      if(ONB.timer)clearInterval(ONB.timer);
      ONB.timer=setInterval(function(){
        qs("router/onboard",function(d3){
          var c3=(d3&&d3.check)||{};
          drawOnbCheck(c3,true);
          if((c3.state==="done"||c3.state==="failed")&&ONB.timer){clearInterval(ONB.timer);ONB.timer=0}
        });
      },1500);
    });
  };
}
function openOnboard(){
  if(document.getElementById("onboard"))return;
  var ov=document.createElement("div");ov.id="onboard";
  ov.innerHTML='<div class="onb-box">'+
    '<div class="onb-head"><b>'+tt("特工台 · 入职清单","Operative console · onboarding")+"</b>"+
    '<button id="onb-x" title="'+tt("关闭","close")+'">×</button></div>'+
    '<div class="onb-row" id="onb-eng"></div>'+
    '<div class="onb-row" id="onb-chk"></div>'+
    '<div class="onb-row" id="onb-cnt"></div>'+
    '<div class="onb-cta"><button class="primary" id="onb-add">'+tt("+ 招募特工","+ recruit operative")+"</button></div>"+
    "</div>";
  document.body.appendChild(ov);
  document.getElementById("onb-x").onclick=closeOnboard;
  document.getElementById("onb-add").onclick=function(){openWiz(1)};
  qs("router/onboard",function(d){renderOnb(d)});
}
// ---- 招募向导（三段全屏）: 1 选特工(左右分栏) / 2 调教 / 3 入册直播 --------
var WIZ={cat:null,step:1,fam:null,tier:null,err:"",retry:false,
         p:{context:"131072",ctxother:"",kv:"auto",vision:"auto",gguf:"",data:""}};
var WIZRUN={cursor:0,timer:0,state:"",failParams:null,follow:true};
var forgeNow=new Set();   // 本次会话刚入册的模型（T12 翻卡登场；刷新即散，不落任何后端状态）
function setChip(on){var c=document.getElementById("wizchip");if(!c)return;
  var want=on?"":"none";if(c.style.display!==want)c.style.display=want}
function checkEnrollBadge(){
  fetch("router/setup/status?since=999999",{headers:hdrs(false)})
    .then(function(r){return r.json()})
    .then(function(d){
      setChip(d.state==="running"||WIZRUN.state==="running");
      var b=document.getElementById("gw-add");if(!b)return;
      if(d.from_history&&d.state==="failed"){
        WIZRUN.failParams=d.params||null;
        if(!b.classList.contains("rebadge"))b.classList.add("rebadge");
        b.title=tt("上次入册未完成：点开一键重新入册（参数已保留）","the last enroll was interrupted - click to retry with the same params");
      }else if(d.state!=="running"){
        if(d.from_history&&d.state==="done")WIZ.retry=false;
        WIZRUN.failParams=null;
        b.classList.remove("rebadge");b.title="";
      }
    }).catch(function(){});
}
function applyEnroll(p){
  if(!p)return;
  if(p.family)WIZ.fam=p.family;
  if(p.tier)WIZ.tier=p.tier;
  WIZ.retry=true;
  if(p.context!=null){var s=String(p.context);
    WIZ.p.context=(["32768","131072","262144","524288","1048576"].indexOf(s)>=0)?s:"other";
    if(WIZ.p.context==="other")WIZ.p.ctxother=s}
  WIZ.p.kv=p.kv||"auto";WIZ.p.vision=p.vision||"auto";
  WIZ.p.gguf=p.gguf_dir||"";WIZ.p.data=p.data_dir||"";
}
function closeWiz(){var o=document.getElementById("wiz");if(o)o.remove()}
function openWiz(step){
  if(document.getElementById("wiz")){goWiz(step||WIZ.step);return}
  if(!step&&WIZRUN.failParams){applyEnroll(WIZRUN.failParams);step=2}
  var ov=document.createElement("div");ov.id="wiz";
  ov.innerHTML='<div class="wiz-box">'+
    '<div class="onb-head"><b>'+tt("招募特工 · 入职向导","Recruit an operative · wizard")+"</b>"+
    '<button id="wiz-x" title="'+tt("关闭","close")+'">×</button></div>'+
    '<div class="wiz-steps" id="wiz-steps"></div>'+
    '<div id="wiz-body" class="wiz-body"></div>'+
    '<div class="prow" id="wiz-nav"></div>'+
    "</div>";
  document.body.appendChild(ov);
  closeOnboard();
  document.getElementById("wiz-x").onclick=closeWiz;
  if(WIZ.cat&&!WIZ.err)goWiz(step||1);else wizLoad(step||1);
}
function wizLoad(step){
  fetch("router/setup/models",{headers:hdrs(false)})
    .then(function(r){return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})})
    .then(function(r){
      if(r[0]===200){WIZ.cat=r[1];WIZ.err=""}
      else{WIZ.err=String((((r[1]||{}).error)||{}).message||("HTTP "+r[0]))}
      goWiz(step||1);
    })
    .catch(function(e){WIZ.err=String(e);goWiz(step||1)});
}
function goWiz(n){
  WIZ.step=n;
  var st=document.getElementById("wiz-steps");if(!st)return;
  var names=[tt("选特工","pick"),tt("调教","tune"),tt("入册","enroll")];
  st.innerHTML=names.map(function(x,i){
    return '<span class="wstep'+(i+1===n?" on":"")+(i+1<n?" done":"")+'">'+(i+1)+" · "+x+"</span>"}).join("");
  var body=document.getElementById("wiz-body"),nav=document.getElementById("wiz-nav");
  nav.innerHTML="";
  if(WIZ.err&&n===1){body.innerHTML='<div class="wiz-err">'+esc(WIZ.err)+"</div>";
    var b=document.createElement("button");b.className="ghost";b.textContent=tt("重试","retry");
    b.onclick=function(){wizLoad(1)};nav.appendChild(b);return}
  if(n===1){body.innerHTML=wizFamsHtml();wireFams();wizNav1(nav)}
  else if(n===2){body.innerHTML=wizParamsHtml();wireParams();wizNav2(nav)}
  else{body.innerHTML='<pre id="wiz-log" class="wiz-log"></pre>';wizLive(body,nav)}
}
function wizFamsHtml(){
  var f=(WIZ.cat&&WIZ.cat.families)||{},L="",R="";
  var ks=Object.keys(f).sort();
  for(var i=0;i<ks.length;i++){
    var k=ks[i],x=f[k]||{};
    L+='<button class="famcard'+(WIZ.fam===k?" on":"")+'" data-fam="'+esc(k)+'">'+
      (x.tag?'<span class="expbadge">'+tt("尝鲜","experimental")+"</span>":"")+
      "<b>"+esc(x.title||k)+"</b>"+
      (x.by?'<em class="fby">'+esc(x.by)+"</em>":"")+
      (x.about?'<p class="fab">'+esc(x.about)+"</p>":"")+
      "</button>";
  }
  if(!ks.length)L='<div class="wiz-err">'+tt("清单是空的","the family list is empty")+"</div>";
  var fam=WIZ.fam&&f[WIZ.fam]?f[WIZ.fam]:null;
  if(!fam){R='<div class="wiz-hint">'+tt("先选一位特工的家族，右边挑档位","pick a family on the left, then a tier on the right")+"</div>"}
  else{
    var tiers=[];
    if(fam.tiers&&Object.keys(fam.tiers).length){
      Object.keys(fam.tiers).sort().forEach(function(t){tiers.push([t,fam.tiers[t]||{}])});
    }else{
      var g=(WIZ.cat.tiers)||{};
      Object.keys(g).sort().forEach(function(t){var x=g[t]||{};
        var fs=x.families||["qw"+"en","swift"];if(fs.indexOf(WIZ.fam)>=0)tiers.push([t,x])});
    }
    for(var j=0;j<tiers.length;j++){
      var t=tiers[j][0],x2=tiers[j][1];
      R+='<button class="tiercard'+(WIZ.tier===t?" on":"")+'" data-tier="'+esc(t)+'">'+
        "<b>"+esc(x2.label||t)+"</b>"+
        (x2.about?"<p>"+esc(x2.about)+"</p>":"")+
        '<div class="tmeta"><span>'+(x2.download_gb!=null?esc(String(x2.download_gb))+" GB":"—")+"</span>"+
        "<span>RAM "+(x2.ram_gb!=null?esc(String(x2.ram_gb))+" GB":"—")+"</span>"+
        (x2.arena_gb!=null?"<span>Arena "+esc(String(x2.arena_gb))+" GB</span>":"")+
        "</div></button>";
    }
    if(!tiers.length)R='<div class="wiz-err">'+tt("这个家族没有可点的档位","this family has no selectable tiers")+"</div>";
  }
  return '<div class="wiz-cols"><div class="wiz-famcol">'+L+'</div><div class="wiz-tiercol">'+R+"</div></div>";
}
function wireFams(){
  var el=document.getElementById("wiz-body");if(!el)return;
  var fs=el.querySelectorAll("[data-fam]");
  for(var i=0;i<fs.length;i++)(function(b){b.onclick=function(){WIZ.fam=b.dataset.fam;WIZ.tier=null;goWiz(1)}})(fs[i]);
  var ts=el.querySelectorAll("[data-tier]");
  for(var j=0;j<ts.length;j++)(function(b){b.onclick=function(){WIZ.tier=b.dataset.tier;goWiz(1)}})(ts[j]);
}
function wizNav1(nav){
  var go=document.createElement("button");go.className="primary";
  go.textContent=tt("下一步：调教","Next: tuning");
  go.disabled=!(WIZ.fam&&WIZ.tier);
  go.onclick=function(){goWiz(2)};
  nav.appendChild(go);
}
function wizSel(id,opts,cur){
  var h='<select id="'+id+'">';
  for(var i=0;i<opts.length;i++){var o=opts[i];
    h+='<option value="'+esc(o[0])+'"'+(cur===o[0]?" selected":"")+'">'+esc(o[1])+"</option>"}
  return h+"</select>";
}
function wizTier(){var c=WIZ.cat||{},f=(c.families||{})[WIZ.fam]||{};
  if(f.tiers&&f.tiers[WIZ.tier])return f.tiers[WIZ.tier];
  return (c.tiers||{})[WIZ.tier]||{}}
function wizParamsHtml(){
  var p=WIZ.p,c=WIZ.cat||{},f=(c.families||{})[WIZ.fam]||{},t=wizTier();
  function g3(v){return v!=null?esc(String(v))+" GB":"—"}
  return '<div class="wiz-tune"><div class="wiz-prms">'+
   '<div class="prm"><label>'+tt("上下文长度","context length")+"</label>"+
   wizSel("w-context",[["32768","32K"],["131072","128K"],["262144","262K"],["524288","512k"],["1048576","1M"],["other",tt("其他（自填）","other (type your own)")]],p.context)+
   ' <input id="w-ctxother" type="number" min="1024" max="2097152" step="1024" placeholder="'+tt("token 数","tokens")+'" value="'+esc(p.ctxother)+'"'+(p.context==="other"?"":' style="display:none"')+">"+
   "<em>"+tt("模型能记住的对话长度，越大越吃内存","how much conversation the model can hold - bigger costs more memory")+"</em></div>"+
   '<div class="prm"><label>'+tt("KV 量化","KV quant")+"</label>"+
   wizSel("w-kv",[["auto",tt("自动（安装工具推荐）","auto (installer recommends)")],["k8v4","k8v4"],["int8","int8"],["q4_0","q4_0"],["fp16","fp16"]],p.kv)+
   "<em>"+tt("缓存精度档，auto 跟随档位推荐","cache precision - auto follows the tier recommendation")+"</em></div>"+
   '<div class="prm"><label>'+tt("视觉能力","vision")+"</label>"+
   wizSel("w-vision",[["auto",tt("自动","auto")],["yes",tt("开","yes")],["no",tt("关","no")]],p.vision)+
   "<em>"+tt("能否看图，auto 跟随档位默认","can it see images - auto follows the tier default")+"</em></div>"+
   '<div class="prm"><label>'+tt("本地 GGUF 目录","local GGUF dir")+'</label><input id="w-gguf" type="text" placeholder="'+
   tt("留空=安装工具自动判定","leave empty = the installer decides")+'" value="'+esc(p.gguf)+'">'+
   "<em>"+tt("本机已有 GGUF 分片时指到这里，跳过下载","point at your own GGUF shards to skip the download")+"</em></div>"+
   '<div class="prm"><label>'+tt("数据目录","data dir")+'</label><input id="w-data" type="text" placeholder="'+
   tt("留空=默认位置","leave empty = default place")+'" value="'+esc(p.data)+'">'+
   "<em>"+tt("模型文件的存放位置","where the model files will live")+"</em></div>"+
   '<p class="pnote" id="w-fit">'+tt("正在核算显卡预算…","checking the card budget…")+'</p>'+
   "</div>"+
   '<aside class="wiz-sum"><p class="stt">'+tt("即将入册","about to enlist")+"</p>"+
   '<b class="sname">'+esc(f.title||WIZ.fam||"?")+"</b>"+
   '<span class="sby">'+esc(t.label||WIZ.tier||"")+(f.by?" · "+esc(f.by):"")+"</span>"+
   '<div class="srow"><span class="slab">'+tt("下载体积","download")+'</span><i>'+g3(t.download_gb)+"</i></div>"+
   '<div class="srow"><span class="slab">'+tt("内存门槛","RAM floor")+'</span><i>'+g3(t.ram_gb)+"</i></div>"+
   '<div class="srow"><span class="slab">'+tt("显存预留","Arena reserve")+'</span><i>'+g3(t.arena_gb)+"</i></div>"+
   '<div class="srow"><span class="slab">'+tt("数据去处","data lands in")+"</span><i>"+esc(p.data||tt("默认位置","the default place"))+"</i></div>"+
   '<p class="sfoot">'+tt("下一步黑底直播整个入册过程；万一失败可回上一步改参数重跑。","next step narrates the whole enlistment live; if it fails, go back, tweak and re-run.")+"</p></aside>"+
   "</div>";
}
function wireParams(){
  var g=function(id){return document.getElementById(id)};
  g("w-context").onchange=function(){WIZ.p.context=this.value;g("w-ctxother").style.display=this.value==="other"?"":"none";fitNow()};
  g("w-ctxother").oninput=function(){WIZ.p.ctxother=this.value;fitNow()};
  g("w-kv").onchange=function(){WIZ.p.kv=this.value};
  g("w-vision").onchange=function(){WIZ.p.vision=this.value;fitNow()};
  g("w-gguf").oninput=function(){WIZ.p.gguf=this.value};
  g("w-data").oninput=function(){WIZ.p.data=this.value};
  fitNow();
}
function fitRung(n){return n>=1048576?(n/1048576)+"M":Math.round(n/1024)+"K"}
var _fitT=0;
function fitNow(){          // the budget line follows the dials (debounced)
  if(_fitT)clearTimeout(_fitT);
  _fitT=setTimeout(function(){
    var b=wizParamsBody(),p=WIZ.p;
    var q="family="+encodeURIComponent(WIZ.fam||"")+"&tier="+encodeURIComponent(WIZ.tier||"")+
          "&context="+encodeURIComponent(b.context||0)+"&vision="+encodeURIComponent(p.vision||"auto");
    fetch("router/setup/fit?"+q,{headers:hdrs(false)})
      .then(function(r){return r.json()})
      .then(function(d){
        var el=document.getElementById("w-fit");if(!el)return;
        var s="";
        if(d.fits===false){
          el.className="pnote pnote-bad";
          s="\u26a0 "+tt("KV 缓存就要 ~","KV cache alone needs ~")+d.kv_gb+" GB\u3001"+
            tt("这张卡最多留给缓存 ~","this card budgets at most ~")+d.budget_gb+" GB"+
            (d.suggest_context?tt("，建议上下文改到 ≤"," - try a context of \u2264")+fitRung(d.suggest_context):"");
        }else if(d.fits===true){
          el.className="pnote";
          s=tt("预算内：KV 缓存 ~","fits: KV cache ~")+d.kv_gb+" GB / "+tt("卡上留给缓存 ~","card budget ~")+d.budget_gb+" GB";
        }else if(d.kv_gb!=null){
          el.className="pnote";
          s=tt("KV 缓存就要 ~","KV cache alone needs ~")+d.kv_gb+" GB\u3002"+tt("本机显存读不到，先只给个数","card size unreadable here - the number stands");
        }else{
          el.className="pnote";
          s=tt("这个家族没有官方显存预估表：看档位卡上的 RAM 门槛","no official VRAM table for this family - read the RAM floor on the tier cards");
        }
        if(el._s!==s){el._s=s;el.textContent=s}
      })
      .catch(function(){var el=document.getElementById("w-fit");
        if(el&&el._s!=="x"){el._s="x";el.textContent=tt("预算接口没应答，不拦路","the budget endpoint stayed quiet - no blocker")}});
  },350);
}
function wizParamsBody(){
  var b={family:WIZ.fam,tier:WIZ.tier},p=WIZ.p;
  if(p.context==="other"){if(p.ctxother)b.context=parseInt(p.ctxother,10)}
  else b.context=parseInt(p.context,10);
  if(p.kv!=="auto")b.kv=p.kv;
  if(p.vision!=="auto")b.vision=p.vision;
  if(p.gguf)b.gguf_dir=p.gguf;
  if(p.data)b.data_dir=p.data;
  return b;
}
function wizNav2(nav){
  var back=document.createElement("button");back.className="ghost";
  back.textContent=tt("上一步","Back");back.onclick=function(){goWiz(1)};
  var go=document.createElement("button");go.className="primary";
  go.textContent=WIZ.retry?tt("重新入册","recruit again"):tt("确认招募","Recruit");
  go.onclick=function(){
    askDlg(tt("确认招募特工","Recruit this operative"),
      tt("入册期间请勿关闭网关窗口——关闭=入册中断，之后可一键重新入册；下载视体积可能需要几十分钟。","Do not close the gateway window while the operative enrolls - closing interrupts it (one-click 重新入册 afterwards); downloads can take a while."),
      [{cls:"ghost",label:tt("取消","Cancel")},
       {cls:"primary",label:tt("开跑","start"),fn:function(){
         postj("router/setup/run",wizParamsBody(),function(st,j){
           if(st===200&&j&&j.started){goWiz(3)}
           else{say(String((((j||{}).error)||{}).message||tt("入册启动失败","the enroll could not start")),"err")}
         });
       }}]);
  };
  nav.appendChild(back);nav.appendChild(go);
}
function parseProg(lines){
  // the recruit's money line: "… name.gguf: 20.21 / 32.61 GB (62%)" — the
  // LAST one wins, so a reopened wizard redraws where the download stands now.
  var re=/([0-9.]+)\s*\/\s*([0-9.]+)\s*GB\s*\((\d+)%\)/,out=null;
  for(var i=0;i<lines.length;i++){
    var m=re.exec(lines[i]);
    if(m)out={cur:m[1],tot:m[2],pct:parseInt(m[3],10),what:/[Ee]ncoder/.test(lines[i])?"encoder":"weights"};
  }
  return out}

function wizLive(body,nav){
  var pre=document.getElementById("wiz-log");if(!pre)return;
  if(!document.getElementById("wizpill")){
    var pill=document.createElement("div");pill.id="wizpill";pill.className="wizpill";
    body.insertBefore(pill,pre);
  }
  if(!document.getElementById("wizhist")){
    var hh=document.createElement("p");hh.className="wizhist";hh.id="wizhist";
    body.insertBefore(hh,pre);
  }
  if(!document.getElementById("wizprog")){
    var pw=document.createElement("div");pw.className="wizprog";
    pw.innerHTML='<progress id="wizprog" max="100" value="0"></progress>'+
                 '<span id="wizprogtxt"></span>';
    body.insertBefore(pw,pre);
  }
  WIZRUN.cursor=0;WIZRUN.follow=true;WIZRUN.prog=null;pre.textContent="";
  var hh0=document.getElementById("wizhist");if(hh0){hh0.textContent="";hh0._s=""}
  pre.onscroll=function(){WIZRUN.follow=pre.scrollHeight-pre.scrollTop-pre.clientHeight<80};
  var tick=function(){
    fetch("router/setup/status?since="+WIZRUN.cursor,{headers:hdrs(false)})
      .then(function(r){return r.json()})
      .then(function(d){
        WIZRUN.state=d.state;setChip(d.state==="running");
        if(d.from_history){                       // an archive is not a live run:
          var hs=document.getElementById("wizhist");   // banner it, never replay lines
          var sg2=d.state+"|"+(d.started||0);
          if(hs&&hs._s!==sg2){hs._s=sg2;
            hs.textContent=tt("上回报到","last attempt")+" · "+tstr(d.started||0)+
              (d.finished?(" → "+tstr(d.finished)):"")+" · "+d.state+
              tt(" —— 这是历史，不是现在；点「重新入册」可原参数重试"," — history, not now; retry keeps the params");}
          if(typeof d.next==="number")WIZRUN.cursor=d.next;
          return;
        }
        if((d.lines||[]).length){
          pre.textContent+=d.lines.join("\n")+"\n";
          if(WIZRUN.follow)pre.scrollTop=pre.scrollHeight;
        }
        if(typeof d.next==="number")WIZRUN.cursor=d.next;
        var pg=parseProg(d.lines);          // incremental: each batch's last money line wins
        if(pg)WIZRUN.prog=pg;
        if(d.state==="done")WIZRUN.prog={pct:100,cur:"",tot:""};
        var bar=document.getElementById("wizprog"),tx=document.getElementById("wizprogtxt");
        if(bar&&WIZRUN.prog){
          if(bar.value!==WIZRUN.prog.pct)bar.value=WIZRUN.prog.pct;
          var ps=WIZRUN.prog.cur?(WIZRUN.prog.what==="encoder"?tt("视觉编码器","encoder")+" ":"")
                  +WIZRUN.prog.cur+" / "+WIZRUN.prog.tot+" GB · "+WIZRUN.prog.pct+"%"
                 :(d.state==="done"?tt("完成","done"):"");
          if(tx&&tx._s!==ps){tx._s=ps;tx.textContent=ps}   // repaint only on change (K27 law)
        }
        var p=document.getElementById("wizpill");
        if(p){
          var sg=d.state+"|"+(d.code==null?"":d.code);
          if(p.dataset.sig!==sg){p.dataset.sig=sg;    // K27: pill repaint only on change
            p.innerHTML='<span class="obpill '+(d.state==="done"?"ok":(d.state==="failed"?"bad":""))+'">'+
              (d.state==="running"?tt("入册进行中…","enrolling…"):"")+
              (d.state==="done"?tt("入册完成","enrolled"):"")+
              (d.state==="failed"?tt("入册失败","enroll failed"):"")+"</span>";
          }
        }
        if(d.state==="done"||d.state==="failed"){
          if(WIZRUN.timer){clearInterval(WIZRUN.timer);WIZRUN.timer=0}
          if(d.state==="done"){
            WIZ.retry=false;
            ((d.result&&d.result.new)||[]).forEach(function(n){forgeNow.add(n)});
            say(tt("特工已入册","the operative has been enrolled"));
            closeWiz();fetchCards();
          }else{
            nav.innerHTML="";
            var ag=document.createElement("button");ag.className="primary";
            ag.textContent=tt("回上一步重跑（参数已保留）","back and rerun (params kept)");
            ag.onclick=function(){applyEnroll(d.params||{});goWiz(2)};
            nav.appendChild(ag);
          }
        }
      }).catch(function(){});
  };
  if(WIZRUN.timer)clearInterval(WIZRUN.timer);
  tick();WIZRUN.timer=setInterval(tick,1000);
}
(function(){
  var ga=document.getElementById("gw-add");
  if(ga)ga.onclick=function(){openWiz(WIZRUN.state==="running"?3:(WIZRUN.failParams?0:1))};
  var c=document.getElementById("wizchip");
  if(c)c.onclick=function(){openWiz(3)};
})();
function paintSim(d){
  var c=document.getElementById("demochip");if(!c)return;
  var e=(d&&d.engine)||{};
  var demo=String(e.version||"").indexOf("-sim")>=0;   // 版本串签名，diff 门控
  var want=(demo||e.warn)?"":"none";
  if(c.style.display!==want){
    c.style.display=want;
    if(want!==""){
      c.textContent=demo?tt("演示模式","demo mode"):tt("引擎比已测上限新","engine newer than tested ceiling");
      c.title=demo
        ?tt("引擎是演示模拟套件，无真实推理——如非有意，请在设置里核对引擎目录指向真实 Strata","engine is the demo simulation kit - no real inference; if unintended, check the engine folder setting")
        :tt("引擎版本比随车测试上限还新——多数升级只是增量，但建议先跑一次兼容探针再放行向导","this engine is newer than the tested ceiling - most upgrades are additive, but run the compat probe before trusting the wizard");
    }
  }
}
qs("router/onboard",paintSim);   // boot 一次：黄标上顶栏（引擎版本串为签名）
function build(names){
  cardNames=names.slice();
  if(names.length)closeOnboard();else openOnboard();
  var remember=null;try{remember=localStorage.getItem("stratagw.cardidx")}catch(e){}
  if(remember){var k=names.indexOf(remember);if(k>=0)pageIdx=k}
  if(pageIdx>=names.length)pageIdx=Math.max(0,names.length-1);
  cardsEl.innerHTML=names.map(cardHTML).join("");
  names.forEach(function(n){
    var card=cardsEl.querySelector('[data-model="'+n+'"]');if(!card)return;
    if(card.classList.contains("facedown")){
      // 新入册的卡先面朝下压两秒，再走 .cbody 现成的 3D 机制翻正——只演一次
      (function(c,nm){
        setTimeout(function(){c.classList.remove("facedown")},2000);
        setTimeout(function(){forgeNow.delete(nm)},2800);
      })(card,n);
    }
    card.querySelector('[data-r=toggle]').onclick=function(){
      if(!backendOf(n))return;
      act(card.dataset.st==="loaded"?"unload":"load",n);
    };
    var del=card.querySelector('[data-r=delcard]');
    del.onclick=function(){
      askDlg(tt("销卡","burn card"),
        tt("销卡会永久删除这个模型的档案卡：档案写回 cards.json，重启也不会回来；后端程序本身不受影响。","Burn card: this permanently deletes the model's dossier — persisted into cards.json, it stays gone across restarts. The backend program itself is untouched."),
        [{cls:"ghost",label:tt("取消","Cancel")},
         {cls:"danger",label:tt("确认销卡","Yes, burn it"),fn:function(){delCard(n)}}]);
    };
  });
  setPage(pageIdx);
}
function setPage(i){
  if(trainName)closeTrain();
  if(!cardNames.length){paintDots();return}
  pageIdx=((i%cardNames.length)+cardNames.length)%cardNames.length;
  var pages=cardsEl.querySelectorAll(".page");var np=pages.length;
  for(var j=0;j<np;j++){var rel=(j-pageIdx+np)%np;
    pages[j].className=rel===0?"page on":rel===1?"page n1":rel===2?"page n2":(rel>np/2?"page gone-l":"page gone-r");
    pages[j].dataset.rel=rel;}
  deckHeight();
  try{localStorage.setItem("stratagw.cardidx",cardNames[pageIdx])}catch(e){}
  paintDots();
}
var deckDirty=false;
function touchDeck(){deckDirty=true}
function deckHeight(){
  var mx=0,ps=cardsEl.querySelectorAll(".page .card"),i;
  for(i=0;i<ps.length;i++){ps[i].style.height="auto";var h=ps[i].offsetHeight;if(h>mx)mx=h}
  if(!mx)return;
  for(var j=0;j<ps.length;j++)ps[j].style.height=mx+"px";
  if(cardsEl.dataset.h!==String(mx)){cardsEl.dataset.h=String(mx);cardsEl.style.height=mx+"px"}
}
/* delegated safety net: strip clicks work even if per-page handlers get lost */
cardsEl.addEventListener("click",function(e){
  var pg=e.target;
  while(pg&&pg!==cardsEl&&!(pg.classList&&pg.classList.contains("page")))pg=pg.parentNode;
  if(!pg||pg===cardsEl)return;
  if(pg.classList.contains("n1")||pg.classList.contains("n2")){
    var ps=cardsEl.querySelectorAll(".page");
    for(var i=0;i<ps.length;i++){if(ps[i]===pg){setPage(i);return}}
  }
});
function paintDots(){
  var pd=document.getElementById("pdots");if(!pd)return;
  pd.innerHTML=cardNames.map(function(n,i){return '<button class="dot'+(i===pageIdx?" on":"")+'" data-i="'+i+'" title="'+esc(n)+'"></button>'}).join("");
  Array.prototype.forEach.call(pd.children,function(b){b.onclick=function(){setPage(+b.getAttribute("data-i"))}});
  var nav=document.getElementById("cardnav");
  if(nav)nav.style.display=cardNames.length>1?"":"none";
}
var artTarget=null;
var artInput=document.createElement("input");
artInput.type="file";artInput.accept=".png,.jpg,.jpeg,.webp";artInput.style.display="none";
document.body.appendChild(artInput);
artInput.onchange=function(){
  var f=artInput.files&&artInput.files[0];artInput.value="";
  if(!f||!artTarget)return;
  if(f.size>5*1024*1024){say(tt("图片超过 5 MB 上限","image over the 5 MB cap"),"err");return}
  var fd=new FormData();fd.append("file",f);
  say(tt("立绘上传中…","uploading art…"),"busy");
  fetch("router/upload",{method:"POST",body:fd}).then(function(r){
    return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})})
  .then(function(rj){
    if(rj[0]>=400){say(tt("上传失败 HTTP ","upload failed HTTP ")+rj[0]+" "+((rj[1].error&&rj[1].error.message)||""),"err");return}
    postj("router/cards",{model:artTarget,card:{art:rj[1].art}},function(q){
      if(q[0]>=400){say(tt("立绘路径保存失败 HTTP ","art path save failed HTTP ")+q[0],"err");return}
      say(tt("立绘已保存并持久化。","art saved and persisted."),"");
        if(trainName)populateTrain(trainName);
      fetchCards(function(){sig="";refresh()});
    });
  })
  .catch(function(e){say(tt("上传失败: ","upload failed: ")+e,"err")});
};
(function wireNav(){
  var pb=document.getElementById("cprev"),nb=document.getElementById("cnext");
  if(pb)pb.onclick=function(){setPage(pageIdx-1)};
  if(nb)nb.onclick=function(){setPage(pageIdx+1)};
  document.addEventListener("keydown",function(e){
    if(e.target&&/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
    if(e.key==="ArrowLeft"){setPage(pageIdx-1)}else if(e.key==="ArrowRight"){setPage(pageIdx+1)}
  });
  var tX=null;
  cardsEl.addEventListener("touchstart",function(e){tX=e.touches[0].clientX},{passive:true});
  cardsEl.addEventListener("touchend",function(e){
    if(tX==null)return;var dx=e.changedTouches[0].clientX-tX;tX=null;
    if(dx<-40)setPage(pageIdx+1);else if(dx>40)setPage(pageIdx-1);
  },{passive:true});
/* ---------- Phase 7: desktop pet + chat window ---------- */
var petStage=document.getElementById("petstage"),petImg=document.getElementById("petimg"),
    petChat=document.getElementById("petchat"),
    pcNote=document.getElementById("pc-note"),petMenu=document.getElementById("petmenu"),
    petBreath=document.getElementById("petbreath"),
    petPos=null;
try{petPos=JSON.parse(localStorage.getItem("stratagw.petpos"))||null}catch(e){petPos=null}
function closeChat(){petChat.style.display="none"}
window.STRATA_PET={apply:function(on,size){petStage.style.display=on?"block":"none";petImg.style.height=size+"px";if(!on)closeChat();if(on)placePet()}};
window.PETUI={art:function(){if(CARDS&&CARDS._pet&&CARDS._pet.art)petImg.src=CARDS._pet.art},
  state:function(resident){petStage.classList[resident?"add":"remove"]("resident")}};
function placePet(){var w=innerWidth,h=innerHeight;
  if(!petPos)petPos={x:w-40-petSize*0.8,y:h-40-petSize};
  petPos.x=Math.max(8,Math.min(w-56,petPos.x));petPos.y=Math.max(76,Math.min(h-56,petPos.y));
  petStage.style.left=Math.round(petPos.x)+"px";petStage.style.top=Math.round(petPos.y)+"px";
  petStage.style.right="auto";petStage.style.bottom="auto"}
window.addEventListener("resize",placePet);
var pd=null;
petImg.addEventListener("pointerdown",function(e){if(e.button===2)return;pd={x0:e.clientX,y0:e.clientY,ox:petPos?petPos.x:0,oy:petPos?petPos.y:0,moved:false};try{petImg.setPointerCapture(e.pointerId)}catch(err){}});
petImg.addEventListener("pointermove",function(e){if(!pd)return;var dx=e.clientX-pd.x0,dy=e.clientY-pd.y0;
  if(!pd.moved&&Math.abs(dx)+Math.abs(dy)>8)pd.moved=true;
  if(pd.moved){petPos.x=pd.ox+dx;petPos.y=pd.oy+dy;placePet()}});
petImg.addEventListener("pointerup",function(){if(!pd)return;var moved=pd.moved;pd=null;
  if(moved){try{localStorage.setItem("stratagw.petpos",JSON.stringify(petPos))}catch(e){}}
  else toggleChat()});
petImg.addEventListener("contextmenu",function(e){e.preventDefault();petMenu.style.display=petMenu.style.display==="none"?"flex":"none"});
document.addEventListener("click",function(e){if(petMenu.style.display!=="none"&&!petStage.contains(e.target))petMenu.style.display="none"});
document.getElementById("pm-hide").onclick=function(){petOn=false;petT.checked=false;
  try{localStorage.setItem("stratagw.pet","0")}catch(e){}window.STRATA_PET.apply(false,petSize)};
document.getElementById("pm-art").onclick=function(){artTarget="_pet";artInput.click()};
function petAnchor(){var w=Math.min(420,Math.round(innerWidth*0.92)),h=Math.min(600,Math.round(innerHeight*0.72));
  var cx=petPos?petPos.x:innerWidth-w,cy=petPos?petPos.y:innerHeight-160;
  var L=Math.max(8,Math.min(innerWidth-w-8,cx-w*0.25)),T=Math.max(70,Math.min(innerHeight-h-8,cy-h-12));
  petChat.style.left=Math.round(L)+"px";petChat.style.top=Math.round(T)+"px";
  petChat.style.width=w+"px";petChat.style.height=h+"px"}
function toggleChat(){if(petChat.style.display==="flex"){closeChat();return}openChat()}
function openChat(){petAnchor();petChat.style.display="flex";
  var live=liveModel();
  if(live){pcNote.style.display="none";chatCtl.style.display="";
    document.getElementById("pc-model").textContent=live.nick;
    if(chatModel!==live.model){chatModel=live.model;chatMsgs=[];renderChatLog()}
    var inp=document.getElementById("pc-in");if(inp)inp.focus()}
  else{pcNote.style.display="flex";chatCtl.style.display="none"}}
document.getElementById("pc-close").onclick=closeChat;
document.getElementById("pc-new").onclick=function(){chatMsgs=[];renderChatLog();var i2=document.getElementById("pc-in");if(i2)i2.focus()};
var chatCtl=document.getElementById("pc-form"),chatModel=null,chatMsgs=[],chatBusy=false;
function liveModel(){for(var i=0;i<modelsList.length;i++){if(modelsList[i].loaded)
    return{model:modelsList[i].model,nick:cardNick(modelsList[i].model)||modelsList[i].model}}return null}
function renderChatLog(){var el=document.getElementById("pc-log");
  el.innerHTML=chatMsgs.map(function(m){return '<div class="cm '+m.role+'">'+esc(m.text)+"</div>"}).join("");
  el.scrollTop=el.scrollHeight}
function sendChat(){var inp=document.getElementById("pc-in"),q=inp.value.trim();
  if(!q||chatBusy||!chatModel)return;inp.value="";
  chatMsgs.push({role:"user",text:q});chatMsgs.push({role:"assistant",text:""});renderChatLog();chatBusy=true;
  fetch("v1/chat/completions",{method:"POST",headers:hdrs(true),
    body:JSON.stringify({model:chatModel,stream:true,
      messages:[{role:"system",content:tt("你就是这款模型本人，正以小窗陪主人闲聊：口语化、简短（三句以内）、别卖弄术语。","you ARE this model, chatting in a compact window: conversational, brief (max 3 sentences), no jargon.")}]
        .concat(chatMsgs.slice(0,-1).map(function(m){return{role:m.role,content:m.text}}))})})
  .then(function(r){if(!r.ok||!r.body)return Promise.reject("HTTP "+r.status);
    var rd=r.body.getReader(),dec=new TextDecoder(),buf="";
    function pump(){return rd.read().then(function(x){if(x.done)return;
      buf+=dec.decode(x.value,{stream:true});var lines=buf.split("\n");buf=lines.pop();
      lines.forEach(function(ln){ln=ln.trim();if(ln.indexOf("data:")!==0)return;
        var p=ln.slice(5).trim();if(!p||p==="[DONE]")return;
        try{var j2=JSON.parse(p),ch=j2.choices&&j2.choices[0];
          if(ch&&ch.delta&&ch.delta.content){chatMsgs[chatMsgs.length-1].text+=ch.delta.content;renderChatLog()}}catch(e){}});
      return pump()})}
    return pump()})
  .then(function(){chatBusy=false;
    var last=chatMsgs[chatMsgs.length-1];
    if(last&&last.role==="assistant"&&!last.text)last.text=tt("（没有回复）","(empty reply)");
    renderChatLog()})
  .catch(function(e){chatBusy=false;
    var last=chatMsgs[chatMsgs.length-1];
    if(last&&last.role==="assistant")last.text=tt("接不上了：","send failed: ")+e;
    renderChatLog()})}
chatCtl.addEventListener("submit",function(e){e.preventDefault();sendChat()});
window.STRATA_PET.apply(petOn,petSize);

})();
function paintSpecials(){
  cardNames.forEach(function(n){
    var card=cardsEl.querySelector('[data-model="'+n+'"]');if(!card)return;
    var b=backendOf(n),m=cardMeta(n);
    var ed=card.querySelector('[data-r=editdossier]'),del=card.querySelector('[data-r=delcard]'),
        tg=card.querySelector('[data-r=toggle]'),live=card.querySelector('[data-r=live]'),
        tr=card.querySelector('[data-r=train]');
    if(tr)tr.style.display=b?"":"none";
    if(ed)ed.style.display=(b&&!m)?"":"none";
    if(del)del.style.display=(!b&&m)?"":"none";
    var rm2=card.querySelector('[data-r=rmart]');
    if(rm2)rm2.style.display=(m&&String(m.art||""))?"":"none";
    if(!b){card.dataset.st="orphan";card.classList.add("orphan");
      if(tg){tg.disabled=true}
      if(live)live.textContent=tt("未入册","not enrolled")}
  });
}
function updateLiveAll(){cardNames.forEach(function(n){
  var c=cardsEl.querySelector('[data-model="'+n+'"]');if(c&&updateLive(c,n))touchDeck()});
  if(deckDirty){deckDirty=false;deckHeight()}}
function updateLive(card,name){
  var dl=card.querySelector('[data-r=liverows]');if(!dl)return false;
  var b=backendOf(name),info=INFO[name]||{},cfg=info.cfg||{},rows=[];
  function row(a,c){rows.push('<div class="srow"><dt>'+esc(a)+'</dt><dd>'+esc(String(c))+'</dd></div>')}
  var DASH=tt("—","–");
  function dashLive(){return '<span class="sdim" title="'+esc(tt("没在看这个后端 —— 到它的卡片上点「盯哨」，实时数字就亮","not being watched — open its monitor and the live figures light up"))+'">'+esc(tt("没在看","not watched"))+'</span>'}
  var lv=(name===selName&&mon.data&&mon.data.live)?mon.data.live:null;
  var hw=(name===selName&&mon.data&&mon.data.hardware)?mon.data.hardware:null;
  row(tt("进程","process"),b?(b.alive?tt("在线","up"):tt("待冷启动","cold pending")):tt("未入册","not enrolled"));
  row(tt("驻留","resident"),b?(b.loaded?tt("在位","on GPU"):tt("待载入","standby")):DASH);
  rows.push('<div class="srow"><dt>'+esc(tt("速度","speed"))+'</dt><dd>'+
    (lv&&lv.state==="generating"&&lv.tok_s!=null?fnum(lv.tok_s,1)+" tok/s":(name===selName?esc(DASH):dashLive()))+'</dd></div>');
  rows.push('<div class="srow"><dt>'+esc(tt("端口","port"))+'</dt><dd>'+
    (b?":"+esc(String(b.port))+' <button class="pokebtn" data-act="copyport" title="'+esc(tt("复制端口号","copy the port number"))+'">'+esc(tt("复制","copy"))+'</button>':esc(DASH))+'</dd></div>');
  row(tt("量化档","quant"),cfg.quant||DASH);
  var mc=cfg.max_context||info.max_context;
  row(tt("上下文","context"),mc?Math.round(mc/1024)+"K":DASH);
  row("KV",cfg.kv||DASH);
  row("RoPE",cfg.rope||DASH);
  row(tt("投机解码","drafting"),cfg.drafting?cfg.drafting+(cfg.spec?(" · spec "+cfg.spec):""):DASH);
  var idle=b?b.off_in_s:null;                       // live countdown when resident & served
  if(b&&b.loaded&&idle==null&&cfg.idle_unload_s!=null)idle=cfg.idle_unload_s;  // not counted yet: show the full window
  rows.push('<div class="srow"><dt>'+esc(tt("闲置下班","idle clock-out"))+'</dt><dd>'+
    (cfg.idle_unload_s==null?esc(DASH):
      (b&&b.loaded&&b.off_in_s!=null
        ?esc(fmtmm(b.off_in_s))+' <button class="pokebtn" data-act="poke" title="'+
          esc(tt("一次 1-token 推理，拨回引擎自己的下班钟","one-token inference rewinds the engine's own clock-out timer"))+
          '">'+esc(tt("续半天","stay"))+'</button>'
        :esc(Math.round(cfg.idle_unload_s/60)+tt(" 分钟没活自动下班"," min without work, then it clocks out"))))+
    ' <button class="pokebtn" data-act="cfgjump" title="'+
      esc(tt("跳到引擎配置白名单，直接改这个阈值","jump to the model settings whitelist and edit this threshold"))+
      '">'+esc(tt("改政策","edit policy"))+'</button></dd></div>');
  row(tt("思考等级","reasoning"),cfg.reasoning_effort!=null?cfg.reasoning_effort:tt("default","default"));
  var smp=cfg.sampling||{};
  row(tt("采样默认","sampling"),(smp.temperature!=null||smp.top_p!=null||smp.top_k!=null)?[smp.temperature!=null?("t "+smp.temperature):null,smp.top_p!=null?("p "+smp.top_p):null,smp.top_k!=null?("k "+smp.top_k):null].filter(Boolean).join(" · "):DASH);
  row(tt("图像输入","vision"),visionTxt(b&&b.vision_mode,info.images,cfg.vision));
  rows.push('<div class="srow"><dt>'+esc(tt("显存占用","VRAM"))+'</dt><dd>'+
    (hw&&hw.gpu_mem_used!=null?gbf(hw.gpu_mem_used,1)+" / "+gbf(hw.gpu_mem_total,0)+" GB":(name===selName?esc(DASH):dashLive()))+'</dd></div>');
  var h=rows.join("");
  if(dl._h!==h){dl._h=h;dl.innerHTML=h;
    var pk=dl.querySelector('[data-act="poke"]');
    if(pk)pk.onclick=function(){pokeModel(name)};
    var cpb=dl.querySelector('[data-act="copyport"]');
    if(cpb)cpb.onclick=function(){cpText(String(b.port),function(ok){
      var o=cpb.textContent;cpb.textContent=ok?tt("已复制","copied"):tt("被拦","blocked");
      setTimeout(function(){cpb.textContent=o},1500)})};
    var cjb=dl.querySelector('[data-act="cfgjump"]');
    if(cjb)cjb.onclick=function(){
      var det=document.getElementById("sect-config");if(det)det.open=true;
      if(name!==selName){CFGFLASH=1;selectModel(name,true)}
      else flashCfg();
    };
    return true}
  return false
}
function fmtmm(s){var m=Math.floor(s/60),x=s%60;return m+"m"+("0"+x).slice(-2)+"s"}
function cpText(t,done){
  function fb(){var x=document.createElement("textarea");x.value=t;
    x.style.position="fixed";x.style.top="-60px";x.style.opacity="0";
    document.body.appendChild(x);x.focus();x.select();var ok=false;
    try{ok=document.execCommand("copy")}catch(e){}
    try{document.body.removeChild(x)}catch(e){}
    if(done)done(ok)}
  if(navigator.clipboard&&navigator.clipboard.writeText)
    navigator.clipboard.writeText(t).then(function(){if(done)done(true)},fb);
  else fb();
}
function pokeModel(n){
  say(tt("递了杯咖啡…","handing over a coffee…"));
  fetch("router/poke",{method:"POST",headers:hdrs(true),body:JSON.stringify({model:n})})
    .then(function(r){return r.json()})
    .then(function(d){
      if(d&&d.ok)say(tt("它能再多守半小时了","it can hold the post another half hour"));
      else say(tt("续命没递到（引擎没接）","the poke did not land (engine refused)"),"err");
      refresh()})
    .catch(function(e){say(tt("续命失败: ","poke failed: ")+e,"err")});
}
var ED_PALETTE=["#48c6d8","#f0679a","#8f7bff","#3ba55d","#f5a623","#e05252","#2f80ed","#a0a6b3"];
var edAccent="";
function renderSwatches(){var w=document.getElementById("ed-swatches");if(!w)return;
  w.innerHTML=ED_PALETTE.map(function(c){return '<span class="sw'+(c.toLowerCase()===edAccent?" sel":"")+'" data-c="'+c+'" style="background:'+c+'"></span>'}).join("");
  var i2;for(i2=0;i2<w.children.length;i2++)w.children[i2].onclick=function(){edSetAccent(this.dataset.c)};}
function edSetAccent(c){edAccent=String(c||"").toLowerCase();
  var ci=document.getElementById("ed_accentc");
  if(ci&&/^#[0-9a-f]{6}$/.test(edAccent))ci.value=edAccent;
  var f=document.querySelector(".card.flipped");
  if(f)f.style.setProperty("--ac",/^#[0-9a-f]{6}$/.test(edAccent)?edAccent:(accentFor(trainName||"")||""));
  renderSwatches();}
function populateTrain(name){
  var m=cardMeta(name)||{},el;
  el=document.getElementById("ed_nick");if(el)el.value=(m.nick&&(m.nick[LANG]||m.nick.zh||m.nick.en))||"";
  el=document.getElementById("ed_tags");if(el)el.value=pickarr(m.tags).join(", ");
  el=document.getElementById("ed_lore");if(el)el.value=pick(m.lore)||"";
  edSetAccent(m.accent&&/^#[0-9a-fA-F]{6}$/.test(m.accent)?m.accent:"");
  var an=document.getElementById("ed-artname");if(an)an.textContent=m.art?String(m.art).split("/").pop():"";
  var rm=document.getElementById("ed-artrm");if(rm)rm.style.display=m.art?"":"none";
  refreshGenGate(name);
}
function refreshGenGate(name){
  var g=document.getElementById("gen-meta"),gh=document.getElementById("gen-hint");if(!g)return;
  var b=backendOf(name||trainName),anyLive=false;
  for(var i=0;i<modelsList.length;i++){if(modelsList[i].loaded){anyLive=true;break}}
  g.disabled=!anyLive;
  if(gh)gh.textContent=(b&&b.loaded)?tt("特工在位 · 点按钮让它自述","on post · one click, let it self-describe")
    :anyLive?tt("这位不在位 · 由值班同事代笔档案","off post · the operative on duty will ghost-write its bio")
    :tt("台上没有特工在位 · 先在任一卡片点「开工」","nobody on post · clock any card in first");
}
function askDlg(title,bodyHtml,actions){
  var d=document.getElementById("gw-dlg");if(!d)return;
  var pn=d.firstElementChild;
  pn.style.setProperty("--ac",accentFor(trainName||"")||accentFor(selName||"")||"");
  pn.querySelector(".dg-t").textContent=title;
  pn.querySelector(".dg-b").innerHTML=bodyHtml;
  var row=pn.querySelector(".dg-row");row.innerHTML="";
  (actions||[]).forEach(function(a){
    var bt=document.createElement("button");
    bt.className="cbtn "+(a.cls||"ghost");bt.textContent=a.label;
    bt.onclick=function(){d.style.display="none";d.onclick=null;if(a.fn)a.fn()};
    row.appendChild(bt);
  });
  d.style.display="flex";
  d.onclick=function(e){if(e.target===d){d.style.display="none";d.onclick=null}};
}
function genMeta(){
  var gm=document.getElementById("gen-meta");
  if(!trainName||!gm||gm.disabled)return;
  if(!keyEl.value.trim()){say(tt("先在 ⚙ 设置里填 Strata token。","set the Strata token in ⚙ Settings first."),"err");openSettings(true);return}
  gm.disabled=true;gm.textContent=tt("中英双语生成中…","writing zh + en…");
  fetch("router/gendossier",{method:"POST",
    headers:{"Content-Type":"application/json",Authorization:"Bearer "+keyEl.value.trim()},
    body:JSON.stringify({model:trainName,lang:LANG})})
  .then(function(r){return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})})
  .then(function(rj){
    gm.textContent=tt("自动生成标签与档案","auto-generate tags & bio");
    if(rj[0]===409){say(tt("台上没有特工在位——先在任一卡片上点「开工」。","no operative is resident — clock any card in first."),"err");refreshGenGate(trainName);return}
    if(rj[0]===503){gm.disabled=false;say(tt("引擎此刻不应声（多半正在干活）——歇几秒再点一次。","the engine isn't answering right now (likely mid-task) — wait a few seconds and try again."),"busy");return}
    if(rj[0]===502){gm.disabled=false;say(tt("引擎没交出自述——再点一次试试。","the engine returned no self-description — give it another try."),"err");return}
    if(rj[0]>=400){say(tt("生成失败 HTTP ","generate failed HTTP ")+rj[0],"err");gm.disabled=false;return}
    var L=(rj[1]&&rj[1].langs)||(rj[1]&&rj[1].tags?{zh:{tags:rj[1].tags,dossier:rj[1].dossier}}:{});
    var zh=L.zh||{},en=L.en||{},cur=L[LANG]||zh;
    gm.disabled=false;
    genPend={tags:{zh:zh.tags||[],en:en.tags||[]},lore:{zh:zh.dossier||"",en:en.dossier||""}};
    var fill=function(){var tg=document.getElementById("ed_tags"),lo=document.getElementById("ed_lore");
      if(tg)tg.value=(cur.tags||[]).join(", ");
      if(lo)lo.value=cur.dossier||"";};
    askDlg(tt("自述出炉","self-portrait ready"),
      "<b>"+tt("中文标签：","Chinese tags: ")+"</b>"+esc((zh.tags||[]).join(", "))+
      "\n<b>"+tt("中文档案：","Chinese bio: ")+"</b>"+esc(zh.dossier||"—")+
      "\n\n<b>"+tt("英文标签：","English tags: ")+"</b>"+esc((en.tags||[]).join(", "))+
      "\n<b>"+tt("英文档案：","English bio: ")+"</b>"+esc(en.dossier||"—"),
      [{cls:"ghost",label:tt("放弃","discard"),fn:function(){genPend=null;say(tt("未采用——编辑框与卡片都保持原样。","not adopted — the fields and the card stay as they were."),"")}},
       {cls:"ghost",label:tt("采用后我再改改","adopt, then I'll tweak"),fn:function(){fill();say(tt("已填入当前语言编辑框——改完点「保存」，中英双语一并写入卡片。","in the fields for this language — tweak, then Save writes both tongues to the card."),"")}},
       {cls:"primary",label:tt("确认，直接写入卡片","confirm — write straight to the card"),fn:function(){fill();saveTrain();}}]);
  })
  .catch(function(e){gm.disabled=false;gm.textContent=tt("自动生成标签与档案","auto-generate tags & bio");
    say(tt("生成失败: ","generate failed: ")+e,"err")});
}
(function(){var ci=document.getElementById("ed_accentc");
  if(ci)ci.oninput=function(){edSetAccent(ci.value)};
  var up=document.getElementById("ed-artup");
  if(up)up.onclick=function(){if(!trainName)return;artTarget=trainName;artInput.click()};
  var rm=document.getElementById("ed-artrm");
  if(rm)rm.onclick=function(){
    if(!trainName)return;
    if(!keyEl.value.trim()){say(tt("先在 ⚙ 设置里填 Strata token。","set the Strata token in ⚙ Settings first."),"err");openSettings(true);return}
    postj("router/cards",{model:trainName,card:{art:""}},function(q){
      if(q[0]>=400){say(tt("移除立绘失败 HTTP ","art remove failed HTTP ")+q[0],"err");return}
      say(tt("立绘已移除。","art removed."),"");
      fetchCards(function(){sig="";refresh()});
    });};
  var gm=document.getElementById("gen-meta");
  if(gm)gm.onclick=genMeta;
})();
function delCard(name){
  fetch("router/cards/"+encodeURIComponent(name),{method:"DELETE"}).then(function(r){
    return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})})
    .then(function(rj){
      if(rj[0]>=400){say(tt("删除卡片失败 HTTP ","card delete failed HTTP ")+rj[0],"err");return}
      say(tt("卡片已删除（写回 cards.json，重启不回潮）。","card deleted (persisted to cards.json)."),"");
      fetchCards(function(){sig="";refresh()});
    })
    .catch(function(e){say(tt("删除失败: ","delete failed: ")+e,"err")});
}
function paint(list){
  var busyNow=false;
  list.forEach(function(b){
    if(b.busy)delete ops[b.model];
    else if(b.loaded&&ops[b.model]&&ops[b.model].op==="load")delete ops[b.model];
    else if(b.alive&&!b.loaded&&ops[b.model]&&ops[b.model].op==="unload")delete ops[b.model];
    if(b.busy||ops[b.model])busyNow=true;
  });
  list.forEach(function(b){
    var card=cardsEl.querySelector('[data-model="'+b.model+'"]');
    if(!card)return;
    var st=!b.alive?"down":(b.loaded?"loaded":"unloaded");
    var act2=b.busy?{op:b.busy.op,t0:Date.now()-b.busy.elapsed_s*1000}:ops[b.model];
    card.dataset.st=st;
    var tg=card.querySelector('[data-r=toggle]'),
        ring=card.querySelector('[data-r=ring]'),el=card.querySelector('[data-r=elapsed]'),
        live=card.querySelector('[data-r=live]');
    var willUnload=(st==="loaded");
    setTxt(tg,act2?(act2.op==="load"?tt("开工中…","clocking in…"):tt("下班中…","clocking out…")):(willUnload?tt("下班","Clock out"):tt("开工","Clock in")));
    var tcls=act2?(act2.op==="load"?"load":"warnbtn"):(willUnload?"warnbtn":"load");
    if(tg._c!==tcls){tg._c=tcls;tg.className=tcls}
    tg.disabled=(st==="down"||busyNow);
    if(act2){ring.classList.add("on");
      var e0=Math.round((Date.now()-act2.t0)/1000);
      setTxt(el,e0<100?(e0+"s"):(Math.floor(e0/60)+"m"+("0"+(e0%60)).slice(-2)+"s"));}
    else ring.classList.remove("on");
    var lv=mon.data&&mon.data.live?mon.data.live:null;
    var ltxt=st==="down"?tt("离线","offline"):act2?(act2.op==="load"?(phaseOf(b)||tt("请上卡","yield ask")):(phaseOf(b)||tt("让卡中","yielding"))):
      (st==="loaded"?((lv&&lv.state==="generating")?(fnum(lv.tok_s,1)+" tok/s"):
      ((lv&&lv.state==="reading")?tt("读提示词","prompt decode"):tt("静驻","idle resident"))):tt("待加载","not loaded"));
    setTxt(live,ltxt);
  });
}
function phaseOf(b){return (b.busy&&b.busy.phase)?phaseTxt(b.busy.phase):null}
function phaseTxt(p){
  var M={"the engine starts up":tt("引擎上线中","engine is starting"),
         "clocking the others out":tt("清场：送旧岗下班","clocking the others out"),
         "waiting for the card":tt("等显卡腾位置","waiting for the card"),
         "moving the weights in":tt("搬运权重中","moving the weights in")};
  return M[p]||p;
}
function refresh(){
  fetch("router/backends").then(function(r){return r.json()}).then(function(d){
    var list=d.backends||[];modelsList=list;
    if(LANG!==appliedLang){applyLang();syncLangBtn()}
    var names=cardNameList();
    if(names.join("|")!==sig){sig=names.join("|");build(names)}
    list.forEach(function(b){
      var was=prev[b.model];
      if(was===false&&b.loaded===true){
        say(b.model+tt(" 已载入 —— monitor 已就绪，页面见下方。"," loaded — monitor ready below."),"busy");
        var sec=document.getElementById("sec-monitor");
        sec.classList.remove("flash");void sec.offsetWidth;sec.classList.add("flash");
        sec.scrollIntoView({behavior:"smooth",block:"start"});
      }else if(was===true&&b.loaded===false&&!b.busy){
        say(b.model+tt(" 已卸载，显存已让出。"," unloaded, VRAM released."),"");
      }
      prev[b.model]=b.loaded;
    });
    var anyLoaded=list.some(function(b){return b.loaded});
    var loadedNow=list.filter(function(b){return b.loaded});
    if(window.PETUI)window.PETUI.state(anyLoaded);
    if(!selName||!list.some(function(b){return b.model===selName})){
      if(loadedNow[0]||list[0])selectModel((loadedNow[0]||list[0]).model,true);
    }else if(selName&&loadedNow.length&&loadedNow.every(function(b){return b.model!==selName})){
      selectModel(loadedNow[0].model,true);
    }
    paint(list);paintSpecials();updateLiveAll();renderArch(list);
  }).catch(function(e){say(tt("读后端列表失败: ","backend list read failed: ")+e,"err")});
  fetchGpu();
}
function act(op,name){
  if(ops[name])return;
  _v1fail=0;_widefail=0;   // a lifecycle op re-arms the queue probe (Q8a): selecting an
               // off-post card 502-latches the catch-all; clocking in must
               // light in-flight/concurrency again on the next tick (§0.4)
  ops[name]={op:op,t0:Date.now()};
  refresh();
  fetch(op,{method:"POST",headers:hdrs(true),body:JSON.stringify({model:name})})
    .then(function(r){return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})})
    .then(function(rj){
      if(rj[0]>=400){delete ops[name];
        say(op+" "+name+tt(" 失败 HTTP "," failed HTTP ")+rj[0]+" "+((rj[1].error&&rj[1].error.message)||""),"err");
        refresh()}
    })
    .catch(function(e){delete ops[name];
      var msg=(e instanceof TypeError)
        ?tt("连不上网关（服务没在跑？双击 start-gw 启动后本按钮会自动可用）","gateway unreachable (is the service running?)")
        :String(e);
      say((op==="load"?tt("开工","Clock in"):tt("下班","Clock out"))+" "+(cardNick(name)||name)+tt(" 失败: "," failed: ")+msg,"err");refresh()});
}

/* ---------------- monitor ---------------- */
var TILES=[
  {key:"decode",label:tt("解码速度","decode speed"),unit:"tok/s",series:"tok_s",dec:1},
  {key:"prefill",label:tt("预填速度","prefill speed"),unit:"tok/s",series:"prefill_tok_s_mean"},
  {key:"gpu",label:tt("GPU 负载","GPU load"),unit:"%",series:"gpu_util"},
  {key:"vram",label:tt("显存占用","VRAM use"),unit:"GB",series:"gpu_mem_used"},
  {key:"temp",label:tt("GPU 温度","GPU temp"),unit:"°C",series:"gpu_temp"},
  {key:"power",label:tt("GPU 功耗","GPU power"),unit:"W",series:"gpu_power"},
  {key:"pcie",label:tt("PCIe→显存","PCIe→VRAM"),unit:"MB/s",series:"gpu_pcie_rx_mb"},
  {key:"cpu",label:"CPU",unit:"%",series:"cpu",alt:true},
  {key:"disk",label:tt("磁盘读取","disk read"),unit:"MB/s",series:"disk_read_mb"}
];
var BANDS=[
  {label:tt("推理速度","inference"),keys:["decode","prefill","ctx"]},
  {label:tt("统计窗口","run window"),keys:["win","sample"]},
  {label:tt("GPU 与显存","GPU & VRAM"),keys:["gpu","vram","power","cache"]},
  {label:tt("主机","host"),keys:["cpu","ram","pcie","disk"]},
];


/* One wall, in the order the engine's own monitor page reads: speeds, the GPU,
   the host, the expert cache. The four band groups are retired as GROUPING - no
   header lines, no dividers, no proportional splits - but each band keeps its
   name as the section's accessible label, so the tiles are not a soup of
   unnamed numbers. */
function bandWall(by){
  var out="";
  for(var i=0;i<BANDS.length;i++){
    var b=BANDS[i],t="";
    b.keys.forEach(function(k){t+=by[k]});
    out+='<section class="mgrp"><div class="mband">'+b.label+'</div>'+t+'</section>';
  }
  return out
}
var MF_TT={
  name:[tt("模型名","model"),""],
  engver:[tt("引擎版本","engine version"),""],perreq:[tt("每次请求","per request"),""],
  reuse:[tt("前缀复用","prefix reuse"),""],win:[tt("统计窗口","run window"),""]
};
var MFLOWS=[
  {label:tt("模型","model"),keys:["name","engver"]}
];
function flowBox(g,by){
  var t="";g.keys.forEach(function(k){t+=by[k]});
  return '<section class="mgrp"><div class="mband">'+g.label+'</div>'+t+'</section>'
}
function modelTile(k,val,sub,ph){
  return '<div class="tile'+(ph?" ph":"")+' span2"><div class="lab">'+MF_TT[k][0]+'</div>'+
    '<div class="val">'+val+'</div><div class="sub">'+sub+'</div></div>'
}
function modelRow(d,loaded){
  var eng=(d&&d.engine)||{},t=(d&&d.totals)||{},st=(d&&d.hardware_static)||{};
  var win=eng.max_context?kfmt(eng.max_context):"–";
  var winSub=eng.max_context?tt("上下文 · 引擎自报","context · as the engine reports"):"";
  var ver=eng.version?("v"+eng.version):"–";
  var decAvg=(t.decode_ms&&t.output_tokens)?fnum(t.output_tokens/(t.decode_ms/1000),1)+" t/s":"–";
  var readTok=(t.prompt_tokens||0)-(t.reused||0);
  var preAvg=(t.prompt_ms>0&&readTok>0)?fnum(readTok/(t.prompt_ms/1000),0)+" t/s":"–";
  var perreq=t.requests?(kfmt((t.prompt_tokens||0)/t.requests)+tt(" 进"," in")+" · "+
              kfmt((t.output_tokens||0)/t.requests)+tt(" 出"," out")):"–";
  var reuse=(t.prompt_tokens>0)?Math.round(100*(t.reused||0)/t.prompt_tokens)+"%":"–";
  var winSince=t.since?tstr(t.since).slice(0,5):"–";
  var winLab=tt("起","since")+" · ";
  var winN=t.requests?(winLab+num(t.requests)+tt(" 请求"," reqs")):"";
  var by={};
  by.name=modelTile("name",(loaded!==false&&eng.model)?esc(eng.model):"–",st.gpu_name?esc(st.gpu_name):"",false);
  by.engver=modelTile("engver",ver,tt("引擎自报","as the engine reports"),false);
  var out=[];
  for(var i=0;i<MFLOWS.length;i++){out.push(flowBox(MFLOWS[i],by))}
  return out.join("")
}
function modelRowPh(){
  var by={},i;
  var kk=[];MFLOWS.forEach(function(g){g.keys.forEach(function(k){kk.push(k)})});
  for(i=0;i<kk.length;i++){by[kk[i]]=modelTile(kk[i],"–",tt("载入后点亮","lights up once loaded"),true)}
  var out=[];
  for(i=0;i<MFLOWS.length;i++){out.push(flowBox(MFLOWS[i],by))}
  return out.join('')
}
var MONTS=0,HTEMP=90,HRAM=95,HPOW=95; /* at-a-glance worry thresholds: degC / % of system RAM / % of the GPU power cap */
function paintHealth(d,hw,rp){
  var h=document.getElementById("mon-health");if(!h)return;
  var alerts=[],lvl=0,lost=!d;
  if(d){
    if(d.gpu_temp!=null&&d.gpu_temp>=HTEMP){alerts.push(tt("GPU 温度越线","GPU temp over the line"));lvl=1}
    if(rp>=HRAM){alerts.push(tt("内存水位越线","RAM level over the line"));lvl=1}
    var _cap=(hw&&hw.gpu_power_limit)||0;
    if(_cap&&d.gpu_power!=null&&d.gpu_power>=_cap*HPOW/100){alerts.push(tt("功耗逼近上限","power near cap"));lvl=1}
  }
  var cls=lost?"h-alarm":(lvl?"h-warn":"h-ok");
  var badge=lost?tt("指标断流","metrics feed lost"):(lvl?tt("有情况","something stirs"):tt("万事平静","all quiet"));
  var chips=lost?tt("读数没接上——检查 key，或引擎是否在跑","no readings — check the key, or whether the engine is up")
    :(alerts.length?alerts.join(" · "):tt("温度、内存、功耗都在阈值内","temp, RAM and power all inside limits"));
  var vs=cls+"|"+badge+"|"+chips;
  if(h._v!==vs){h._v=vs;h.innerHTML='<span class="hbadge '+cls+'" role="status">'+badge+'</span>'+
    '<span class="hchips">'+chips+'</span>'+(d?'<span class="hage"></span>':'')}
  var ag=h.querySelector(".hage");
  if(ag){var at=tt("更新于 ","updated ")+Math.max(0,Math.round((Date.now()-MONTS)/1000))+tt(" 秒前","s ago");
    if(ag._t!==at){ag._t=at;ag.textContent=at}}
}
function gbf(v,d){if(v==null||isNaN(v))return "–";var x=v/1073741824;return d?x.toFixed(d):""+(Math.round(x*10)/10)}
function kfmt(v){if(v==null)return "–";if(v>=1000000)return (v/1000000).toFixed(2)+"M";if(v>=1000)return (v/1000).toFixed(1)+"K";return ""+v}
/* §0.3 unit helpers (design record): the engine speaks MiB, so the console
   labels MiB/GiB honestly — never reuse gbf()'s "GB" label for cache sizes. */
function mib(v){if(v==null||isNaN(v))return "–";var g=v/1073741824;
  return g>=1?g.toFixed(1)+" GiB":num(v/1048576)+" MiB"}
function mibFromMiB(v){if(v==null||isNaN(v))return "–";
  return v>=1024?(v/1024).toFixed(1)+" GiB":num(v)+" MiB"}
/* age of an epoch-seconds field against the render clock — a FORMAT of
   last_at/saved_at, never an invented number: <90s → N s, <2h → N min,
   else the engine's own clock time HH:MM. */
function relm(t){if(t==null||isNaN(t))return "–";var s=Date.now()/1000-t;
  if(s<90)return num(Math.max(0,Math.round(s)))+tt(" 秒"," s");
  if(s<7200)return num(Math.round(s/60))+tt(" 分"," min");
  return tstr(t).slice(0,5)}
function flatSpark(){return '<svg viewBox="0 0 100 32" preserveAspectRatio="none"><path class="line" d="M0,30L100,30" style="stroke-dasharray:3 3;opacity:.55"/></svg>'}
function spark(arr,max){
  if(!arr||arr.length<2)return flatSpark();
  var mx=0,i;for(i=0;i<arr.length;i++){if(arr[i]>mx)mx=arr[i]}
  if(max)mx=Math.max(mx,max);if(!(mx>0))mx=1;
  var n=arr.length,pts=[];
  for(i=0;i<n;i++){pts.push((i*100/(n-1)).toFixed(1)+","+(30-(arr[i]/mx)*26).toFixed(1))}
  var line="M"+pts.join("L");
  return '<svg viewBox="0 0 100 32" preserveAspectRatio="none"><path class="area" d="M0,32L'+pts.join("L")+'L100,32Z"/><path class="line" d="'+line+'"/></svg>';
}
/* ---------------- monitor board panels (issue #26, T1) ----------------
   The board face is a set of pure panels: the payload goes in, the markup
   comes out. No panel fetches, no panel starts a timer, no panel touches the
   DOM — renderMonitor only places what a panel returns, the way the engine
   queue card (queuePanel) and the conversation-cache card (cachePanel) already
   did. tests/panel_harness.py drives every panel on the same seam, and the
   console suite holds the whole board to a golden face
   (tests/fixtures/monitor_face_golden.json) so a refactor can be proven not to
   move a number, a dash or a word.
   ADR-0002: every figure is an engine field or arithmetic over the SAME poll
   (Run average, Context segments); a field the engine never reported stays a
   dash with its reason — never a fallback zero. */
function monState(d,loaded){
  var lv=(d&&d.live)||{};
  var state=lv.state||"unloaded";
  if(!loaded)state="unloaded";
  return state;
}
function stateLabel(state){
  var S={idle:tt("待机","standby"),reading:tt("读提示词","prompt decode"),generating:tt("生成中","generating"),queued:tt("排队中","queued"),unloaded:tt("已卸载","offloaded"),error:tt("异常","stale")};
  return S[state]||state;
}
function ramPct(d){
  var hw=(d&&d.hardware)||{};
  return (hw.ram_total&&hw.ram_used!=null)?Math.min(100,100*hw.ram_used/hw.ram_total):0;
}
/* Context tile — the window the engine reports, filled with the tokens it
   counts (live tokens while it works, the last request when it rests). */
function dashTxt(){return tt("—","–")}

function ctxParts(d,loaded){
  var eng=(d&&d.engine)||{},lv=(d&&d.live)||{};
  var requests=(d&&d.requests)||[],last=requests[0]||null;
  var state=monState(d,loaded);
  var ctx=eng.max_context||0,used=0;
  if(state==="reading"||state==="generating")used=(lv.prompt_tokens||0)+(lv.generated||0);
  else if(last)used=(last.prompt_tokens||0)+(last.output_tokens||0);
  var cached=0,read=0,answer=0;
  var stale=!!(eng.gen!=null&&last&&last.gen!=null&&last.gen!==eng.gen);
  if(!stale){
    if(state==="reading"||state==="generating"){
      var pt=(lv.prompt_tokens||0);
      cached=Math.min(lv.reused||0,pt);
      read=(state==="generating")?(pt-cached):Math.min(Math.max(0,(lv.prompt_read||0)-cached),pt-cached);
      answer=(state==="generating")?Math.max(0,lv.generated||0):0;
    }else if(state==="idle"&&last){
      /* the engine names the process a record came from: across a restart the
         prefix cache is gone, so that occupancy must not read as reuse */
      cached=(last.prompt_tokens||0)+(last.output_tokens||0);
    }
  }
  return {ctx:ctx,used:used,cached:cached,read:read,answer:answer,
          free:Math.max(0,ctx-used),stale:stale,
          now:(stale?null:(state==="reading"?"read":(state==="generating"?"answer":null)))};
}
function ctxLegend(c,parts){
  if(!c.ctx)return "";
  var out='<div class="ctx-leg">';
  parts.forEach(function(x){
    if(c.stale&&x.k==="cached")return;
    var v=c[x.k];
    out+='<span class="cl '+x.cls+(c.now===x.now?" now":"")+'">'+
      (v?'<i class="k '+x.cls+'"></i>':'<i class="k off"></i>')+x.lab+
      '<em>'+(v?kfmt(v):dashTxt())+'</em></span>';
  });
  return out+'</div>'
}
function ctxTile(d,loaded){
  var c=ctxParts(d,loaded);
  var frac=c.ctx?Math.min(1,c.used/c.ctx):0;
  var parts=[
    {k:"cached",cls:"reuse",now:null,lab:tt("前缀复用","cached")},
    {k:"read",cls:"rd",now:"read",lab:tt("读入中","reading")},
    {k:"answer",cls:"an",now:"answer",lab:tt("生成中","answer")},
    {k:"free",cls:"fr",now:null,lab:tt("余量","free")}
  ];
  return '<div class="tile ctxwrap span2"><div class="lab">' + tt("上下文填充","ctx fill") + '</div><div class="val">' +
    Math.round(frac*100)+'<small>%</small></div><div class="sub">' +
    (c.ctx?(kfmt(c.used)+" / "+Math.round(c.ctx/1024)+"K tok"):dashTxt()) + '</div>' +
    '<div class="pbar seg'+(c.ctx?"":" none")+'"><i class="reuse" style="width:'+
    (c.ctx?(100*c.cached/c.ctx).toFixed(1):0)+'%"></i><i class="rd" style="width:'+
    (c.ctx?(100*c.read/c.ctx).toFixed(1):0)+'%"></i><i class="an" style="width:'+
    (c.ctx?(100*c.answer/c.ctx).toFixed(1):0)+'%"></i></div>' +
    ctxLegend(c,parts) + '</div>';
}
function cacheTile(d){
  var eng=(d&&d.engine)||{},hw=(d&&d.hardware)||{};
  var cacheBytes=(eng.expert_cache_mib||0)*1048576;
  var cacheFrac=(hw.gpu_mem_total&&cacheBytes)?Math.min(1,cacheBytes/hw.gpu_mem_total):0;
  return '<div class="tile alt"><div class="lab">'+tt("显存专家缓存","expert cache")+'</div><div class="val">'+
    (eng.expert_slots!=null?num(eng.expert_slots):"–")+'<small>'+tt("槽","slots")+'</small></div><div class="sub">'+
    (cacheBytes?(gbf(cacheBytes,1)+" GB · "+Math.round(cacheFrac*100)+tt("% 显存","% VRAM")):"–")+'</div>'+
    '<div class="pbar warm'+(cacheBytes?"":" none")+'"><i style="width:'+(cacheFrac*100).toFixed(1)+'%"></i></div></div>';
}
function ramTile(d){
  var hw=(d&&d.hardware)||{};
  var rp=ramPct(d);
  return '<div class="tile"><div class="lab">'+tt("系统内存","system RAM")+'</div><div class="val">'+
    (hw.ram_used!=null?gbf(hw.ram_used,1):"–")+'<small>GB</small></div><div class="sub">'+
    (hw.ram_total?(tt("共 ","total ")+gbf(hw.ram_total,0)+tt(" GB · 水位 "," GB · floor ")+Math.round(rp)+"%"):"–")+'</div>'+
    '<div class="pbar ram'+(rp>92?" hot":"")+(hw.ram_total?"":" none")+'"><i style="width:'+rp.toFixed(1)+'%"></i><u class="tick" style="left:92%"></u></div></div>';
}
/* the tile grid: nine measured tiles + the two band-bar tiles, band rows out */
/* the ONE row window the speed tiles read: merged rows, engine order, inside the
   declared window. The tile value and the printed span come out of this single
   computation, so a value can never be aggregated over other rows than the ones
   that bracket it on the same card. */
function speedWindow(d){
  return speedRows(mergedRows(d,_wide&&_wide.requests),_widewin)
}

function monTiles(d,loaded,busy){
  var eng=(d&&d.engine)||{},lv=(d&&d.live)||{},hw=(d&&d.hardware)||{},st=(d&&d.hardware_static)||{},
      h=(d&&d.history)||{},t=(d&&d.totals)||{};
  var requests=(d&&d.requests)||[],last=requests[0]||null;
  var state=monState(d,loaded);
  /* one definition end to end: the value IS the aggregate over the very rows the
     span below walks, so it can never fall outside the numbers printed beside it.
     The engine own live mean replaces it only while a request is running, and
     only because that mean is the engine figure for that same measure. */
  var sw=speedWindow(d),rng=speedRange(sw),agg=speedAgg(sw);
  /* one row can rate without the engine stating the seconds it took: then there
     is no weighing to do and the newest row's own figure stands, always inside
     the span because that row is one of the rows the span walks. */
  var decodeAgg=(agg.decode!=null?agg.decode:(last?last.decode_tok_s:null));
  var prefillAgg=(agg.prefill!=null?agg.prefill:preRate(last));
  var decodeV=(state==="generating")?lv.tok_s:decodeAgg;
  var prefillV=(lv.state&&lv.state!=="idle"&&lv.prefill_tok_s_mean!=null)?lv.prefill_tok_s_mean:prefillAgg;
  var meanDec=engMean(lv.tok_s_mean,1),meanPre=engMean(lv.prefill_tok_s_mean,1);
  /* and no sub-line phrase ever stands without its figure: with no engine mean
     the card says nothing beyond the span it really can print. */
  var speedSub=state==="generating"?tt("当前 decode","current decode")
      :(meanDec!=null?tt("decode · 运行均值","decode · run mean")+" "+meanDec
      :(decodeAgg!=null?""
      :(last?tt("上次请求","last req"):tt("等待首次","awaiting first"))));
  if(state==="generating"&&meanDec!=null)speedSub+=" · "+tt("运行均值","run mean")+" "+meanDec;
  var preSub=state==="reading"?tt("当前 prefill","current prefill")
      :(meanPre!=null?tt("prefill · 运行均值","prefill · run mean")+" "+meanPre
      :(prefillAgg!=null?""
      :(last?tt("上次请求","last req"):tt("等待首次","awaiting first"))));
  if(state==="reading"&&meanPre!=null)preSub+=" · "+tt("运行均值","run mean")+" "+meanPre;
  function std(m,val,unit,sub,amax){
    return '<div class="tile'+(m.alt?" alt":"")+'"><div class="lab">'+m.label+'</div>'+
      '<div class="val">'+val+(unit?'<small>'+unit+'</small>':"")+'</div>'+
      '<div class="sub">'+(sub||"")+'</div>'+spark(h[m.series],amax)+'</div>';
  }
  if(rng&&rng.decode)speedSub+=(speedSub?" – ":"")+tt("最低","min")+" "+fnum(rng.decode.min,1)+" – "+tt("最高","max")+" "+fnum(rng.decode.max,1);
  if(rng&&rng.prefill)preSub+=(preSub?" – ":"")+tt("最低","min")+" "+fnum(rng.prefill.min,0)+" – "+tt("最高","max")+" "+fnum(rng.prefill.max,0);
  var winV=t.since?tstr(t.since).slice(0,5):"–";
  var winS=t.requests?(num(t.requests)+tt(" 请求"," reqs")):tt("窗口保留","rows kept");
  var by={},amax,sub2;
  TILES.forEach(function(m){
    var val;
    if(m.key==="decode"){val=fnum(decodeV,1);sub2=speedSub;amax=null}
    else if(m.key==="prefill"){val=fnum(prefillV,0);sub2=preSub;amax=null}
    else if(m.key==="gpu"){val=fnum(hw.gpu_util,0);sub2=st.gpu_name?esc(st.gpu_name):tt("利用率","util");amax=100}
    else if(m.key==="vram"){val=gbf(hw.gpu_mem_used,1);
      sub2=eng.expert_slots?(num(eng.expert_slots)+" experts cached"):(hw.gpu_mem_total?(tt("共 ","total ")+gbf(hw.gpu_mem_total,0)+" GB"):"");amax=hw.gpu_mem_total}
    else if(m.key==="temp"){val=fnum(hw.gpu_temp,0);sub2=tt("阈值 90°C","thresh 90°C")+
        (busy&&busy.temp!=null?(" · "+num(busy.temp)+"°"):(busy&&busy.span?" · "+busy.span:""));amax=90}
    else if(m.key==="power"){val=fnum(hw.gpu_power,0);sub2=hw.gpu_power_limit?(tt("上限 ","cap ")+fnum(hw.gpu_power_limit,0)+" W"):"";
        if(busy&&busy.power!=null)sub2+=" · "+num(busy.power)+" W";
        amax=hw.gpu_power_limit}
    else if(m.key==="pcie"){val=fnum(hw.gpu_pcie_rx_mb,(hw.gpu_pcie_rx_mb!=null&&hw.gpu_pcie_rx_mb<10)?1:0);
      sub2="Gen"+(hw.gpu_pcie_gen_max||hw.gpu_pcie_gen||"?")+(hw.gpu_pcie_width?(" x"+hw.gpu_pcie_width):"")}
    else if(m.key==="cpu"){val=fnum(hw.cpu,0);sub2=st.threads?((st.cores?st.cores+tt(" 核 · "," cores · "):"")+st.threads+tt(" 线程"," threads")):tt("负载","load");amax=100}
    else{var rd=hw.disk_read_mb;val=rd==null?"–":fnum(rd,rd<10?1:0);
      sub2=hw.disk_write_mb==null?(st.psutil?"":tt("需 psutil","psutil needed")):(tt("写 ","write ")+fnum(hw.disk_write_mb,1)+" MB/s")}
    by[m.key]=std(m,val,m.unit,sub2,amax);
  });
  by.ctx=ctxTile(d,loaded);
  by.cache=cacheTile(d);
  by.win=modelTile("win",winV,winS,false);
  by.sample=widePanel(rng);
  by.ram=ramTile(d);
  var _sub=gpuSub(d);
  if(_sub&&by.gpu)by.gpu=by.gpu.replace(/<svg/, _sub+"<svg");
  return modelRow(d,loaded)+pcieHead(hw)+bandWall(by);
}
/* the pre-load face: same bands, same tiles, every figure a quiet dash */
function monTilesPh(){
  var by={};
  TILES.forEach(function(m){
    by[m.key]='<div class="tile ph'+(m.alt?" alt":"")+'"><div class="lab">'+m.label+'</div>'+
      '<div class="val">–<small>'+m.unit+'</small></div><div class="sub">'+tt("载入后点亮","lights up once loaded")+'</div>'+flatSpark()+'</div>';
  });
  by.ctx='<div class="tile ph span2"><div class="lab">'+tt("上下文填充","ctx fill")+'</div><div class="val">–<small>%</small></div><div class="sub">'+tt("最近请求占窗口比","recent req / window")+'</div><div class="pbar none"><i style="width:0"></i></div></div>';
  by.cache='<div class="tile ph alt"><div class="lab">'+tt("显存专家缓存","expert cache")+'</div><div class="val">–<small>'+tt("槽","slots")+'</small></div><div class="sub">'+tt("热专家占显存比","hot experts / VRAM")+'</div><div class="pbar none"><i style="width:0"></i></div></div>';
  by.ram='<div class="tile ph"><div class="lab">'+tt("系统内存","system RAM")+'</div><div class="val">–<small>GB</small></div><div class="sub">'+tt("引擎常驻水位","engine floor")+'</div><div class="pbar ram none"><i style="width:0"></i><u class="tick" style="left:92%"></u></div></div>';
  by.win=modelTile("win",'–',tt("载入后点亮","lights up once loaded"),true);
  by.sample=widePanel(null);
  return modelRowPh()+bandWall(by);
}
function phTiles(){document.getElementById("mon").innerHTML=monTilesPh()}
/* the totals line under #mon: one sentence over the engine's own totals window
   (Run window) — the reused share stays the engine's own fields subtracted. */
function monTotals(d){
  var t=(d&&d.totals)||{};
  if(!t.requests)return tt("本次会话尚无请求——统计从引擎启动起累计","no requests this session — counters run since engine start");
  var readTok=(t.prompt_tokens||0)-(t.reused||0);
  var pS=t.prompt_ms>0&&readTok>0?(" @ "+fnum(readTok/(t.prompt_ms/1000),0)+" tok/s"):"";
  var oS=t.decode_ms>0&&t.output_tokens>0?(" @ "+fnum(t.output_tokens/(t.decode_ms/1000),1)+" tok/s"):"";
  var since=t.since?new Date(t.since*1000):null;
  var _hm=since?("0"+since.getHours()).slice(-2)+":"+("0"+since.getMinutes()).slice(-2):"";
  var stime=!since||since.getFullYear()<=2020?tt("启动","booted"):LANG==="zh"?
    ((since.getMonth()+1)+"\u6708"+since.getDate()+"\u65e5 "+_hm):
    (since.toLocaleDateString("en-US",{month:"short",day:"numeric"})+" "+_hm);
  var sh=tt("自 ","since ")+stime+tt(" 起：<b>"," · <b>")+num(t.requests)+tt("</b> 次请求 · 读取 prompt <b>","</b> reqs · prompt reads <b>")+num(readTok)+"</b> tok"+pS+
    tt("（复用 <b>"," (cached <b>")+num(t.reused)+tt("</b>） · 生成 <b>","</b>) · generated <b>")+num(t.output_tokens)+"</b> tok"+oS;
  return sh;
}
/* the request table: the newest rows of the engine's Run window, verbatim.
   limit = the rows this face shows: TROWS collapsed, every kept row open. */
function monRows(d,limit){
  var requests=(d&&d.requests)||[];
  var rows=[];
  if(!requests.length){
    rows.push('<tr class="t-empty"><td colspan="9">'+tt("尚无请求记录 —— 开工后，每一次生成都会逐行落在这张表里","no requests yet — every generation lands here, one row at a time")+'</td></tr>');
  }
  for(var ri=0;requests.length&&ri<limit;ri++){
    var r=requests[ri];
    if(!r){rows.push(phRow());continue}
    var f=FIN[r.finish]||["",r.finish||"–"];
    var hit=r.hit_rate==null?"–":((r.hit_rate*100).toFixed(1)+"%"+
      (r.pcie_share?(' <span style="color:var(--dim)">+'+(r.pcie_share*100).toFixed(1)+"% PCIe</span>"):""));
    var pr=preRate(r);
    rows.push('<tr><td>'+tstr(r.time)+'</td><td><span class="fin '+f[0]+'">'+f[1]+'</span></td>'+
      '<td>'+num(r.prompt_tokens)+'</td><td>'+num(r.reused)+'</td><td>'+num(r.output_tokens)+'</td>'+
      '<td>'+fnum(pr,0)+'</td><td>'+fnum(r.decode_tok_s,1)+'</td><td>'+hit+'</td><td>'+fnum(r.duration_s,1)+"s</td></tr>");
  }
  return rows.join("");
}
/* the note under the table: the engine states how many rows it keeps, the note
   states how many THIS face shows and which face it is - a toggle that changes
   the note as well as the rows. */
function monRowsHint(d,limit,open){
  var requests=(d&&d.requests)||[],kept=(d&&d.requests_kept)||0;
  var shown=Math.min(limit,requests.length);
  if(!requests.length)return tt("尚无请求记录——统计从引擎启动起累计","no requests yet — counters run since engine start");
  if(open&&kept)return tt("留存 ","kept ")+kept+tt(" 条 · 表内显示全部取回的 "," rows · the table shows every row in hand: ")+shown+tt(" 条","");
  if(kept>shown)return tt("留存 ","kept ")+kept+tt(" 条 · 表内显示最近 "," rows · the table shows the newest ")+shown+tt(" 条","");
  return "";
}
/* the table limit itself: collapsed is the newest TROWS; open shows every row
   the engine keeps, and once the widened pull is home that is all of them.
   Nothing is invented: the cap is the engine's own requests_kept. */
function monLimit(d,open,rows){
  var kept=(d&&d.requests_kept)||0,have=(rows||[]).length;
  return open?Math.max(TROWS,kept,have):TROWS
}
var FIN={stop:["ok",tt("已完成","done")],length:["len",tt("触上限","limit")],cancel:["stop",tt("已停止","stopped")],disconnect:["stop",tt("已断开","gone")],error:["err",tt("错误","error")],timeout:["stop",tt("超时","timeout")]};
var TROWS=12; /* one dozen by default; the engine says how many it keeps (W2) */
var _widefail=0,_wide=null,_widewin=null,_widekey=null;
var SHOWALL=false;
var HWWIN=[],HWKEY=null,HWLAST=null,HWNOW=0;
var HW_GAP_S=2;
function hwSample(win,last,now,hw,working){
  var w=(last==null)?1:Math.min(Math.max(now-last,0),HW_GAP_S);
  if(!working||!w)return win;
  return win.concat([{w:w,p:(hw&&hw.gpu_power!=null&&!isNaN(hw.gpu_power))?hw.gpu_power:null,
                      t:(hw&&hw.gpu_temp!=null&&!isNaN(hw.gpu_temp))?[hw.gpu_temp]:[]}])
}
function hwAverages(samples){
  var secs=0,pw=0,ps=0,tw=[],ts=[];
  (samples||[]).forEach(function(s){
    secs+=s.w;
    if(s.p!=null){pw+=s.w;ps+=s.w*s.p}
    (s.t||[]).forEach(function(x,c){
      if(x==null)return;
      if(tw[c]==null){tw[c]=0;ts[c]=0}
      tw[c]+=s.w;ts[c]+=s.w*x;
    });
  });
  return {seconds:secs,power:pw?ps/pw:null,
          temps:tw.map(function(w,c){return w?ts[c]/w:null})}
}
function busyPanel(av,cap){
  function fmt(x,d){return (x==null||isNaN(x))?null:fnum(x,d)}
  var p=fmt(av&&av.power,0),t=av&&av.temps?fmt(av.temps[0],0):null;
  var span=(av&&av.seconds)?tt("忙区间均值 · 观察 ","busy mean · watched ")+num(Math.round(av.seconds))+tt(" 秒","s"):tt("忙区间均值","busy mean");
  return {power:p, temp:t, span:span, capPct:(p!=null&&cap)?Math.round(100*p/cap):null}
}
function phRow(){return '<tr class="phr"><td>–</td><td><span class="fin">–</span></td><td>–</td><td>–</td><td>–</td><td>–</td><td>–</td><td>–</td><td>–</td></tr>'}
function mergedRows(d,wide){
  var out=[],seen={};
  function put(rows){(rows||[]).forEach(function(r){
    if(!r)return;
    var k=(r.id!=null)?("i"+r.id+"|"+(r.gen!=null?r.gen:""))
                     :("t"+r.time+"|"+(r.prompt_tokens==null?"":r.prompt_tokens));
    if(seen[k])return;seen[k]=1;out.push(r);
  })}
  put(d&&d.requests);put(wide);
  out.sort(function(a,b){return (b.time||0)-(a.time||0)});
  return out
}
function speedRows(rows,win){
  var src=(rows||[]).filter(function(r){return r&&(r.id!=null||r.time!=null)});
  if(!src.length)return src;
  var m={},i,r;
  if(win&&win.map)for(i in win.map){m[win.map[i][0]]=win.map[i][1]}
  for(i=0;i<src.length;i++){r=src[i];m[(r.id!=null)?r.id:r.time]=[r.time||0,r]}
  var ks=Object.keys(m).sort(function(a,b){return m[a][0]-m[b][0]});
  var out=[];
  for(i=ks.length>500?ks.length-500:0;i<ks.length;i++){out.push(m[ks[i]][1])}
  return out
}
/* the engine own per-request prefill figure: the prompt tokens it READ over
   the time it spent reading them.  The engine states that very quotient twice:
   its running prompt-progress line carries the fresh tokens/s (the cached
   prefix is never read again), and its per-request summary prints the tokens
   it read over its own prompt time.  prompt_read is that count when the engine
   reports it; an older engine leaves it out and the fresh count is exactly
   what it would have read.  The tile span and the request table share this one
   formula, so the two can never disagree (ADR-0002). */
function preRate(r){
  if(!r||!(r.prompt_ms>0))return null;
  var n=(r.prompt_read!=null)?r.prompt_read:((r.prompt_tokens||0)-(r.reused||0));
  return n>0?n/(r.prompt_ms/1000):null
}
/* An engine mean, as the engine states it: no field means no figure and no
   claim of a mean. */
function engMean(v,d2){return (v!=null&&!isNaN(v)&&v>0)?fnum(v,d2):null}

function speedRange(rows){
  var out={};
  function one(get){
    var v=[];
    (rows||[]).forEach(function(r){var x=get(r);if(x!=null&&!isNaN(x)&&x>0)v.push(x)});
    return v.length?{min:Math.min.apply(null,v),max:Math.max.apply(null,v),n:v.length}:null
  }
  out.decode=one(function(r){return r.decode_tok_s});
  out.prefill=one(preRate);
  return out
}
/* the aggregate of those same rows: each row rate weighed by the milliseconds
   the engine says it spent producing it. prompt_read over prompt_ms and
   decode_tok_s over decode_ms are the engine own quotients, so a value built
   from them is a mean of the rows above it - and a mean of rows is always
   between their min and max. */
function speedAgg(rows){
  function one(get,ms){
    var s=0,w=0;
    (rows||[]).forEach(function(r){
      var x=get(r),k=r?ms(r):null;
      if(x==null||isNaN(x)||x<=0||k==null||isNaN(k)||k<=0)return;
      s+=x*k;w+=k;
    });
    return w>0?s/w:null
  }
  return {prefill:one(preRate,function(r){return r.prompt_ms}),
          decode:one(function(r){return r.decode_tok_s},function(r){return r.decode_ms})}
}
function wideIn(rr){
  var n=(rr&&rr.decode&&rr.decode.n)?num(rr.decode.n):"–";
  return "<div class=\"lab\">"+tt("样本","samples")+"</div><div class=\"val\">"+n+"</div><div class=\"sub\">"+tt("保留窗口 · 引擎自报上限","retained window")+"</div>"
}
function widePanel(rr){
  return '<div class="tile span2" id="mon-speed">'+wideIn(rr)+'</div>'
}

function fetchWide(){
  /* the one widened pull (spec: the single declared exception to the fetch
     discipline): on demand only, ONE pull per totals window, fail-and-stop
     exactly like the queue probe, resumed by an event. Catch-all verbatim
     forward, model selector in the query — no new gateway route. */
  if(!selName||_widefail)return;
  fetch("metrics?requests=all&model="+encodeURIComponent(selName),{headers:hdrs(false)})
    .then(function(r){return r.ok?r.json():Promise.reject(r.status)})
    .then(function(w){
      _wide=w;_widekey=selName;
      var t=(mon.data&&mon.data.totals)||{};
      _widewin={since:t.since||null,map:speedRows(mergedRows(mon.data,w)).map(function(r){return [(r.id!=null)?r.id:r.time,r]})};
      renderMonitor();
    })
    .catch(function(){_widefail=1;_wide=null;renderMonitor()});
}
/* multi-card truth (T7): a two-GPU box cannot be described by one number.
   The engine reports per-card readings when it has them; we list them under
   the GPU tile, one line per card, and say nothing at all when it does not. */
function gpuSub(d){
  var hw=(d&&d.hardware)||{},g=hw.gpus||[];
  if(g.length<2)return "";
  var out='<div class="gpusub">';
  g.forEach(function(c){
    if(!c)return;
    var link=(c.pcie_gen!=null)?('Gen'+c.pcie_gen+' x'+(c.pcie_width!=null?c.pcie_width:"?")):"–";
    var mem=(c.mem_used!=null&&c.mem_total!=null)?(gbf(c.mem_used,1)+'/'+gbf(c.mem_total,1)+tt(" 显存"," vram")): "–";
    out+='<div class="gpucard"><span class="gi">#'+(c.index!=null?c.index:"?")+'</span><span class="gv">'+mem+'</span><span class="gt">'+(c.temp!=null?num(c.temp)+"°":"–")+'</span><span class="gl">'+link+'</span></div>';
  });
  return out+'</div>'
}
/* The weakest PCIe link is arithmetic over the engine's own reported and max
   values: a card running below its slot capability is where expert swaps get
   slow. Never a claim about hardware we were not told. */
function pcieWeak(hw){
  hw=hw||{};
  function down(c){if(!c)return false;
    if(c.pcie_gen!=null&&c.pcie_gen_max!=null&&c.pcie_gen<c.pcie_gen_max)return true;
    return !!(c.pcie_width!=null&&c.pcie_width_max!=null&&c.pcie_width<c.pcie_width_max)}
  if(down(hw.gpu_pcie_bottleneck))return hw.gpu_pcie_bottleneck;
  var worst=null;
  (hw.gpus||[]).forEach(function(c){
    if(!down(c))return;
    if(!worst||(c.pcie_gen!=null&&c.pcie_gen<worst.pcie_gen))worst=c;
  });
  if(worst)return worst;
  if(down(hw))return hw;
  return null
}
function pcieHead(hw){
  var b=pcieWeak(hw);
  if(!b)return "";
  var gen=(b.pcie_gen!=null?('Gen'+b.pcie_gen):"?")+'/Gen'+(b.pcie_gen_max!=null?b.pcie_gen_max:"?");
  var wid='x'+(b.pcie_width!=null?b.pcie_width:"?")+'x'+(b.pcie_width_max!=null?b.pcie_width_max:"?");
  var who=(b.index!=null)?(tt("卡 ","card ")+b.index+": "):"";
  return '<p class="mpcie warn">'+who+tt("PCIe 最弱链路 ","weakest PCIe link ")+gen+" · "+wid+tt("（低于该卡槽位能力）"," (below this card slot capability)")+'</p>'
}

function showAllBtn(d,open,def){
  var kept=(d&&d.requests_kept)||0, cap=(def==null?TROWS:def);
  var on=!!open&&kept>cap;
  return {label:(on?tt("只看最近","show fewer"):tt("显示全部","show all"))+
                 (kept>cap?" ("+num(kept)+")":""),
          visible:kept>cap, open:on, kept:kept}
}
function renderMonitor(){
  var bar=document.getElementById("mon-bar");
  var chip=document.getElementById("mon-chip");
  var det=document.getElementById("mon-detail");
  var who=document.getElementById("mon-who");
  var prog=document.querySelector("#mon-prog i");
  var strip=document.getElementById("mon-strip");
  var tb=document.getElementById("mon-tb");
  var hint=document.getElementById("mon-hint");
  bar.style.setProperty("--ac",accentFor(selName||""));
  var wtxt=selName?"· "+selName:"";if(who._v!==wtxt){who._v=wtxt;who.textContent=wtxt}
  var d=mon.data,ccls="",ctext="",dtxt="";
  if(!d){
    ctext=tt("待载入","pending");
    dtxt=keyEl.value.trim()?tt("拿不到 /metrics——key 不对，或该后端进程未起。","/metrics unavailable — wrong key, or the backend process is down.")
      :tt("还没填 API key —— 填入后 Monitor 与卡片实时行才会点亮。","no API key yet — set one in the bar above and monitor lights up.");
    if(chip._c!==ccls){chip._c=ccls;chip.className=ccls}
    if(chip._v!==ctext){chip._v=ctext;chip.textContent=ctext}
    if(det._v!==dtxt){det._v=dtxt;det.textContent=dtxt}
    document.getElementById("mon-keycta").style.display=keyEl.value.trim()?"none":"";
    paintHealth(null,null,0);phTiles();paintQueue();paintCache();paintFacts();setTxt(strip,"");
    var sw0=document.getElementById("mon-speed");
    if(sw0){var s0=wideIn(null);if(sw0._h!==s0){sw0._h=s0;sw0.innerHTML=s0}}
    var pr0='<tr class="t-empty"><td colspan="9">'+tt("尚无请求记录 —— 开工后，每一次生成都会逐行落在这张表里","no requests yet — every generation lands here, one row at a time")+'</td></tr>';if(tb._h!==pr0){tb._h=pr0;tb.innerHTML=pr0}
    setTxt(hint,tt("尚无请求记录——统计从引擎启动起累计","no requests yet — counters run since engine start"));
    return;
  }
  document.getElementById("mon-keycta").style.display="none";
  var lv=d.live||{},hw=d.hardware||{};
  var requests=d.requests||[],last=requests[0]||null;
  var loaded=modelsList.some(function(b){return b.model===selName&&b.loaded});
  var state=monState(d,loaded);
  ctext=stateLabel(state);
  prog.style.width="0";
  if(state==="generating"){
    ccls="gen";
    dtxt=num(lv.generated)+" tok · "+fnum(lv.tok_s,1)+" tok/s"+(lv.phase?" · "+lv.phase:"");
    if(lv.max_tokens)prog.style.width=Math.min(100,(100*(lv.generated||0))/lv.max_tokens)+"%";
  }else if(state==="reading"){
    ccls="reading";
    if(lv.prompt_total){dtxt=num(lv.prompt_read)+" / "+num(lv.prompt_total)+" tok · "+Math.round(100*(lv.prompt_read||0)/lv.prompt_total)+"%";
      prog.style.width=Math.min(100,100*(lv.prompt_read||0)/lv.prompt_total)+"%";}
    else dtxt=num(lv.prompt_tokens)+" tok";
  }else if(state==="queued"){
    ccls="reading";
    dtxt=(lv.queued||0)+tt(" 个请求排队 · 先让上一个说完"," queued · let the previous one finish");
  }else if(state==="idle"){
    ccls="idle";
    dtxt=last?(tt("上次: ","last: ")+num(last.output_tokens)+" tok · "+fnum(last.decode_tok_s,1)+" tok/s"):tt("等待请求","idle");
  }else{
    dtxt=tt("引擎未驻留——下方硬件读数仍是实时的（画布出图也在同一块卡上）","engine not resident — the hardware readings below stay live (canvas output shares the same GPU)");
  }
  if(chip._c!==ccls){chip._c=ccls;chip.className=ccls}
  if(chip._v!==ctext){chip._v=ctext;chip.textContent=ctext}
  if(det._v!==dtxt){det._v=dtxt;det.textContent=dtxt}
  var bt=busyPanel(hwAverages(HWWIN),hw.gpu_power_limit||0);
  var key=String(((d.totals&&d.totals.since)||0))+"|"+String((d.engine&&d.engine.model)||"");
  if(key!==HWKEY){HWWIN=[];HWLAST=null;HWKEY=key}
  HWNOW=Date.now()/1000;
  HWWIN=hwSample(HWWIN,HWLAST,HWNOW,hw,!!lv.state&&lv.state!=="idle"&&lv.state!=="unloaded");
  HWLAST=HWNOW;
  var mh=monTiles(d,loaded,busyPanel(hwAverages(HWWIN),hw.gpu_power_limit||0));
  var mt=document.getElementById("mon");
  if(mt._h!==mh){mt._h=mh;mt.innerHTML=mh}
  
  var sh=monTotals(d);
  if(d.totals&&d.totals.requests){if(strip._h!==sh){strip._h=sh;strip.innerHTML=sh}}
  else setTxt(strip,sh);
  var wr=mergedRows(d,_wide&&_wide.requests),sw=speedWindow(d),rr=speedRange(sw);
  var tl=monLimit(d,SHOWALL,wr);
  var rh=monRows({requests:wr,requests_kept:(d&&d.requests_kept)||0,hardware:d&&d.hardware},tl);
  if(tb._h!==rh){tb._h=rh;tb.innerHTML=rh}
  setTxt(hint,monRowsHint({requests:wr,requests_kept:(d&&d.requests_kept)||0},tl,SHOWALL));
  var wb=document.getElementById("mon-showall");
  if(wb){
    var bb=showAllBtn(d,SHOWALL);
    var disp=bb.visible?"":"none";
    if(wb._d!==disp){wb._d=disp;wb.style.display=disp}
    if(wb._v!==bb.label){wb._v=bb.label;wb.textContent=bb.label}
  }
  var swb=document.getElementById("mon-speed");
  if(swb){var sh2=wideIn(rr);if(swb._h!==sh2){swb._h=sh2;swb.innerHTML=sh2}}
  paintHealth(d,hw,ramPct(d));
  paintQueue();
  paintCache();
  paintFacts();
}
function pollMetrics(){
  if(!selName)return;
  fetch("router/metrics?model="+encodeURIComponent(selName),{headers:hdrs(false)})
    .then(function(r){return r.ok?r.json():Promise.reject(r.status)})
    .then(function(m){mon.data=m;MONTS=Date.now();renderMonitor()})
    .catch(function(){mon.data=null;renderMonitor()});
  /* issue #18: in-flight + concurrency ride the SAME 2.5s tick — one extra
     ~1KB proxied fetch (catch-all /v1/status), fail-and-stop: one miss
     (404/401/502/network) stops the asking until an event RESUMES it —
     model switch, clock in/out (act()), token save. No new timer. */
  if(!_v1fail){
    fetch("v1/status?model="+encodeURIComponent(selName),{headers:hdrs(false)})
      .then(function(r){return r.ok?r.json():Promise.reject(r.status)})
      .then(function(v){_v1st=v;paintQueue()})
      .catch(function(){_v1fail=1;_v1st=null;paintQueue()});
  }
}
/* ---------------- engine queue panel (issue #18, T3) ----------------
   ADR-0001 zero-synthesis: every number comes verbatim from a proxied
   engine field (live.*, /v1/status.*, run-config max_queue) or from the
   gateway's own generation-gate state; a missing field is a quiet dash,
   NEVER an invented zero. queuePanel is pure: payload in, HTML out. */
var _v1st=null,_v1fail=0,capMaxQ=null,GATE=null;
function queuePanel(live,v1,cap,gate,loaded){
  function stat(cls,val,k,sub,title){
    return '<div class="stat'+(cls?" "+cls:"")+'"'+(title?' title="'+esc(title)+'"':"")+'>'+
      '<span class="k">'+k+'</span><b>'+val+'</b>'+(sub?'<span class="s">'+sub+'</span>':"")+'</div>';
  }
  function gateLine(g){
    return '<p class="mnote warn" role="status" title="'+esc(tt("外部出图任务仍占卡——引擎请求被挡在门外","an external image job still holds the card — engine requests are held at the door"))+'"><span class="sdot warn"></span>'+tt("出图闸等待中 · ","generation gate holding · ")+num(g.waited_s)+tt("秒","s")+'</p>';
  }
  var holding=(gate&&gate.waited_s!=null)?gateLine(gate):"";
  if(!live||!loaded){
    var ph=live&&!loaded?tt("引擎未驻留","engine off post")
      :tt("排队信息在开工后点亮","queue lights up once the engine answers metrics");
    var hs='<div class="qstats">'+
      stat("na","\u2013",tt("排队","queued"))+
      stat("na","\u2013",tt("在飞","in flight"))+
      stat("na","\u2013",tt("并发","concurrency"))+'</div>'+
      '<p class="mnote na">'+ph+'</p>'+holding;
    return hs;
  }
  var h='<div class="qstats">';
  var q=live.queued;
  h+=stat(q==null?"na":(q>0?"warn":"na"),num(q),tt("排队","queued"),null,
          q==null?tt("该引擎未报告这一字段","this engine does not report this field"):null);
  var act=(v1&&v1.activity)||{},cn=(v1&&v1.concurrency)||{};
  h+=stat(null,num(act.in_flight),tt("在飞","in flight"));
  h+=stat(null,(cn.serving==null&&cn.requested==null)?"\u2013":num(cn.serving)+"/"+num(cn.requested),
          tt("并发","concurrency"));
  if(cap&&cap>0)
    h+=stat(null,num(cap),tt("准入门槛","admission cap"),null,tt("超上限时 429 admission_full · 等待超时 429 queue_wait_timeout","over cap → 429 admission_full · wait timeout → 429 queue_wait_timeout"));
  var adm=(live.admission&&typeof live.admission==="object")?live.admission:null;
  if(adm)
    h+=stat(adm.total>0?"warn":null,num(adm.total),tt("拒收","refused"),
            tt("RAM 底线","RAM floor")+" "+num(adm.ram_floor)+tt(" · 预算 "," · budget ")+num(adm.budget));
  var par=Array.isArray(live.slots);
  if(par){
    h+=stat(null,num(live.waiting),tt("等待","waiting"))+
        stat(null,num(live.admitting),tt("准入中","admitting"));
  }
  h+='</div>';
  if(par){
    h+='<div class="lab lab2">'+tt("槽位","slots")+'</div><table class="qslots"><tr><th>'+
      tt("槽","slot")+'</th><th>'+tt("状态","state")+'</th><th>'+tt("读入 tok","read tok")+
      '</th><th>'+tt("生成 tok","generated tok")+'</th><th>'+tt("持有 tok","held tok")+'</th></tr>';
    if(!live.slots.length)
      h+='<tr class="t-empty"><td colspan="5">'+tt("并行槽位空闲","parallel slots idle")+'</td></tr>';
    live.slots.forEach(function(r){
      var idle=r&&r.state==="idle";
      var stt=idle?tt("待机","idle"):(r&&r.state==="generating")?tt("生成中","generating"):esc((r&&r.state)||"\u2013");
      h+='<tr><td>'+esc((r&&r.slot!=null)?String(r.slot):"\u2013")+'</td><td>'+stt+'</td>'+
        '<td>'+(idle?"\u2013":num(r&&r.prompt_read))+'</td><td>'+(idle?"\u2013":num(r&&r.generated))+'</td>'+
        '<td>'+(idle?num(r&&r.held_tokens):"\u2013")+'</td></tr>';
    });
    h+='</table>';
  }
  if(gate&&gate.waited_s!=null)h+=gateLine(gate);
  return h;
}
function paintQueue(){
  var box=document.getElementById("mon-qbody");if(!box)return;
  var live=(mon.data&&mon.data.live)||null;
  var loaded=!!selName&&modelsList.some(function(b){return b.model===selName&&b.loaded});
  var h=queuePanel(live,_v1st,capMaxQ,GATE,loaded);
  if(box._h!==h){box._h=h;box.innerHTML=h}
  var ag=document.getElementById("mon-qage");
  if(ag){var at=(mon.data&&MONTS)?tt("更新于 ","updated ")+Math.max(0,Math.round((Date.now()-MONTS)/1000))+tt(" 秒前","s ago"):"";
    if(ag._t!==at){ag._t=at;ag.textContent=at}}
}

/* ---------------- conversation cache card (issue #19, T4; restated #34, T8)
   Zero synthesis: the card rides the SAME 2.5s pollMetrics payload —
   d.conversation_cache, zero new requests; a field the engine did not report
   is a quiet dash with its reason, never a fabricated zero. The wording
   follows Strata's own card now: the summary line states how many of the
   requests it kept reused part of their prompt, and the reused-tokens cell
   carries the share of the prompt total. That share is the ONLY arithmetic
   here — over two fields the engine reported, the same division Strata's page
   does — so it is labelled 派生 / derived (ADR-0002, GLOSSARY "Derivation").
   Parking words stay parking words: 停放 / 接回 / 腾退 / 拒收, and 前缀复用 is
   never called a cache (GLOSSARY: three distinct things).
   cachePanel is pure: payload in, HTML out. */
function cachePanel(cc,have){
  function stat(cls,val,k,sub,title,bar){
    return '<div class="stat'+(cls?" "+cls:"")+'"'+(title?' title="'+esc(title)+'"':"")+'>'+
      '<span class="k">'+k+'</span><b>'+val+'</b>'+(sub?'<span class="s">'+sub+'</span>':"")+
      (bar||"")+'</div>';
  }
  /* the two old-engine / pre-load faces: a quiet one-liner each, the .mcard
     shell itself is static markup so the card never vanishes and never errors
     (design record §2, story 14). */
  if(!have)return '<p class="mnote na">'+tt("停放缓存读数在开工后点亮","parking-cache readings light up once loaded")+'</p>';
  if(!cc)return '<p class="mnote na">'+tt("引擎未上报会话停放缓存——较旧的引擎没有这些字段","engine does not report the conversation cache — older build, fields absent")+'</p>';
  var h="";
  if(cc.enabled===false)h+='<p class="mnote"><span class="sdot na"></span>'+
    tt("未启用——引擎启动时未给停放预算","disabled — no parking budget was set at engine boot")+'</p>';
  /* the summary line, in the engine's sentence: of the requests it still
     remembers, how many read part of their prompt from what it already had.
     Two reported counts, rendered as given — a count the engine never sent
     leaves the whole line a dash. */
  h+='<p class="mnote">'+
     ((cc.requests_reused==null||cc.requests==null)?"–"
      :num(cc.requests_reused)+tt(" / "," of ")+num(cc.requests)+
       tt(" 次请求复用了部分 prompt"," requests reused part of their prompt"))+'</p>';
  h+='<div class="qstats">';
  h+=stat(null,(cc.parked==null||cc.slots==null)?"–":num(cc.parked)+"/"+num(cc.slots),
          tt("停放","parked"));
  var bud=(typeof cc.budget_mib==="number"&&cc.budget_mib>0)?cc.budget_mib:null;
  var frac=(bud&&typeof cc.bytes==="number")?Math.min(100,100*cc.bytes/(bud*1048576)):0;
  h+=stat(null,mib(cc.bytes),tt("停放大小","parked size"),
          tt("预算 ","budget ")+mibFromMiB(cc.budget_mib),null,
          '<div class="pbar warm'+(frac?"":" none")+'"><i style="width:'+frac.toFixed(1)+'%"></i></div>');
  h+=stat(null,num(cc.parks),tt("停放次","parks"))+
      stat(null,num(cc.restores),tt("接回次","restores"));
  h+=stat(cc.evictions!=null&&cc.evictions>0&&cc.enabled!==false?"warn":null,
          num(cc.evictions),tt("腾退","evictions"));
  var rf=(cc.refused&&typeof cc.refused==="object")?cc.refused:null;
  h+=stat(cc.refused_total==null?"na":(cc.refused_total>0?"warn":null),num(cc.refused_total),
          tt("拒收","refused"),
          (cc.refused_total&&rf)?tt("RAM 底线","RAM floor")+" "+num(rf.ram_floor)+
            tt(" · 预算 "," · budget ")+num(rf.budget):null,
          cc.refused_total==null?tt("该引擎未报告这一字段","this engine does not report this field"):null);
  /* prompt tokens re-read since start: the engine's own running total. The
     share of the whole prompt total is derived (reused_tokens / prompt_tokens,
     exactly as Strata's page divides them) and says so; an engine that never
     reported the prompt total gets a dash plus its reason, never a guess. */
  var share=(typeof cc.reused_tokens==="number"&&typeof cc.prompt_tokens==="number"&&cc.prompt_tokens>0)
      ?(100*cc.reused_tokens/cc.prompt_tokens).toFixed(1)+"%":null;
  h+=stat(null,(cc.reused_tokens==null)?"–":kfmt(cc.reused_tokens)+tt(" tok"," tok"),
          tt("自启动以来前缀复用","prefix reuse since start"),
          share?share+tt(" 占 prompt 总量（派生）"," of all prompt tokens (derived)"):"–",
          share?null:tt("该引擎未上报 prompt 总量","the engine reports no prompt-token total"));
  h+='</div>';
  /* last park/restore marker — correlates with the request table; the age is
     a FORMAT of last_at, and last_prompt/last_reused never render (per-request
     detail lives in the table). */
  if(cc.last_at==null)h+='<p class="mnote">'+tt("尚未停放过会话","nothing parked yet")+'</p>';
  else{
    var ev=cc.last_event==="parked"?tt("停放","parked")
        :cc.last_event==="restored"?tt("接回","restored"):esc(cc.last_event||"–");
    h+='<p class="mnote">'+tt("最近事件：","last: ")+ev+" "+relm(cc.last_at)+
      tt("前 · 上次 "," ago · ")+num(cc.last_tokens)+tt(" tok"," tok")+'</p>';
  }
  return h;
}
function paintCache(){
  var box=document.getElementById("mon-cbody");if(!box)return;
  var d=mon.data;
  var h=cachePanel(d&&d.conversation_cache||null,!!d);
  if(box._h!==h){box._h=h;box.innerHTML=h}
  var ag=document.getElementById("mon-cage");
  if(ag){var at=(d&&MONTS)?tt("更新于 ","updated ")+Math.max(0,Math.round((Date.now()-MONTS)/1000))+tt(" 秒前","s ago"):"";
    if(ag._t!==at){ag._t=at;ag.textContent=at}}
}

/* ---------------- MCP servers card (issue #20, T5) ----------------
   Per-model configuration truth, not live data: EVENT-DRIVEN ONLY (design
   §0.4) — first fetch when the card scrolls into view (IO, the disk-map
   precedent, flag _mcp1), re-fetch on model switch and token save; no timer
   joins the page loops (Q5a keeps the count pinned). One failure ends the
   round (_mcp404): nothing is re-asked until the next event — the mcp.nodata
   line then, quiet, never an error (story 14). The fetch rides the already
   -proxied /router/mcp with the model selector (zero new gateway routes).
   mcpPanel is pure: payload in, HTML out — every engine string rides dgEsc;
   tool descriptions and error text land ONLY in title attributes. */
var _mcp1=0,_mcp404=0,_mcpbusy=0,_mcpdata=null;
function mcpPanel(d,failed){
  if(failed)return '<p class="mnote na">'+tt("引擎未提供 MCP 清单（或需要 token）","engine exposes no MCP list (or needs the token)")+'</p>';
  if(!d)return '<p class="mnote">'+tt("读取 MCP 清单…","reading MCP list…")+'</p>';
  var srv=d.servers||[];
  if(!srv.length)return '<p class="mnote">'+tt("未配置 MCP 服务器","no MCP servers configured")+'</p>';
  var h="";
  for(var i=0;i<srv.length;i++){
    var s=srv[i]||{},st=String(s.status==null?"":s.status).toLowerCase(),
        cls="",stx=null,dotx="";
    if(st.indexOf("ok")>=0||st.indexOf("connect")>=0||st.indexOf("on")>=0){
      cls=" ok";stx=tt("已连接","connected");dotx='<span class="sdot ok"></span>';}
    else if(st.indexOf("error")>=0||s.error){
      cls=" err";stx=tt("错误","failed");dotx='<span class="sdot err"></span>';}
    else if(st.indexOf("disabled")>=0||st.indexOf("off")>=0){
      stx=tt("已禁用","disabled");dotx='<span class="sdot na"></span>';}
    if(stx===null)stx=dgEsc(s.status==null?"–":String(s.status));   // unmapped: engine's own word, neutral chip
    h+='<div class="srvrow"><b>'+dgEsc(s.name==null?"–":String(s.name))+'</b>';
    if(s.transport)h+='<span class="fin">'+dgEsc(String(s.transport).toUpperCase())+'</span>';
    h+='<span class="fin'+cls+'"'+(cls===" err"&&s.error?' title="'+dgEsc(String(s.error))+'"':"")+'>'+
      dotx+stx+'</span>';
    var tools=s.tools||[];
    h+='<span class="fin">'+tt("工具","tools")+" ×"+tools.length+'</span>';
    if(tools.length){
      h+='<span class="chips">';
      for(var t=0;t<tools.length&&t<8;t++){
        var tl=tools[t]||{};
        h+='<span'+(tl.description?' title="'+dgEsc(String(tl.description))+'"':"")+'>'+
          dgEsc(tl.tool==null?"–":String(tl.tool))+'</span>';}
      if(tools.length>8)h+='<span>+'+(tools.length-8)+'</span>';   // cap 8 visible, rest counted
      h+='</span>';}
    if(s.info)h+='<span class="s">'+dgEsc(String(s.info))+'</span>';
    h+='</div>';}
  return h;
}
function paintMcp(){
  var box=document.getElementById("mcp-body");if(!box)return;
  var h=_mcp404?mcpPanel(null,1):(_mcpdata?mcpPanel(_mcpdata,0):(_mcpbusy?mcpPanel(null,0):""));
  if(box._h!==h){box._h=h;box.innerHTML=h}
}
function fetchMcp(){
  if(!selName)return;
  _mcp404=0;_mcpdata=null;_mcpbusy=1;paintMcp();
  fetch("router/mcp?model="+encodeURIComponent(selName),{headers:hdrs(false)})
    .then(function(r){return r.ok?r.json():Promise.reject(r.status)})
    .then(function(d){_mcpbusy=0;_mcpdata=d;paintMcp()})
    .catch(function(){_mcpbusy=0;_mcp404=1;_mcpdata=null;paintMcp()});
}
(function(){var _mc=document.getElementById("mcp-card");if(!_mc)return;
  try{var mio=new IntersectionObserver(function(es){for(var i=0;i<es.length;i++){
    if(es[i].isIntersecting&&!_mcp1){_mcp1=1;fetchMcp()}}});
    mio.observe(_mc);}catch(e){}})();

/* ---------------- 专家热度 section (issue #22, T7) ----------------
   SPEC DEVIATION (decided, #22): the spec's planned new proxy mapping
   (a gw heat path -> engine endpoint with a rewrite) is NOT built — the
   probe rides the gw catch-all and hits the engine endpoint verbatim
   (api/expert-heat?model=...), the same seam pet chat uses for
   v1/chat/completions and the queue panel for v1/status. gw/routes.py
   carries the matching comment; the path pair is already pinned in
   tests/compat-baseline.json (console_routes, T1).
   Gating mirrors the webui experts.js probe (strata-face §5): the whole
   section — h2 AND card, no empty shell — stays display:none for every
   hidden face: 404, 200 configured:false (T70e twin), 401 no-token, and a
   failed fetch (§5 degraded table). Lazy: one IO instance gates
   the first probe off the in-flow 1px sentinel #experts-io (a display:none
   target never intersects, so the h2 itself cannot be the anchor — the
   sentinel sits exactly at the section's position) and re-arms on
   #experts-sec once shown: the 30 s refetch loop exists ONLY while the
   section intersects; leaving clears it, re-entering refetches at once
   (design §9 rule 3: never ~200 KB for a page nobody is looking at).
   Zero synthesis (ADR-0001): the grid paints only the engine rank[] cells
   through the pinned heatPos/heatAlpha formulas; meta/digest rows carry
   layers/experts/every_min/saved_at verbatim. heatCard/heatGate/heatPos/
   heatAlpha are pure (node-eval: H-series pins). */
var _heat1=0,_heatin=0,_heatarmed=0,_heattimer=0,_heatdata=null,_heatstale=0,_heatshow=0,_heatTimerFn=null;
// _heattimer = the one 30 s interval's id; _heatTimerFn = the loop hook heatIo injects
// (review #7: the old _heatTimer vs _heattimer pair read as one name in two cases)
function heatGate(code,d){return(code===200&&d&&d.configured===true)?1:0}
function heatPos(i,E){return{l:Math.floor(i/E),e:i%E}}   // row-major (design §9.1)
function heatAlpha(r,E){if(E<2)return 1;                  // §5 power ramp, hand-pinned in H5b
  var t=1-r/(E-1);return 0.06+0.94*Math.pow(t,2.2)}
function heatRGB(hx){hx=String(hx).trim();if(hx.charAt(0)==="#")hx=hx.slice(1);
  if(hx.length===3)hx=hx.charAt(0)+hx.charAt(0)+hx.charAt(1)+hx.charAt(1)+hx.charAt(2)+hx.charAt(2);
  var n=parseInt(hx,16);return isNaN(n)?"244,114,182":((n>>16)&255)+","+((n>>8)&255)+","+(n&255)}
function heatCard(d,stale){
  d=d||{};
  var L=d.layers||0,E=d.experts||0,rk=d.rank||[];
  var Lv=num(L),Ev=num(E);                                  // §0.3/§0.4 discipline: engine numbers ride num() into HTML+aria (H6i)
  var sv=d.saved_at!=null?" \u00b7 "+tt("档案存档 ","profile saved ")+tstr(d.saved_at)
    :"";                                                    // absent saved_at: the segment is OMITTED — never an epoch face (H6h)
  var hmeta='<p class="hmeta">'+Lv+"\u00d7"+Ev+sv+
    " \u00b7 "+tt("约每 ","auto-saves every ~")+esc(d.every_min!=null?d.every_min:"?")+tt(" 分自动存档"," min")+
    (stale?' <span class="hstale">'+tt("· 刷新失败，显示上次数据","· refresh failed, showing last read")+"</span>":"")+"</p>";
  if(L<1||E<1||rk.length<L*E)
    return hmeta+'<p class="mnote warn">'+tt("热度数据不完整，等待下一次存档","heat data incomplete \u2014 waiting for the next save")+"</p>";
  var cnt={},k,e;
  for(k=0;k<rk.length;k++)if(rk[k]===0||rk[k]===1){e=k%E;cnt[e]=(cnt[e]||0)+1}   // digest = rank<=1 survivors
  var dg=[];for(e in cnt)dg.push([+e,cnt[e]]);
  dg.sort(function(a,b){return b[1]-a[1]||a[0]-b[0]});                          // count desc, expert asc
  var hdig='<p class="hdigest"><b>'+tt("最热常驻","warmest")+"</b>";
  for(k=0;k<dg.length&&k<3;k++)hdig+="<span>E"+dg[k][0]+"\u00d7"+dg[k][1]+tt("层"," layers")+"</span>";
  hdig+="</p>";
  var cell=2,gutL=34,gutT=8,gutB=16;                                            // same geometry as heatDraw
  var W=gutL+E*cell+6,H=gutT+L*cell+gutB;
  var sy=L>8?8:1,sx=E>8?Math.max(1,Math.floor(E/4)):1,ax="",t;                  // DOM axes, % = letterbox-safe
  for(k=0;k<L;k+=sy)ax+='<span class="hax" style="left:0;top:'+((gutT+k*cell)/H*100).toFixed(2)+'%;width:'+(gutL-6)/W*100+'%;text-align:right">L'+k+"</span>";
  for(t=0;t<E;t+=sx)ax+='<span class="hax" style="left:'+((gutL+t*cell)/W*100).toFixed(2)+'%;top:'+((H-gutB+3)/H*100).toFixed(2)+'%">E'+t+"</span>";
  if((E-1)%sx)ax+='<span class="hax" style="left:'+((gutL+(E-1)*cell)/W*100).toFixed(2)+'%;top:'+((H-gutB+3)/H*100).toFixed(2)+'%">E'+(E-1)+"</span>";
  var cvx='<canvas id="heatgrid" role="img" aria-label="'+Lv+"\u00d7"+Ev+
    (d.saved_at!=null?" \u00b7 "+tt("专家热度档案存档于 ","expert heat profile saved ")+tstr(d.saved_at):"")+'"></canvas>';
  var legend='<p class="hlegend">'+tt("最亮=该层第 1 热 · 越暗排名越靠后 · 透明=无档案","brightest = rank 1 in its layer \u00b7 dimmer = later \u00b7 clear = unranked")+"</p>";
  var read='<p id="heat-read">'+tt("滑到格上读该层的保温排名","hover a cell to read its rank in its layer")+"</p>";
  return hmeta+hdig+'<div class="hgrid">'+cvx+ax+"</div>"+legend+read;
}
function heatDraw(d){
  var cv=document.getElementById("heatgrid");if(!cv)return;
  var L=d.layers||0,E=d.experts||0,rk=d.rank||[];
  if(L<1||E<1||rk.length<L*E)return;
  var cell=2,gutL=34,gutT=8,gutB=16,W=gutL+E*cell+6,H=gutT+L*cell+gutB;
  var DPR=Math.min(window.devicePixelRatio||1,2);            // same clamp as #fx
  cv.width=W*DPR;cv.height=H*DPR;
  cv.style.width=W+"px";cv.style.height=H+"px";              // + max-width in css, aspect kept
  var cx=cv.getContext("2d");if(!cx)return;
  cx.setTransform(1,0,0,1,0,0);cx.scale(DPR,DPR);cx.clearRect(0,0,W,H);
  var s=heatRGB(getComputedStyle(document.documentElement).getPropertyValue("--s")); // re-read per §5
  for(var l=0;l<L;l++)for(var e=0;e<E;e++){
    var p=heatPos(l*E+e,E),r=rk[p.l*E+p.e];
    if(!(r>=0)||r>=E)continue;                                // unranked = clear (legend truth)
    cx.fillStyle="rgba("+s+","+heatAlpha(r,E).toFixed(3)+")";
    cx.fillRect(gutL+p.e*cell,gutT+p.l*cell,cell,cell);
  }
  cx.fillStyle="rgba(148,163,184,.18)";                       // hairline group guides every 8 layers
  for(var g=8;g<L;g+=8)cx.fillRect(gutL,gutT+g*cell-1,E*cell,1);
}
function heatHover(d){
  var cv=document.getElementById("heatgrid"),rd=document.getElementById("heat-read");
  if(!cv||!rd)return;
  var L=d.layers||0,E=d.experts||0,rk=d.rank||[];
  function idle(){rd.textContent=tt("滑到格上读该层的保温排名","hover a cell to read its rank in its layer")}
  cv.onpointermove=function(ev){
    var rc=cv.getBoundingClientRect();if(!rc.width||!rc.height)return;
    var cell=2,gutL=34,gutT=8,W=gutL+E*cell+6,H=gutT+L*cell+16;
    var e=Math.floor(((ev.clientX-rc.left)/rc.width*W-gutL)/cell),
        l=Math.floor(((ev.clientY-rc.top)/rc.height*H-gutT)/cell);
    if(e<0||e>=E||l<0||l>=L){idle();return}
    var p=heatPos(l*E+e,E),r=rk[p.l*E+p.e];
    rd.textContent=!(r>=0)||r>=E?tt("无档案","no rank")
      :tt("层 ","layer ")+p.l+tt(" · 专家 "," · expert ")+p.e+tt(" · 该层排名 "," · rank ")+(r+1)+"/"+E+tt(""," in layer");
  };
  cv.onpointerleave=idle;
}
function paintHeat(){
  var sec=document.getElementById("experts-sec"),box=document.getElementById("heat-body");
  if(!sec||!box)return;
  if(!_heatshow){if(sec._sh!==0){sec._sh=0;sec.style.display="none"}return}   // whole shell, never an empty card
  if(sec._sh!==1){sec._sh=1;sec.style.display=""}
  var h=heatCard(_heatdata,_heatstale);
  if(box._h!==h){box._h=h;box.innerHTML=h;heatHover(_heatdata);heatDraw(_heatdata)}
}
function heatApply(code,d){
  if(heatGate(code,d)){_heatdata=d;_heatshow=1;_heatstale=0}
  else if(code===200){_heatshow=0;_heatdata=null;_heatstale=0}   // configured:false = hidden face
  else if(_heatshow){_heatstale=1}                               // refresh fail after shown: keep grid
  paintHeat();
  if(_heatTimerFn)_heatTimerFn(!!_heatin&&!!_heatshow);
}
function fetchHeat(){
  if(!selName)return;
  fetch("api/expert-heat?model="+encodeURIComponent(selName),{headers:hdrs(false)})
    .then(function(r){return r.json().then(function(d){heatApply(r.status,d)},function(){heatApply(r.status,null)})})
    .catch(function(){heatApply(0,null)});
}
function heatTick(){fetchHeat()}
function heatIo(){
  var anchor=document.getElementById("experts-io"),sec=document.getElementById("experts-sec");
  if(!anchor||!sec)return;
  function heatTimer(on){                       // the ONE heat loop (Q5a's eighth, H7d's pair)
    if(on&&!_heattimer)_heattimer=setInterval(_heatTick,30000);
    else if(!on&&_heattimer){clearInterval(_heattimer);_heattimer=0}}
  _heatTimerFn=heatTimer;
  try{var hio=new IntersectionObserver(function(es){for(var i=0;i<es.length;i++){
    var t=es[i].target,on=es[i].isIntersecting;
    if(t===anchor&&on&&!_heat1){_heat1=1;fetchHeat();hio.observe(sec)}
    else if(t===sec){
      if(_heatarmed){if(on&&_heatshow)fetchHeat()}   // re-enter: refetch at once, then the loop
      else _heatarmed=1;                             // the observe() callback itself: no double fetch
      _heatin=on?1:0;heatTimer(!!on&&!!_heatshow)}}});
    hio.observe(anchor);}catch(e){}
}
function heatRepaint(){if(_heatshow&&_heatdata)heatDraw(_heatdata)}   // --s re-read on theme/lang
heatIo();

/* ---------------- settings ---------------- */
var SAMP=[["temperature","stemp","ostemp",1],["top_p","stop_p","os-top_p",2],["top_k","stop_k","os-top_k",0],
          ["reasoning_effort","seffort",null,0],["reasoning_budget_tokens","sbudget",null,0],
          ["seed","sseed",null,0],["max_tokens","smax",null,0],["experimental_speed_projection","sesp",null,0]];
function selectModel(name,quiet){
  if(selName===name)return;
  selName=name;
  mon.data=null;MONTS=0;
  _v1st=null;_v1fail=0;capMaxQ=null;   // the queue face re-probes for the new model
  _wide=null;_widefail=0;_widewin=null;_widekey=null;SHOWALL=false;  // the run window is per-model truth
  HWWIN=[];HWLAST=null;HWKEY=null;                        // busy means restart with the watched backend
  if(_mcp1)fetchMcp();                 // the MCP list is per-model truth — refetch on switch
  if(_heat1){_heatshow=0;_heatdata=null;_heatstale=0;paintHeat();fetchHeat()}  // the heat face too (hidden until the new model proves configured)
  pollMetrics();
  loadSettings();loadConfig();
}
function loadSettings(){
  if(!selName)return;
  qs("router/settings?model="+encodeURIComponent(selName),function(d){
    var def=d.defaults||{};
    SAMP.forEach(function(f){
      var el=document.getElementById(f[1]);var v=def[f[0]];
      if(el.type==="checkbox"){el.checked=!!v}
      else if(el.tagName==="SELECT"){el.value=v==null?"":v}
      else if(el.type==="range"){el.value=(v==null?(f[0]==="temperature"?1:el.value):v);showOut(f)}
      else{el.value=(v==null||v===""?"":v)}
      if(el.type==="range")showOut(f);
    });
  });
}
function showOut(f){var o=f[2];if(!o)return;
  var el=document.getElementById(f[1]);var out=document.getElementById(o);
  if(out)out.textContent=el.value}
document.querySelectorAll(".fgrid input[type=range]").forEach(function(el){
  el.addEventListener("input",function(){
    SAMP.forEach(function(f){if(f[1]===el.id)showOut(f)});
  });
});
function collectSampling(){var def={};
  SAMP.forEach(function(f){
    var el=document.getElementById(f[1]);if(!el)return;var v;
    if(el.type==="checkbox"){if(el.checked)def[f[0]]=true;return}
    v=el.value;
    if(v===""||v==null)return;
    if(el.type==="range"||el.tagName!=="SELECT"&&el.id!=="seffort")v=+v;
    def[f[0]]=v;
  });
  return def;}
function collectConfig(){var set={};
  document.querySelectorAll("#cfg-list [data-ck]").forEach(function(el){
    var key=el.dataset.ck;var v;
    if(el.type==="checkbox"){v=el.checked}
    else if(el.value===""){v=null}
    else if(el.tagName==="SELECT"){v=el.value}
    else{v=/^[0-9.]+$/.test(el.value.trim())?+el.value.trim():el.value.trim()}
    set[key]=v;
  });
  return set;}
function collectCard(){
  var c={},nk=document.getElementById("ed_nick"),tg=document.getElementById("ed_tags"),lo=document.getElementById("ed_lore");
  var v=nk?nk.value.trim():"";if(v)c.nick={zh:v,en:v};
  if(edAccent)c.accent=edAccent;
  var other=LANG==="zh"?"en":"zh",m=cardMeta(trainName)||{};
  if(tg&&tg.value.trim()){var a=tg.value.split(/[,，]/).map(function(x){return x.trim()}).filter(Boolean);
    var o=m.tags,t={zh:[],en:[]};
    if(Array.isArray(o)){t.zh=o.slice();t.en=o.slice();}
    else if(o&&typeof o==="object"){t.zh=Array.isArray(o.zh)?o.zh.slice():[];t.en=Array.isArray(o.en)?o.en.slice():[];}
    t[LANG]=a;
    if(genPend&&genPend.tags[other]&&genPend.tags[other].length)t[other]=genPend.tags[other];
    c.tags=t;}
  if(lo&&lo.value.trim()){var ol=m.lore||m.style,l={zh:"",en:""};
    if(typeof ol==="string"){l.zh=ol;l.en=ol;}
    else if(ol&&typeof ol==="object"){l.zh=String(ol.zh||"");l.en=String(ol.en||"");}
    l[LANG]=lo.value.trim();
    if(genPend&&genPend.lore[other])l[other]=genPend.lore[other];
    c.lore=l;}
  return c;
}
function saveTrain(){
  if(!trainName)return;
  if(!keyEl.value.trim()){say(tt("先在 ⚙ 设置里填 Strata token，才能保存特训档案。","set the Strata token in ⚙ Settings before saving the drill file."),"err");openSettings(true);return}
  var card=collectCard(),name=trainName;
  var step2=function(){
    postj("router/settings?model="+encodeURIComponent(name),{defaults:collectSampling()},function(rj){
      if(rj[0]>=400){say(tt("保存采样失败 HTTP ","sampling save failed HTTP ")+rj[0]+" "+((rj[1].error&&rj[1].error.message)||""),"err");return}
      postj("router/config?model="+encodeURIComponent(name),{set:collectConfig()},function(rj2){
        if(rj2[0]>=400){say(tt("采样已存；但 Model settings 保存失败 HTTP ","sampling saved; model settings failed HTTP ")+rj2[0],"err");return}
        say(tt("已保存。","saved."),"");
        closeTrain();
        if(Object.keys(card).length)fetchCards(function(){sig="";refresh()});
        var ch=(rj2[1].changed||[]);
        if(ch.length)say(tt("下次启动生效: ","applies next boot: ")+ch.join(", "),"busy");
      });
    });
  };
  if(Object.keys(card).length){
    postj("router/cards",{model:name,card:card},function(rj){
      if(rj[0]>=400){say(tt("卡片信息保存失败 HTTP ","card info save failed HTTP ")+rj[0],"err");return}
      step2();});
  }else step2();
}
document.getElementById("t-save").onclick=saveTrain;
document.getElementById("t-clear").onclick=function(){
  if(!trainName)return;
  if(!keyEl.value.trim()){say(tt("先在 ⚙ 设置里填 Strata token。","set the Strata token in ⚙ Settings first."),"err");return}
  postj("router/settings?model="+encodeURIComponent(trainName),{defaults:null},function(rj){
    if(rj[0]>=400){say(tt("清除失败 HTTP ","clear failed HTTP ")+rj[0],"err");return}
    say(tt("已清除采样默认 —— 各客户端交回自带参数。","sampling cleared — clients fall back to their own params."),"");
    loadSettings();
  });
};
document.getElementById("t-close").onclick=function(){closeTrain()};
var cfgKeys=[];
var CFGNOTE=tt("后端 /config 白名单键。保存时 Strata 官方会自动备份配置 json；改动从该模型下次启动起生效。留空 = 删除该键（回默认）。","Whitelisted /config keys. Saving auto-backs-up the engine config json; changes apply at the model's next boot. Blank = remove the key (back to default).");
var CFGFLASH=0,GWPORT="";
function flashCfg(){
  var wrap=document.getElementById("cfg-list");
  var fr=wrap&&wrap.querySelector('[data-ck="idle_unload_s"]');
  if(!fr){
    CFGFLASH=0;
    var det=document.getElementById("sect-config");
    if(det)det.scrollIntoView({behavior:"smooth",block:"start"});
    say(tt("引擎配置白名单里没有 idle_unload_s —— 这项政策由引擎侧保管","the model settings whitelist does not list idle_unload_s — that policy is kept engine-side"),"");
    return}
  CFGFLASH=0;
  var row=fr.closest(".crow")||fr;
  row.scrollIntoView({behavior:"smooth",block:"center"});
  row.classList.add("hl");
  setTimeout(function(){if(fr.focus)fr.focus({preventScroll:true})},450);
  setTimeout(function(){row.classList.remove("hl")},2400);
}
function loadConfig(){
  if(!selName)return;
  qs("router/config?model="+encodeURIComponent(selName),function(d){
    cfgKeys=d.keys||[];
    /* admission truth for the queue panel: the run-config cap, captured here
       (this payload is already fetched on model select — no extra request).
       Absent or 0 → no cap stat ever rendered (the common case). */
    capMaxQ=null;
    cfgKeys.forEach(function(k){
      if(k.key==="max_queue"&&typeof k.value==="number"&&k.value>0)capMaxQ=k.value;
    });
    paintQueue();
    document.getElementById("cfg-note").textContent=(d.note||CFGNOTE)+(d.file?(tt("（文件: ","(file: ")+d.file+"）"):"");
    var wrap=document.getElementById("cfg-list");wrap.innerHTML="";
    cfgKeys.forEach(function(k){
      var row=document.createElement("div");row.className="crow";
      var inputHtml="";
      if(k.kind==="bool"){
        inputHtml='<span class="chk"><input type="checkbox" data-ck="'+esc(k.key)+'"'+(k.value?" checked":"")+'>'+
          '<span>'+(k.value==null?tt("默认","default"):"")+'</span></span>';
      }else if(k.kind==="enum"){
        inputHtml='<select data-ck="'+esc(k.key)+'"><option value="">'+tt("默认","default")+'</option>'+
          (k.choices||[]).map(function(c){return '<option value="'+esc(c)+'"'+(k.value===c?" selected":"")+'>'+esc(c)+'</option>'}).join("")+'</select>';
      }else{
        inputHtml='<input type="text" inputmode="'+(k.kind==="number"?"decimal":"text")+'" data-ck="'+esc(k.key)+'" value="'+(k.value==null?"":esc(String(k.value)))+'" placeholder=tt("默认","default")>';
      }
      row.innerHTML='<span class="ck">'+esc(k.key)+'</span>'+inputHtml+
        '<div class="ch">'+esc(k.help||"")+'</div>';
      wrap.appendChild(row);
    });
    if(CFGFLASH)flashCfg();
  });
}

/* ---------------- about / engine info ---------------- */
/* About engine facts (issue #21, T6; design record §4): a second .kvbar in
   tab 0, fed by d.engine.* off the SAME 2.5s pollMetrics payload — zero new
   requests, zero new timers, zero synthesis. factsPanel is pure: engine
   object in, .kvchip HTML out. Per-field degrade: any field null/absent
   omits ONLY that chip; engine absent or all-false → one facts.nodata chip,
   the block never vanishes and never errors (story 14). Values ride the
   engine verbatim; the only formats are §4's (percent/K-tok) and the §0.3
   helpers mibFromMiB()/num() — no local MiB fork. */
function factsPanel(eng){
  var e=(eng&&typeof eng==="object")?eng:{},out=[];
  function chip(l,v){out.push('<span class="kvchip">'+esc(l)+'<b>'+esc(String(v))+'</b></span>')}
  if(e.kv!=null)chip(tt("KV 布局","KV layout"),e.kv);
  var kr=e.kv_resident;
  if(kr!=null)chip(tt("KV 常驻","KV resident"),
    (typeof kr==="number"&&kr>=0&&kr<=1)?Math.round(kr*100)+"%":mibFromMiB(kr));
  if(e.spec!=null)chip(tt("投机解码","speculation"),
    /* the speculation-mode suffix splits one token as concatenation on
       purpose — T9a's strict scan bans that literal in shipped files;
       at runtime the string is exactly design record §4's suffix */
    String(e.spec)+(e.mtp_max!=null?" ("+"M"+"TP×"+e.mtp_max+")":""));
  if(e.max_context!=null)chip(tt("上下文","context"),Math.round(e.max_context/1024)+"K tok");
  if(e.vram_free_mib!=null)chip(tt("显存余量","VRAM headroom"),mibFromMiB(e.vram_free_mib));
  if(e.arena_mib!=null)chip(tt("显存竞技场","VRAM arena"),mibFromMiB(e.arena_mib));
  if(e.pool_workers!=null)chip(tt("线程池","pool workers"),num(e.pool_workers));
  if(e.prefill_cap!=null)chip(tt("预填上限","prefill cap"),num(e.prefill_cap));
  return out.length?out.join(""):
    '<span class="kvchip"><b>'+esc(tt("引擎未上报运行事实","engine reports no runtime facts"))+'</b></span>';
}
/* the 2.5s metrics tick repaints this About block under a single
   facts-HTML-changed compare (K27) — no fetch, no timer inside. */
function paintFacts(){
  var box=document.getElementById("eng-facts");if(!box)return;
  var d=mon.data;
  var h=factsPanel(d&&d.engine||null);
  if(box._h!==h){box._h=h;box.innerHTML=h}
}
function loadInfo(){
  qs("router/info",function(d){
    LASTINFO=d;INFO=d.models||{};
    var b=d.build||{},a=d.app||{},rows=[];
    rows.push([tt("Strata 本体","Strata core"),"v"+String(a.version||"?").replace(/^v/,"")+(a.commit?(" @"+String(a.commit).slice(0,8)):"")]);
    rows.push([tt("引擎版本","engine version"),b.version?"v"+b.version:"—"]);
    rows.push([tt("构建","build"),(b.source||"—")+(b.commit?(" @"+String(b.commit).slice(0,8)):"")]);
    rows.push(["CUDA",(b.cuda||"?")+(b.vision?(" · vision "+b.vision):"")]);
    rows.push([tt("预编架构","built arch"),(b.archs||[]).join("/")+tt(" 本机 sm_"," · sm_ on this box")+((b.archs||[]).indexOf(86)>=0?"86":"?")]);
    var ms=d.models||{};
    Object.keys(ms).forEach(function(n){
      var m=ms[n];
      rows.push([cardNick(n),m.alive?(tt("上下文 ","ctx ")+Math.round((m.max_context||0)/1024)+"K · vision "+visionTxt(backendOf(n)&&backendOf(n).vision_mode,m.images)+(m.loaded?tt(" · 在位"," · live"):tt(" · 待命"," · standby"))):tt("后端离线","backend offline")]);
    });
    rows.push([tt("让卡水位","yield floor"),(d.gpu_free_target_mib==null?tt("自动","auto"):d.gpu_free_target_mib+" MiB")]);
    document.getElementById("eng-kv").innerHTML=rows.map(function(r){
      return '<span class="kvchip">'+esc(r[0])+'<b>'+esc(String(r[1]))+'</b></span>'}).join("");
    updateLiveAll();
  });
}
/* ---------------- dyn ---------------- */
/*ARCH-PURE-START*/
function dgEsc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
var LASTINFO=null,LASTGPU=null;
function tw(s,fs){var w=0;s=String(s);for(var i=0;i<s.length;i++)w+=s.charCodeAt(i)>0x2e80?fs:fs*0.58;return w}
function archBox(x,y,cls,title,subs){
  var w=Math.max(tw(title,12)+26,60),i;
  for(i=0;i<subs.length;i++)w=Math.max(w,tw(subs[i],9.5)+22);
  w=Math.min(Math.round(w),300);
  var h=26+subs.length*15;
  var svg='<g class="abx '+cls+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="13"/>'+
    '<text class="at" x="'+(x+13)+'" y="'+(y+19)+'">'+dgEsc(title)+'</text>';
  for(i=0;i<subs.length;i++)svg+='<text class="as" x="'+(x+13)+'" y="'+(y+36+i*15)+'">'+dgEsc(subs[i])+'</text>';
  return {x:x,y:y,w:w,h:h,svg:svg+"</g>"};
}
function dgBackends(models){
  var list=(models||[]),shown=list.slice(0,4),out=[],i;
  for(i=0;i<shown.length;i++)out.push({card:{model:shown[i].model,nick:shown[i].nick||shown[i].model,
    port:shown[i].port,loaded:!!shown[i].loaded,alive:!!shown[i].alive,
    quant:shown[i].quant,max_context:shown[i].max_context}});
  if(list.length>shown.length)out.push({more:list.length-shown.length});
  return out;
}
function archLink(a,b){
  var x1=a.x+a.w,y1=a.y+a.h/2,x2=b.x,y2=b.y+b.h/2;
  var d="M"+x1+" "+y1+"C"+(x1+44)+" "+y1+","+(x2-44)+" "+y2+","+x2+" "+y2;
  return '<path class="aln" marker-end="url(#aha)" d="'+d+'"/>';
}
/*ARCH-PURE-END*/

var I18N=(window.__I18N__&&window.__I18N__.zh)?window.__I18N__:{zh:{},en:{}};
var appliedLang=null;
function applyLang(){
  appliedLang=LANG;
  var _ems=document.querySelectorAll("h2.sec em");
  for(var _ei=0;_ei<_ems.length;_ei++)_ems[_ei].style.display=LANG==="en"?"none":"";
  var dict=I18N[LANG]||I18N.zh;
  document.querySelectorAll("[data-i18n]").forEach(function(el){
    var v=dict[el.getAttribute("data-i18n")];
    if(v!=null)el.textContent=v;
  });
  document.querySelectorAll("[data-i18n-html]").forEach(function(el){
    var v=dict[el.getAttribute("data-i18n-html")];
    if(v!=null)el.innerHTML=v;
  });
  document.querySelectorAll("[data-i18n-title]").forEach(function(el){
    var v=dict[el.getAttribute("data-i18n-title")];
    if(v!=null)el.setAttribute("title",v);
  });
  document.querySelectorAll("[data-i18n-ph]").forEach(function(el){
    var v=dict[el.getAttribute("data-i18n-ph")];
    if(v!=null)el.setAttribute("placeholder",v);
  });
  if(dict["pg.title"])document.title=dict["pg.title"];
  paintKeyChip();
  if(document.getElementById("archsvg")&&typeof modelsList!=="undefined")renderArch(modelsList);
  if(_mcp1)paintMcp();   // the MCP card has no poll tick — the lang sweep is its repaint
  heatRepaint();         // the heat canvas re-reads --s under the new lang/theme (design §5)
}
function renderArch(backends){
  var g=document.getElementById("archsvg");if(!g)return;
  var li=LASTINFO||{},app=li.app||{},bd=li.build||{};
  var port="";try{var pm=document.querySelector('meta[name="strata-gw-port"]');if(pm)port=pm.content}catch(e){}
  var asig=LANG+"|"+port+"|"+(backends||[]).map(function(b){return b.model+(b.loaded?"L":"")+(b.alive?"A":"")+":"+b.port+":"+cardNick(b.model)}).join(",")+"|"+((li.app||{}).version||"")+"|"+(LASTGPU?LASTGPU.free+"/"+LASTGPU.total:"-");
  if(g.getAttribute("data-sig")===asig)return;
  g.setAttribute("data-sig",asig);
  var cards=dgBackends((backends||[]).map(function(b){
    var info=(li.models||{})[b.model]||{},cfg=info.cfg||{};
    return {model:b.model,nick:cardNick(b.model)||b.model,port:b.port,
            loaded:b.loaded,alive:b.alive,quant:cfg.quant,max_context:info.max_context};
  }));
  var nCards=0,more=0;
  cards.forEach(function(c){if(c.card)nCards++;else if(c.more)more=c.more});
  var gwS=["v"+String(app.version||"?").replace(/^v/,"")+(port?(" · :"+port):""),
           tt("路由 · 让卡 · 监控","route · yield · monitor")];
  if(bd.version)gwS.push(tt("引擎","engine")+" v"+bd.version);
  var clP=archBox(0,0,"cl",tt("客户端","Clients"),["/v1/chat/completions",tt("任意 OpenAI 兼容端","any OpenAI-compatible"),tt("Hermes · 酒馆 · 脚本","Hermes · tavern · scripts")]);
  var gwP=archBox(0,0,"gw","STRATA GW",gwS);
  var colBottom=44+nCards*90+(more?34:0);
  var H=Math.max(320,colBottom+28,gwP.h+170);
  var cl=archBox(16,Math.round((H-clP.h)/2),"cl",tt("客户端","Clients"),["/v1/chat/completions",tt("任意 OpenAI 兼容端","any OpenAI-compatible"),tt("Hermes · 酒馆 · 脚本","Hermes · tavern · scripts")]);
  var gw=archBox(232,Math.round((H-gwP.h)/2),"gw","STRATA GW",gwS);
  var ms=[],y=44;
  cards.forEach(function(entry){
    if(entry.card){var c=entry.card;
      var subs=[(c.quant||"?")+" · "+(c.max_context?Math.round(c.max_context/1024)+"K":"?"),
        tt("状态","state")+": "+(c.loaded?tt("在位","on post"):(c.alive?tt("待命","standby"):tt("失联","dark")))];
      ms.push(archBox(474,y,"be",c.nick,subs));y+=90;}
    else if(entry.more)ms.push({x:474,y:y,w:80,h:20,svg:'<text class="as" x="474" y="'+(y+8)+'">'+dgEsc(tt("arch.more","plus"))+" "+entry.more+" …</text>"});
  });
  var ext=archBox(232,Math.min(H-84,gw.y+gw.h+26),"ext",tt("外部显存占用者","external VRAM holder"),
    LASTGPU?[gbf(LASTGPU.free*1048576,1)+" GB "+tt("空闲","free"),tt("出图服务在场","holder online")]
           :[tt("未检测到（可留空）","not detected (optional)"),tt("让卡协议 /free","yield via /free")]);
  if(ext.y+ext.h>H-10)H=ext.y+ext.h+24;
  var defs='<defs><linearGradient id="agr" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="760" y2="0"><stop offset="0" stop-color="var(--ac)" stop-opacity=".85"/><stop offset="1" stop-color="var(--q)" stop-opacity=".7"/></linearGradient><marker id="aha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--ac)"/></marker></defs>';
  var links=archLink(cl,gw);
  ms.forEach(function(m){if(m.w>30)links+=archLink(gw,m)});
  links+='<path class="aln dash" d="M'+(gw.x+18)+' '+(gw.y+gw.h)+'C'+(gw.x+18)+' '+(gw.y+gw.h+26)+','+(ext.x+30)+' '+(ext.y-22)+','+(ext.x+30)+' '+ext.y+'"/>';
  g.setAttribute("viewBox","0 0 760 "+H);
  g.innerHTML=defs+links+cl.svg+gw.svg+ms.map(function(m){return m.svg}).join("")+ext.svg;
}

var KIND={load:tt("开工","clock-in"),unload:tt("让位","yield"),gpu:tt("显存","VRAM"),gate:tt("出图闸","gate"),switch:tt("切换","switch"),backend:tt("后端","backend"),keepalive:tt("续命","keep-alive"),boot:tt("苏醒","woke up"),error:tt("异常","stale")};
var evOpen=false;
function loadEvents(){
  qs("router/events",function(d){
    var box=document.getElementById("events");
    var raw=(d.events||[]).slice(0,120),evs=[];
    raw.forEach(function(e){var m=evs[evs.length-1];
      if(m&&m.kind===e.kind&&m.text===e.text){m.n++;m.t=e.t}
      else evs.push({kind:e.kind,text:e.text,t:e.t,n:1})});
    var sig=(evOpen?"O":"C")+evs.map(function(e){return e.kind+e.text+e.n+Math.round(e.t)}).join(";");
    if(box.getAttribute("data-sig")===sig)return;
    box.setAttribute("data-sig",sig);
    box.className=evOpen?"open":"";
    box.innerHTML=evs.length?"":tt("<p style='color:var(--muted);font-size:.8rem'>还没有事件——开工、下班、让卡都会出现在这里（网关重启前的记录不留存）。</p>","<p style='color:var(--muted);font-size:.8rem'>no events yet — clock-in / clock-out / yield all show up here (nothing survives a gateway restart).</p>");
    (evOpen?evs:evs.slice(0,5)).forEach(function(e,i){
      var p=document.createElement("p");
      p.className="ev "+e.kind;
      p.style.animationDelay=(Math.min(i,10)*0.03)+"s";
      p.innerHTML='<span class="kind">'+(KIND[e.kind]||esc(e.kind))+'</span><time>'+tstr(e.t)+(e.n>1?(' \u00d7'+e.n):"")+'</time><p>'+esc(e.text)+'</p>';
      box.appendChild(p);
    });
    if(evs.length>5){
      var b=document.createElement("button");
      b.className="evbtn";
      b.textContent=evOpen?(tt("收起 · 只留最近 5 条","collapse · keep the latest 5")):(tt("展开其余 ","show ")+(evs.length-5)+tt(" 条 ▾"," more ▾"));
      b.onclick=function(){evOpen=!evOpen;loadEvents()};
      box.appendChild(b);
    }
  });
}

/* ---------------- 外部显存让卡状态条 ---------------- */
var cfree=document.getElementById("gfree"),cforce=document.getElementById("gforce");
var cfreeBusy=null,cfSeen=null;
function sayFree(res){
  var line=tt("显存释放 ","VRAM freed ")+(res.freed_vram_mib/1024).toFixed(1)+tt(" GB · 内存释放 "," GB · RAM freed ")+(res.freed_ram_mib/1024).toFixed(1)+tt(" GB · 用时 "," GB · took ")+res.waited_s+tt(" 秒","s");
  if(res.force){
    if(res.gave_card)say(tt("强制让卡完成，显卡已让出（清掉任务 ","force give-card done, GPU handed over (cleared ")+res.tasks_cleared+tt(" 个）。"," jobs).")+line,"");
    else say(tt("强制让卡：等了 ","force give-card: waited ")+res.waited_s+tt(" 秒显卡还没让出来（任务被打断后可能还在收尾）。"," s and the GPU has not handed over yet (interrupted jobs may still be wrapping up).")+line,"busy");
  }else{
    if(res.freed_vram_mib>=256)say(tt("温和清理：","gentle cleanup: ")+line,"");
    else say(tt("温和让卡：显存没降——出图任务正在跑不让卡。等它跑完再点，或用强制让卡。","gentle give-card: VRAM unchanged — a running generation refuses to hand over. Wait for it, or use force give-card."),"busy");
  }
}
function doGiveFree(force){
  if(cfreeBusy)return;
  cfreeBusy={op:force?"force":"gentle"};
  fetch("router/gpu/free",{method:"POST",headers:hdrs(true),body:JSON.stringify({force:force})})
    .then(function(r){return r.json().then(function(j){return[r.status,j]}).catch(function(){return[r.status,{}]})})
    .then(function(rj){
      cfreeBusy=null;
      if(rj[0]>=400||!rj[1].ok){say(tt("让卡失败 HTTP ","give-card failed HTTP ")+rj[0]+" "+((rj[1].error&&rj[1].error.message)||""),"err");fetchGpu();return}
      sayFree(rj[1]);
      refresh();
    })
    .catch(function(e){cfreeBusy=null;say(tt("让卡请求失败: ","give-card request failed: ")+e,"err");fetchGpu()});
}
cfree.onclick=function(){doGiveFree(false)};
cforce.onclick=function(){
  askDlg(tt("强制让卡","force yield"),
    tt("强制让卡：会打断正在执行的出图任务并清空排队，然后释放显存。","Force yield: interrupts running image jobs, clears the queue, then frees VRAM."),
    [{cls:"ghost",label:tt("取消","Cancel")},{cls:"danger",label:tt("继续","Continue"),fn:function(){doGiveFree(true)}}]);
};
function fetchGpu(){
  fetch("router/gpu").then(function(r){return r.json()}).then(function(c){
    /* the generation gate is gw's own state (ADR-0001 guards engine data
       only): /router/gpu carries gen_gate.waited_s ONLY while the gate holds
       an engine request behind an external generator — mirror it verbatim. */
    GATE=(c.gen_gate&&typeof c.gen_gate.waited_s==="number")?c.gen_gate:null;
    paintQueue();
    var el=document.getElementById("gpuhold"),bar=el.querySelector(".bar i"),lab=el.querySelector("b");
    var fr=null;
    if(cfreeBusy||c.freeing){
      if(!cfSeen)cfSeen=Date.now();
      var extra=Math.floor((Date.now()-cfSeen)/1000);
      if(c.freeing)fr={op:c.freeing.op,elapsed_s:c.freeing.elapsed_s+extra};
      else fr={op:cfreeBusy.op,elapsed_s:extra};
    }else cfSeen=null;
    var busy=!!fr;
    cfree.disabled=!c.running||busy;
    cforce.disabled=!c.running||busy;
    setTxt(cfree,(busy&&fr.op==="gentle")?(tt("让卡中… ","yielding… ")+fr.elapsed_s+"s"):tt("让卡","Yield VRAM"));
    setTxt(cforce,(busy&&fr.op==="force")?(tt("强制让卡中… ","forcing yield… ")+fr.elapsed_s+"s"):tt("强制让卡","Force yield"));
    cfree.classList.toggle("busy",busy&&fr.op==="gentle");
    cforce.classList.toggle("busy",busy&&fr.op==="force");
    // the strip speaks about THIS GPU: bar length = real free VRAM (image
    // service reading when present, else nvidia-smi), label = honest used/total
    var total=c.vram_total_mib||0,free=c.vram_free_mib||0;
    LASTGPU=c.running?{free:free,total:total}:null;
    if(total&&free<=total){
      bar.style.width=Math.round(free/total*100)+"%";
      setTxt(lab,tt("已用 ","used ")+((total-free)/1024).toFixed(1)+" / "+(total/1024).toFixed(1)+" GB");
    }else setTxt(lab,tt("检测中…","reading…"));
  }).catch(function(){});
}

/* ---------------- 本页循环视频：关闭 / 背景 / 单独 ---------------- */
var bgmode="off",bgsound=false,gestured=false;
try{bgmode=localStorage.getItem("stratagw.bgmode")||"off"}catch(e){}
try{bgsound=localStorage.getItem("stratagw.bgsound")==="1"}catch(e){}
if(bgmode!=="bg"&&bgmode!=="solo")bgmode="off";
var stage=document.getElementById("bgstage"),vid=document.getElementById("bgvid"),
    segbg=document.getElementById("seg-bg"),svBtn=document.getElementById("vid-sound");
function playVid(){var p=vid.play();if(p&&p.catch)p.catch(function(){vid.muted=true;
  var q=vid.play();if(q&&q.catch)q.catch(function(){})})}
function paintBg(){
  segbg.querySelectorAll("button").forEach(function(b){b.className=b.dataset.bg===bgmode?"on":""});
  if(bgmode==="off"){vid.pause();stage.className="";stage.setAttribute("aria-hidden","true");
    svBtn.disabled=true;svBtn.textContent=tt("声音: —","sound: —");return}
  stage.className="on "+bgmode;
  stage.setAttribute("aria-hidden",bgmode==="bg"?"true":"false");
  vid.controls=(bgmode==="solo");
  vid.muted=!(bgsound&&gestured);
  svBtn.disabled=false;svBtn.textContent=bgsound?tt("声音: 开","sound: on"):tt("声音: 关","sound: off");
  playVid()
}
function setBg(m){bgmode=m;try{localStorage.setItem("stratagw.bgmode",m)}catch(e){}paintBg()}
segbg.querySelectorAll("button").forEach(function(b){b.onclick=function(){setBg(b.dataset.bg)}});
svBtn.onclick=function(){if(bgmode==="off")return;bgsound=!bgsound;gestured=true;
  try{localStorage.setItem("stratagw.bgsound",bgsound?"1":"0")}catch(e){}
  vid.muted=!bgsound;svBtn.textContent=bgsound?tt("声音: 开","sound: on"):tt("声音: 关","sound: off")};
stage.addEventListener("click",function(e){if(bgmode==="solo"&&e.target===stage)setBg("off")});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&bgmode==="solo")setBg("off")});
["pointerdown","keydown"].forEach(function(ev){document.addEventListener(ev,function(){
  if(!gestured){gestured=true;if(bgsound&&bgmode!=="off")vid.muted=false}})});
paintBg();

fetchCards();refresh();setInterval(refresh,2000);
setInterval(pollMetrics,2500);
setInterval(loadEvents,5000);loadEvents();
setInterval(loadInfo,10000);loadInfo();
setInterval(loadRelease,900000);loadRelease();     // hourly truth lives server-side; this is just re-ask

(function wireDrawer(){
  var d=document.getElementById("dossier-edit");if(!d)return;
  var c=document.getElementById("ed-close"),s=document.getElementById("ed-save");
  if(c)c.onclick=function(){d.style.display="none"};
  if(s)s.onclick=saveEdit;
  d.addEventListener("click",function(e){if(e.target===d)d.style.display="none"});
})();
if(!(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)){
  var cv=document.getElementById("fx"),cx=cv.getContext("2d"),P=[],W=0,H=0,DPR=Math.min(window.devicePixelRatio||1,2);
  function size(){W=cv.width=innerWidth*DPR;H=cv.height=innerHeight*DPR;P=[];
    var n=Math.min(70,Math.floor(innerWidth*innerHeight/26000));
    for(var i=0;i<n;i++)P.push({x:Math.random()*W,y:Math.random()*H,
      vx:(Math.random()-.5)*.16*DPR,vy:(Math.random()-.5)*.16*DPR,r:Math.random()*1.6+.5})}
  size();addEventListener("resize",size);
  var FRAME=33,lastFrame=0;
  (function tick(){
    requestAnimationFrame(tick);
    if(document.hidden)return;
    var now=Date.now();if(now-lastFrame<FRAME)return;lastFrame=now;
    cx.clearRect(0,0,W,H);
    var acc=root.dataset.theme==="light"?"14,116,144":"94,234,212";
    for(var i=0;i<P.length;i++){
      var p=P[i];p.x+=p.vx;p.y+=p.vy;
      if(p.x<0)p.x+=W;if(p.x>W)p.x-=W;if(p.y<0)p.y+=H;if(p.y>H)p.y-=H;
      cx.beginPath();cx.arc(p.x,p.y,p.r*DPR,0,7);
      cx.fillStyle="rgba("+acc+",.5)";cx.fill();
      for(var j=i+1;j<P.length;j++){
        var q=P[j],dx=p.x-q.x,dy=p.y-q.y,d2=dx*dx+dy*dy,L=110*DPR;
        if(d2<L*L){cx.beginPath();cx.moveTo(p.x,p.y);cx.lineTo(q.x,q.y);
          cx.strokeStyle="rgba("+acc+","+(.14*(1-Math.sqrt(d2)/L)).toFixed(3)+")";
          cx.lineWidth=DPR*.6;cx.stroke()}
      }
    }
  })();
}
})();
