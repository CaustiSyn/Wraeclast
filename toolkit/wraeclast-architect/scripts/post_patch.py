import sys
f=sys.argv[1]; s=open(f).read()
old='window.addEventListener("hashchange",function(){render();window.scrollTo(0,0);});'
new='''window.addEventListener("hashchange",function(){render();
  /* land on the new tab's content, just under the sticky bar, so a tap visibly changes the screen on phones */
  var bar=document.querySelector(".bar"),pg=document.getElementById("page");
  var y=pg?pg.getBoundingClientRect().top+window.pageYOffset-(bar?bar.offsetHeight:0)-4:0;
  window.scrollTo(0,Math.max(0,Math.round(y)));});'''
assert s.count(old)==1; s=s.replace(old,new,1); open(f,'w').write(s); print("OK    post-patched",f)
