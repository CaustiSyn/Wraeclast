#!/usr/bin/env python3
"""Convert a Path of Building 2 TreeData/<ver>/tree.lua into the tree.json layout that poe2_data.py --snapshot reads.

Usage: pob2_tree_lua2json.py TreeData/1_0/tree.lua TreeData/1_0/tree.json
Needs lupa (pip install lupa). From 1.0 Path of Building 2 ships the tree as tree.lua only. Groups become a list indexed
from group 1 (with null for missing ids) and empty Lua tables become empty lists, as in Path of Building's own tree.json.
Checked on 0.5: tree_compact() of the converted file equals tree_compact() of Path of Building's 0.5 tree.json.
"""
import sys,json
from lupa import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
t=lua.execute(open(sys.argv[1],encoding='utf-8').read())
def conv(o):
    if hasattr(o,'items'):
        ks=list(o.keys())
        if not ks: return []
        if all(isinstance(k,int) for k in ks) and sorted(ks)==list(range(1,len(ks)+1)):
            return [conv(o[k]) for k in sorted(ks)]
        return {str(k):conv(v) for k,v in o.items()}
    return o
d=conv(t)
g=t['groups']; mx=max(g.keys())
d['groups']=[conv(g[i]) if g[i] is not None else None for i in range(1,mx+1)]
json.dump(d,open(sys.argv[2],'w'),separators=(',',':'))
