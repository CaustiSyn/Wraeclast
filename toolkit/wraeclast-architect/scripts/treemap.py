"""True node positions for the PoE passive tree from GGG's skilltree-export data.json."""
import json,math
import tree_ref as R
try:
    _d=json.load(open(R.DATA))      # PoE 1 tree export; PoE 2 trees bring their own T.pos
except OSError:
    _d={"constants":{"orbitRadii":[],"skillsPerOrbit":[]},"groups":{}}
RAD=_d["constants"]["orbitRadii"]; SPO=_d["constants"]["skillsPerOrbit"]
A16=[0,30,45,60,90,120,135,150,180,210,225,240,270,300,315,330]
A40=[0,10,20,30,40,45,50,60,70,80,90,100,110,120,130,135,140,150,160,170,180,190,200,210,220,225,230,240,250,260,270,280,290,300,310,315,320,330,340,350]
def ang(orbit,idx):
    n=SPO[orbit]
    if n==16: return math.radians(A16[idx])
    if n==40: return math.radians(A40[idx])
    return 2*math.pi*idx/n
def pos(T,i):
    n=T.n[i]; g=_d["groups"][str(n["group"])]
    r=RAD[n.get("orbit",0)]; a=ang(n.get("orbit",0),n.get("orbitIndex",0))
    return (g["x"]+r*math.sin(a), g["y"]-r*math.cos(a))
