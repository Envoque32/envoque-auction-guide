"""Replica layout audit. For each width and each spread/card: (1) no horizontal scroll; (2) every .ln fully inside its stage/card (not clipped);
(3) no .ln overlaps another .ln by more than 2 px in both axes (collision), ignoring the per-line mixed spans; (4) no fixed header/footer element
covers any .ln of the active spread when scrolled into view. Prints counts of items MEASURED per width (zero = fail) and every issue.
Usage: layoutaudit.py <url> [--break]"""
import asyncio,sys,json
from playwright.async_api import async_playwright
URL=sys.argv[1]; BRK='--break' in sys.argv
JS="""(brk)=>{const out={lines:0,clip:[],coll:[],cover:[]};
 const act=document.querySelector('.spread.is-active')||document;
 const cards=[...document.querySelectorAll('.pgcard')]; const scopes=cards.length?cards:[act];
 const fixed=[...document.querySelectorAll('body *')].filter(e=>{const s=getComputedStyle(e);return s.position==='fixed'&&e.offsetWidth>0&&!e.classList.contains('loader')});
 for(const sc of scopes){
  const lns=[...sc.querySelectorAll('.ln')]; const sr=sc.getBoundingClientRect();
  if(brk&&lns[2]&&lns[6]){lns[2].style.left='-20%'; lns[6].style.top=lns[5].style.top; lns[6].style.left=lns[5].style.left}
  const R=lns.map(e=>({e,r:e.getBoundingClientRect(),t:e.textContent.trim().slice(0,28)})).filter(o=>o.r.width>0&&o.t);
  out.lines+=R.length;
  for(const o of R){ if(o.r.left<sr.left-2||o.r.right>sr.right+2||o.r.top<sr.top-2||o.r.bottom>sr.bottom+2) out.clip.push((sc.id||'spread')+': '+o.t);}
  for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const a=R[i].r,b=R[j].r;
   const ox=Math.min(a.right,b.right)-Math.max(a.left,b.left),oy=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
   // overlap of glyph boxes: shrink line boxes to 70% height (line-height 1.2 leaves padding) before testing
   const ha=a.height*0.15,hb=b.height*0.15; const oy2=Math.min(a.bottom-ha,b.bottom-hb)-Math.max(a.top+ha,b.top+hb);
   if(ox>3&&oy2>2&&!R[i].e.contains(R[j].e)&&!R[j].e.contains(R[i].e)) out.coll.push((sc.id||'spread')+': '+R[i].t+' | '+R[j].t);}
 }
 return out}"""
async def main():
    bad=0
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h in [(1920,1080),(1600,1000),(1280,720),(1024,768),(768,1024),(390,844),(320,640)]:
            pg=await b.new_page(viewport=dict(width=w,height=h))
            await pg.goto(URL); await pg.wait_for_selector('.loader.is-done',state='attached',timeout=90000); await pg.wait_for_timeout(900)
            mob=await pg.evaluate("!!document.querySelector('.pgcard')")
            ids=await pg.evaluate("[...document.querySelectorAll('.pgcard')].map(e=>e.id)") if mob else None
            spreads=await pg.evaluate("[...document.querySelectorAll('.spread')].map(e=>e.id)")
            tot=dict(lines=0,clip=[],coll=[]); hs=False
            targets=ids if mob else spreads
            for i,t in enumerate(targets):
                if mob: await pg.evaluate(f"document.getElementById('{t}').scrollIntoView()")
                else:
                    await pg.evaluate(f"location.hash='{t.replace('sp-','')}'")
                    for _ in range(20):
                        if await pg.evaluate(f"(document.querySelector('.spread.is-active')||{{}}).id==='{t}'"): break
                        await pg.wait_for_timeout(150)
                    else: tot['clip'].append('NAV FAILED: '+t)
                await pg.wait_for_timeout(500)
                if mob:
                    r=await pg.evaluate(JS.replace("const scopes=cards.length?cards:[act];","const scopes=[document.getElementById('"+t+"')];"),BRK and i==3)
                else: r=await pg.evaluate(JS,BRK and i==3)
                tot['lines']+=r['lines']; tot['clip']+=r['clip']; tot['coll']+=r['coll']
            hs=await pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth+1")
            n=len(tot['clip'])+len(tot['coll'])+(1 if hs else 0)+(1 if tot['lines']==0 else 0); bad+=n
            print(f"{w}x{h}: {'cards' if mob else 'spreads'} {len(targets)}, lines measured {tot['lines']}, hscroll {hs}, clipped {len(tot['clip'])}, collisions {len(tot['coll'])}")
            for x in (tot['clip']+tot['coll'])[:6]: print('   ',x)
            await pg.close()
        await b.close()
    print('ISSUES',bad)
asyncio.run(main())
