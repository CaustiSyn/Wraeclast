import sys,re
p=sys.argv[1]; s=open(p,encoding="utf-8").read()
s=s.replace("<title>",'<meta charset="utf-8">\n<title>',1) if 'charset' not in s[:400] else s
s=re.sub(r"[^\x00-\x7f]",lambda m:"\\u%04x"%ord(m.group(0)),s)
open(p,"w",encoding="ascii").write(s)
print("non-ascii left:",len(re.findall(r"[^\x00-\x7f]",s)))
