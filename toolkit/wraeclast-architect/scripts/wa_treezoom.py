#!/usr/bin/env python3
"""Passive tree map you can explore: zoom, pan and node tooltips (toolkit v5.26).

  python wa_treezoom.py guide.html [build.json]

Adds to the Passive Tree tab's map (wa_extras.py's viewer, which shows one leg of the route at a time):
  * mouse wheel zooms around the pointer, drag pans, pinch zooms and one-finger drag pans on phones;
  * + / - / Reset buttons on the map (Reset goes back to the leg's own view; Close and All also reset);
  * a tap or click on the small overview map moves the big map there;
  * hovering any node of the tree (a tap on phones) shows its name and stats; route nodes also show their step, leg and level.
After a zoom or pan the map is drawn again for the new view, so labels, line widths and node sizes stay readable at every zoom.

With build.json, the guide also gets a compact table of every node on the tree (name and stats, from the tree export for PoE 1 and the
PoE 2 game-data snapshot for PoE 2), keyed by the node positions the map already draws, so nodes off the route have tooltips too.
Without it (or when the tree data is not on this machine) only route nodes have tooltips.

The script and style blocks are marked and replaced on every run, so build_app.py refreshes old guides; the node table is replaced too.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wa_art

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MARK = "wa-treezoom"
JS_START, JS_END = "/* %s:start */" % MARK, "/* %s:end */" % MARK
ROUTER = "/* ---------- routing and events ---------- */"
DATA_RE = re.compile(r'<script id="tree-nodes" type="application/json">.*?</script>\n?', re.S)
CSS_RE = re.compile(r'\n?<style id="%s-css">.*?</style>\n?' % MARK, re.S)

CSS = """<style id="wa-treezoom-css">
.tmwrap svg.tm:not(.tm-mini){touch-action:none;cursor:grab;-webkit-user-select:none;user-select:none}
.tmwrap svg.tm.tz-drag{cursor:grabbing}
.tmwrap svg.tm-mini{cursor:pointer;touch-action:manipulation}
.tm-d{stroke-width:calc(30px * var(--tz,1))}.tm-n2{stroke-width:calc(52px * var(--tz,1))}
.tm-k{stroke-width:calc(78px * var(--tz,1))}.tm-j{stroke-width:calc(48px * var(--tz,1))}.tm-e{stroke-width:calc(7px * var(--tz,1))}
.tz-ctl{position:absolute;left:8px;bottom:8px;display:flex;gap:4px;z-index:2}
.tz-ctl .btn{min-width:36px;min-height:36px;padding:4px 10px;font-size:1.05rem;line-height:1;background:var(--panel);opacity:.95}
.tz-hint{font-size:.85rem;margin:-2px 0 6px}
.tz-tip{position:fixed;z-index:60;max-width:300px;pointer-events:none;background:var(--panel);color:var(--fg);border:2px solid var(--line2);
 border-radius:6px;padding:7px 10px;font-size:.85rem;line-height:1.35;box-shadow:0 6px 18px rgba(0,0,0,.45)}
.tz-tip[hidden]{display:none}.tz-tip .tz-ic{float:right;margin:0 0 4px 8px;background-repeat:no-repeat;border-radius:4px}
.tz-tip b{color:var(--head);display:block;margin-bottom:2px}.tz-tip .tz-k{color:var(--dim);font-size:.75rem;text-transform:uppercase;letter-spacing:.04em}
.tz-tip ul{margin:3px 0 0;padding-left:16px}.tz-tip .tz-r{color:var(--accent);margin-top:4px}
.tm .tz-hl{fill:none;stroke:var(--fg);pointer-events:none}
@media (max-width:600px){.tz-tip{max-width:78vw}}
</style>
"""

JS = r"""/* wa-treezoom:start */
/* passive tree map: wheel and pinch zoom, drag pan, + / - / Reset, tooltips for every node (wa_treezoom.py) */
(function(){
var TZ={v:null,nodes:null,grid:null,tip:null,pin:null},ND=null;
try{var nd=document.getElementById("tree-nodes");if(nd)ND=JSON.parse(nd.textContent);}catch(x){ND=null;}
function walk(){return B.tree&&B.tree.walk;}
function key(W,zoom){return tmCur(W)+"|"+zoom+"|"+tmAsp();}
var baseVb=tmVb,baseSvg=tmSvg;
/* zoomed far out, the Close view's big numbered markers would merge: draw the route like the All view instead */
tmSvg=function(W,vb,cur,opt){if(opt&&opt.detail&&vb[2]/tmPw()>9){opt.detail=false;}return baseSvg(W,vb,cur,opt);};
tmVb=function(W,L,zoom){var b=baseVb(W,L,zoom);if(TZ.v&&TZ.v.key===key(W,zoom))return TZ.v.vb.slice();return b;};
function lim(W){var bd=W.bounds||[W.start[0]-12000,W.start[1]-12000,W.start[0]+12000,W.start[1]+12000];return{min:Math.max(300,tmPw()*0.8),max:Math.max(bd[2]-bd[0],(bd[3]-bd[1])/tmAsp())*1.15,b:bd};}
function clampVb(W,vb){
  var L=lim(W),asp=vb[3]/vb[2],w=Math.max(L.min,Math.min(L.max,vb[2])),h=w*asp,cx=vb[0]+vb[2]/2,cy=vb[1]+vb[3]/2,b=L.b;
  cx=Math.max(b[0]-w*0.3,Math.min(b[2]+w*0.3,cx));cy=Math.max(b[1]-h*0.3,Math.min(b[3]+h*0.3,cy));
  return[cx-w/2,cy-h/2,w,h];
}
function main(){return document.querySelector(".tmwrap svg.tm:not(.tm-mini)");}
function getVb(s){return s.getAttribute("viewBox").split(/[ ,]+/).map(Number);}
function setVb(s,vb){
  s.setAttribute("viewBox",vb.map(function(v){return Math.round(v);}).join(" "));
  var r=document.querySelector(".tmwrap .tm-mini .tm-vp");if(r){r.setAttribute("x",Math.round(vb[0]));r.setAttribute("y",Math.round(vb[1]));r.setAttribute("width",Math.round(vb[2]));r.setAttribute("height",Math.round(vb[3]));}
  scale(s,vb);hideTip();
}
function scale(s,vb){var u=vb[2]/Math.max(1,s.getBoundingClientRect().width||tmPw());s.style.setProperty("--tz",Math.max(1,u/7).toFixed(3));}
function world(s,cx,cy){var r=s.getBoundingClientRect(),vb=getVb(s);return[vb[0]+(cx-r.left)/r.width*vb[2],vb[1]+(cy-r.top)/r.height*vb[3]];}
var settleT=0;
function settle(now){clearTimeout(settleT);settleT=setTimeout(redraw,now?0:220);}
function redraw(){
  var W=walk(),s=main();if(!W||!s)return;
  TZ.v={key:key(W,TM.zoom),vb:getVb(s)};
  var wrap=s.parentNode,t=document.createElement("div");t.innerHTML=tmViewer(W);
  var nw=t.querySelector(".tmwrap");if(nw){wrap.parentNode.replaceChild(nw,wrap);enhance();}
}
function zoomAt(s,f,cx,cy){
  var W=walk(),vb=getVb(s),r=s.getBoundingClientRect();
  if(cx==null){cx=r.left+r.width/2;cy=r.top+r.height/2;}
  var p=world(s,cx,cy),nw=vb[2]*f,nh=vb[3]*f,fx=(cx-r.left)/r.width,fy=(cy-r.top)/r.height;
  setVb(s,clampVb(W,[p[0]-fx*nw,p[1]-fy*nh,nw,nh]));settle();
}
function index(){
  if(TZ.grid)return;var W=walk(),g={},list=[],rs={};
  (W.steps||[]).forEach(function(x){rs[x.x+"|"+x.y]=x;});
  if(ND&&ND.p){for(var i=0;i<ND.p.length;i+=3){var s=ND.s[ND.p[i+2]];list.push({x:ND.p[i],y:ND.p[i+1],name:s[0],stats:s[1],k:s[2]||"",ic:s[3]||null});}}
  var have={};list.forEach(function(n){have[n.x+"|"+n.y]=1;});
  (W.steps||[]).forEach(function(x){if(!have[x.x+"|"+x.y])list.push({x:x.x,y:x.y,name:x.name,stats:x.stats||[],k:x.kind});});
  list.forEach(function(n){n.step=rs[n.x+"|"+n.y]||null;var k=Math.floor(n.x/400)+"|"+Math.floor(n.y/400);(g[k]=g[k]||[]).push(n);});
  TZ.grid=g;
}
function near(x,y,rad){
  index();var best=null,bd=rad*rad,gx=Math.floor(x/400),gy=Math.floor(y/400),R=Math.ceil(rad/400);
  for(var i=gx-R;i<=gx+R;i++)for(var j=gy-R;j<=gy+R;j++)(TZ.grid[i+"|"+j]||[]).forEach(function(n){var d=(n.x-x)*(n.x-x)+(n.y-y)*(n.y-y);if(d<bd){bd=d;best=n;}});
  var W=walk(),sp=W.start,ds=(sp[0]-x)*(sp[0]-x)+(sp[1]-y)*(sp[1]-y);
  if(ds<bd&&ds<rad*rad*4)best={x:sp[0],y:sp[1],name:(W.startName||"Class")+" start",stats:["Where your character starts on the tree."],k:"start"};
  return best;
}
function kindName(k){return k==="keystone"||k==="K"?"Keystone":k==="notable"||k==="N"?"Notable":k==="jewel"||k==="J"?"Jewel socket":k==="start"?"Class start":"Passive";}
function tipHtml(n){
  var st=n.stats&&n.stats.length?"<ul>"+n.stats.map(function(t){return"<li>"+esc(t)+"</li>";}).join("")+"</ul>":(n.k==="jewel"||n.k==="J"?"<div>Socket for a jewel</div>":"");
  var r=n.step?'<div class="tz-r">Route step '+n.step.n+" &middot; leg "+n.step.leg+" &middot; level "+n.step.level+(n.step.level<=S.level?" (taken)":"")+"</div>":"";
  var pic=n.ic?'<span class="tz-ic" style="width:'+n.ic[2]+"px;height:"+n.ic[2]+"px;background:url(../assets/passives/poe2.webp) -"+n.ic[0]+"px -"+n.ic[1]+'px"></span>':"";
  return pic+'<span class="tz-k">'+kindName(n.k)+"</span><b>"+esc(n.name||"Passive")+"</b>"+st+r;
}
function hideTip(){if(TZ.tip)TZ.tip.hidden=true;TZ.pin=null;var h=document.querySelector(".tm .tz-hl");if(h)h.parentNode.removeChild(h);}
function showTip(s,n,cx,cy,touch){
  if(!TZ.tip){TZ.tip=document.createElement("div");TZ.tip.className="tz-tip";TZ.tip.setAttribute("role","tooltip");document.body.appendChild(TZ.tip);}
  var t=TZ.tip;t.innerHTML=tipHtml(n);t.hidden=false;
  var w=t.offsetWidth,h=t.offsetHeight,vw=window.innerWidth,vh=window.innerHeight,x=cx+14,y=cy+14;
  if(touch){x=Math.max(6,Math.min(vw-w-6,cx-w/2));y=cy-h-28;if(y<6)y=cy+28;}
  else{if(x+w>vw-6)x=Math.max(6,cx-w-14);if(y+h>vh-6)y=Math.max(6,cy-h-14);}
  t.style.left=x+"px";t.style.top=y+"px";
  var hl=s.querySelector(".tz-hl"),vb=getVb(s),u=vb[2]/Math.max(1,s.getBoundingClientRect().width);
  if(!hl){hl=document.createElementNS("http://www.w3.org/2000/svg","circle");hl.setAttribute("class","tz-hl");s.appendChild(hl);}
  hl.setAttribute("cx",n.x);hl.setAttribute("cy",n.y);hl.setAttribute("r",Math.max(40,u*12));hl.setAttribute("stroke-width",Math.max(6,u*2));
}
function hover(s,cx,cy,pin){
  var vb=getVb(s),u=vb[2]/Math.max(1,s.getBoundingClientRect().width),p=world(s,cx,cy),n=near(p[0],p[1],Math.max(45,u*(pin?22:14)));
  if(n){showTip(s,n,cx,cy,pin);TZ.pin=pin?n:null;}else hideTip();
}
function enhance(){
  var s=main(),W=walk();if(!s||!W||s.dataset.tz)return;s.dataset.tz="1";
  [].forEach.call(document.querySelectorAll(".tmwrap svg.tm title"),function(t){t.parentNode.removeChild(t);});
  s.setAttribute("tabindex","0");
  s.setAttribute("aria-label",s.getAttribute("aria-label")+". Scroll or pinch to zoom, drag to move, plus and minus keys zoom, arrow keys move.");
  scale(s,getVb(s));
  var wrap=s.parentNode,c=document.createElement("div");c.className="tz-ctl";
  c.innerHTML='<button class="btn" type="button" data-tz-btn="in" aria-label="Zoom in" title="Zoom in">+</button><button class="btn" type="button" data-tz-btn="out" aria-label="Zoom out" title="Zoom out">&minus;</button><button class="btn" type="button" data-tz-btn="reset" title="Back to this leg\'s view">Reset</button>';
  wrap.appendChild(c);
  if(!document.querySelector(".tz-hint")){var hp=document.createElement("p");hp.className="muted tz-hint";hp.textContent=(window.matchMedia&&matchMedia("(hover:none)").matches?"Pinch to zoom, drag to move, tap a node to see what it is.":"Scroll to zoom, drag to move, hover a node to see what it is.");wrap.parentNode.insertBefore(hp,wrap);}
  var P={},start=null,moved=false;
  function pts(){return Object.keys(P).map(function(k){return P[k];});}
  function snap(){var a=pts(),vb=getVb(s);start={vb:vb,a:a.map(function(p){return{x:p.x,y:p.y};})};moved=false;}
  s.addEventListener("wheel",function(e){e.preventDefault();var f=Math.pow(1.0015,e.deltaMode===1?e.deltaY*33:e.deltaMode===2?e.deltaY*400:e.deltaY);zoomAt(s,Math.max(0.5,Math.min(2,f)),e.clientX,e.clientY);},{passive:false});
  s.addEventListener("pointerdown",function(e){if(e.button&&e.button!==0)return;P[e.pointerId]={x:e.clientX,y:e.clientY};try{s.setPointerCapture(e.pointerId);}catch(x){}snap();});
  s.addEventListener("pointermove",function(e){
    if(!P[e.pointerId]){if(e.pointerType==="mouse"&&!TZ.pin)hover(s,e.clientX,e.clientY);return;}
    P[e.pointerId]={x:e.clientX,y:e.clientY};var a=pts(),r=s.getBoundingClientRect(),vb=start.vb,k=vb[2]/r.width;
    if(a.length===1){var dx=a[0].x-start.a[0].x,dy=a[0].y-start.a[0].y;if(!moved&&dx*dx+dy*dy<36)return;moved=true;s.classList.add("tz-drag");hideTip();setVb(s,clampVb(walk(),[vb[0]-dx*k,vb[1]-dy*k,vb[2],vb[3]]));}
    else if(a.length>=2&&start.a.length>=2){
      moved=true;hideTip();
      var d0=Math.hypot(start.a[0].x-start.a[1].x,start.a[0].y-start.a[1].y)||1,d1=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y)||1,f=d0/d1;
      var m0x=(start.a[0].x+start.a[1].x)/2,m0y=(start.a[0].y+start.a[1].y)/2,m1x=(a[0].x+a[1].x)/2,m1y=(a[0].y+a[1].y)/2;
      var wx=vb[0]+(m0x-r.left)*k,wy=vb[1]+(m0y-r.top)*k,nw=vb[2]*f,nh=vb[3]*f,nk=nw/r.width;
      setVb(s,clampVb(walk(),[wx-(m1x-r.left)*nk,wy-(m1y-r.top)*nk,nw,nh]));
    }
  });
  function up(e){
    if(!P[e.pointerId])return;delete P[e.pointerId];s.classList.remove("tz-drag");
    if(moved){if(!pts().length)settle();else snap();return;}
    if(!pts().length&&e.type==="pointerup"&&e.pointerType!=="mouse"){var was=TZ.pin;hover(s,e.clientX,e.clientY,true);if(was&&TZ.pin===was)hideTip();}
  }
  s.addEventListener("pointerup",up);s.addEventListener("pointercancel",up);
  s.addEventListener("pointerleave",function(e){if(e.pointerType==="mouse"&&!P[e.pointerId]&&!TZ.pin)hideTip();});
  s.addEventListener("dblclick",function(e){e.preventDefault();zoomAt(s,0.5,e.clientX,e.clientY);});
  s.addEventListener("keydown",function(e){
    var vb=getVb(s),m=vb[2]*0.12,d={ArrowLeft:[-m,0],ArrowRight:[m,0],ArrowUp:[0,-m],ArrowDown:[0,m]}[e.key];
    if(e.key==="+"||e.key==="="){e.preventDefault();zoomAt(s,0.8);}
    else if(e.key==="-"||e.key==="_"){e.preventDefault();zoomAt(s,1.25);}
    else if(e.key==="0"){e.preventDefault();TZ.v=null;render();}
    else if(d){e.preventDefault();setVb(s,clampVb(walk(),[vb[0]+d[0],vb[1]+d[1],vb[2],vb[3]]));settle();}
  });
  var mini=wrap.querySelector(".tm-mini");
  if(mini)mini.addEventListener("click",function(e){e.stopPropagation();var p=world(mini,e.clientX,e.clientY),vb=getVb(s);setVb(s,clampVb(walk(),[p[0]-vb[2]/2,p[1]-vb[3]/2,vb[2],vb[3]]));settle(true);});
}
document.addEventListener("click",function(e){
  var b=e.target.closest&&e.target.closest("[data-tz-btn]");
  if(b){var s=main();if(!s)return;var a=b.getAttribute("data-tz-btn");if(a==="reset"){TZ.v=null;hideTip();render();}else zoomAt(s,a==="in"?0.7:1/0.7);return;}
  if(TZ.pin&&!(e.target.closest&&e.target.closest(".tmwrap")))hideTip();
});
/* Close and All, the level slider and the leg buttons go back to the leg's own view (capture: before the viewer's own handler redraws) */
document.addEventListener("click",function(e){if(e.target.closest&&e.target.closest("[data-tm-zoom],[data-tm-lvl]"))TZ.v=null;},true);
window.addEventListener("scroll",function(){if(TZ.tip&&!TZ.tip.hidden)hideTip();},{passive:true});
window.addEventListener("resize",function(){TZ.v=null;});
new MutationObserver(function(){if(main()&&!main().dataset.tz)enhance();else if(!main())hideTip();}).observe(document.getElementById("page"),{childList:true,subtree:true});
})();
/* wa-treezoom:end */
"""


def node_table(build):
    """Every drawn node of the build's tree as {"s": [[name, stats, kind]...], "p": [x, y, si, ...]}, or None without tree data."""
    game = (build.get("meta") or {}).get("game")
    W = (build.get("tree") or {}).get("walk") or {}
    bg = W.get("bg") or {}
    drawn = set()
    for k in ("s", "n", "k", "j"):
        drawn.update((int(a), int(b)) for a, b in re.findall(r"M(-?\d+) (-?\d+)h0", bg.get(k, "")))
    if not drawn:
        return None, "no tree.walk background in the build"
    try:
        if game == "poe2":
            import tree_ref2
            T = tree_ref2.for_build(build)
            pos = T.pos
        else:
            import tree_ref, treemap
            if not os.path.exists(tree_ref.DATA):
                return None, "PoE 1 tree export not found (set WA_TREE)"
            T = tree_ref.Tree()
            pos = lambda i: treemap.pos(T, i)
    except Exception as e:  # tree data missing on this machine: tooltips fall back to the route nodes
        return None, "tree data not available (%s)" % e
    strs, si, flat, seen = [], {}, [], set()
    icons = wa_art.node_icons("poe2") if game == "poe2" else {}
    for i, n in sorted(T.n.items()):
        if "group" not in n or n.get("ascendancyName") or n.get("isMastery"):
            continue
        x, y = (round(v) for v in pos(i))
        if (x, y) not in drawn or (x, y) in seen:
            continue
        seen.add((x, y))
        kind = "K" if n.get("isKeystone") else "N" if n.get("isNotable") else "J" if n.get("isJewelSocket") else ""
        row = [n.get("name", ""), list(n.get("stats", []) or [])] + ([kind] if kind else [])
        ic = icons.get(str(i))
        if ic:
            row = row[:2] + [kind] + [ic]  # [name, stats, kind or "", [x, y, size] on the passive icon sheet]
        k = json.dumps(row)
        if k not in si:
            si[k] = len(strs)
            strs.append(row)
        flat += [x, y, si[k]]
    if len(seen) < 0.9 * len(drawn):
        return None, "tree data matches only %d of %d drawn nodes (different tree version?)" % (len(seen), len(drawn))
    return {"s": strs, "p": flat}, "%d of %d drawn nodes" % (len(seen), len(drawn))


def patch_guide(page, build=None):
    """Add or refresh the zoom, pan and tooltip code (and, with a build, the node table). Pages without the tree viewer are unchanged."""
    if "function tmViewer(" not in page:
        return page, None
    page = re.sub(re.escape(JS_START) + r".*?" + re.escape(JS_END) + r"\n?", "", page, flags=re.S)
    page = CSS_RE.sub("", page)
    if page.count(ROUTER) != 1:
        raise ValueError("guide template changed: expected one routing marker, found %d" % page.count(ROUTER))
    page = page.replace(ROUTER, JS + ROUTER)
    i = page.find("</style>")
    if i < 0:
        raise ValueError("guide has no style element")
    page = page[:i + 8] + "\n" + CSS + page[i + 8:]
    note = None
    if build is not None:
        table, note = node_table(build)
        if table:
            page = DATA_RE.sub("", page)
            blob = json.dumps(table, separators=(",", ":")).replace("</", "<\\/")
            j = page.find('<script id="build-data"')
            if j < 0:
                raise ValueError("guide has no build-data script")
            page = page[:j] + '<script id="tree-nodes" type="application/json">' + blob + "</script>\n" + page[j:]
            note = "node tooltips: " + note
        else:
            note = "WARN  no node table, tooltips on route nodes only: " + note
    return page, note


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    p = sys.argv[1]
    build = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) == 3 else None
    try:
        page, note = patch_guide(open(p, encoding="utf-8").read(), build)
    except ValueError as e:
        sys.exit("ERROR " + str(e))
    open(p, "w", encoding="utf-8").write(page)
    if note and note.startswith("WARN"):
        print(note)
    print("OK    tree map zoom, pan and tooltips in", p + (" (" + note + ")" if note and not note.startswith("WARN") else ""))


if __name__ == "__main__":
    main()
