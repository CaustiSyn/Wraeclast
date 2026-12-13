"""Walk data for the passive tree tab: every allocated step with true tree position, grouped into legs."""
import math
import tree_ref as R, treemap as M
DIRS=["up","up and to the right","right","down and to the right","down","down and to the left","left","up and to the left"]
ARROW=["\u2191","\u2197","\u2192","\u2198","\u2193","\u2199","\u2190","\u2196"]
def bearing(dx,dy):
    a=math.degrees(math.atan2(dx,-dy))%360
    return int(((a+22.5)%360)//45)
def region(dx,dy):
    d=math.hypot(dx,dy)
    dist="right next to your start" if d<1200 else "a short way from your start" if d<3000 else "a fair way from your start" if d<6000 else "far from your start"
    if d<1200: return dist
    return dist+", "+DIRS[bearing(dx,dy)]
def build(T,cls,TG,order,level_for_points):
    st=T.start[cls]
    rows=R.route_info(T,cls,order)
    P={}
    for i,n in T.n.items():
        if "group" in n and not n.get("ascendancyName") and not n.get("isMastery"): P[i]=T.pos(i) if hasattr(T,"pos") else M.pos(T,i)
    sx,sy=P[st]
    step_of={st:0}; steps=[]
    for k,i,nm,kd,par in rows:
        step_of[i]=k
        n=T.n[i]; x,y=P[i]
        kind="jewel" if n.get("isJewelSocket") else {"K":"keystone","N":"notable"}.get(kd,"small")
        steps.append({"n":k,"id":i,"name":nm,"kind":kind,"x":round(x),"y":round(y),"stats":n.get("stats",[]),"level":level_for_points(k),"from":step_of.get(par,0)})
    # legs: slices of the order that end at each requested target
    legs=[]; p=0; pos=lambda j:(P[order[j]])
    for t in TG:
        ids=set(T.ids(t) if isinstance(t,str) else [t])
        k=next((j for j in range(p,len(order)) if order[j] in ids),None)
        if k is None: continue
        sl=list(range(p,k+1)); p=k+1
        ss=[j+1 for j in sl]
        first=steps[ss[0]-1]
        tgt=steps[ss[-1]-1]
        legs.append({"i":len(legs)+1,"target":tgt["name"],"kind":tgt["kind"],"steps":ss,"from":first["from"],
                     "lv":[steps[ss[0]-1]["level"],steps[ss[-1]-1]["level"]],
                     "region":region(tgt["x"]-sx,tgt["y"]-sy)})
    assert p==len(order),("legs do not cover the route",p,len(order))
    for L in legs:
        for s in L["steps"]: steps[s-1]["leg"]=L["i"]
    # background
    xs=[v[0] for v in P.values()]; ys=[v[1] for v in P.values()]
    dots={0:[],1:[],2:[],3:[]}
    for i,(x,y) in P.items():
        n=T.n[i]
        k=2 if n.get("isKeystone") else 1 if n.get("isNotable") else 3 if n.get("isJewelSocket") else 0
        dots[k].append("M%d %dh0"%(round(x),round(y)))
    edges=[]
    for i,a in T.adj.items():
        if i not in P: continue
        for j in a:
            if j in P and i<j: edges.append("M%d %dL%d %d"%(round(P[i][0]),round(P[i][1]),round(P[j][0]),round(P[j][1])))
    return {"startName":cls.capitalize(),"start":[round(sx),round(sy)],"bounds":[round(min(xs)),round(min(ys)),round(max(xs)),round(max(ys))],
            "bg":{"e":"".join(edges),"s":"".join(dots[0]),"n":"".join(dots[1]),"k":"".join(dots[2]),"j":"".join(dots[3])},
            "steps":steps,"legs":legs}
