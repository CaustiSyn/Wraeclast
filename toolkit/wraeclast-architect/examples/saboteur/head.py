import sys,json,copy,zlib,base64,re
SP="/tmp/claude-0/-home-claude/9e174a79-0449-5632-a34d-cd4658b4b48c/scratchpad"
sys.path.insert(0,SP+"/merged/s")
import tree_ref as R, treewalk as TW
from xml.sax.saxutils import quoteattr
T=R.Tree()
base=json.load(open(SP+"/r6/scion/build.json"))   # class-agnostic campaign text and detour wording
TG=["Saboteur","Blast Waves","Elemental Focus","Blood Drinker","Successive Detonations","Reflexes","Heart of Oak","Devastating Devices","Inveterate","Destructive Apparatus","Efficient Explosives","Doom Cast","Throatseeker","Revenge of the Hunted","Survivalist","Cruel Preparation","Explosive Elements","Heartseeker"]
order=T.plan("shadow",TG,keep_order=True); rows=R.route_info(T,"shadow",order)
lvl={i:R.level_for_points(k) for k,i,_,_,_ in rows}
kn=[(k,i,nm,kd,p) for k,i,nm,kd,p in rows if kd in "KN"]
st=T.start["shadow"]; par={i:p for _,i,_,_,p in rows}
def anc(i):
    p=par.get(i)
    while p is not None and p!=st and T.kind(p) not in "KN": p=par.get(p)
    return p
pos={i:R.xy(T,i) for _,i,_,_,_ in kn}; pos[st]=R.xy(T,st)
xs=[p[0] for p in pos.values()]; ys=[p[1] for p in pos.values()]
nx=lambda v:6+(v-min(xs))/(max(xs)-min(xs) or 1)*82
ny=lambda v:6+(v-min(ys))/(max(ys)-min(ys) or 1)*36
stats=lambda i:" / ".join(T.n[i].get("stats",[]))