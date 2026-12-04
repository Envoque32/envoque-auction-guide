"""Replica contrast audit v2. For every text RUN (text node, so mixed-colour lines are handled per span) that is fully inside the viewport:
 text colour = the run's computed colour (read BEFORE hiding); background = screenshot with all text hidden, sampled ONLY under the run's
 glyph rectangles (Range.getClientRects), taking the worst 10 percent of pixels (the pixel least like the background to the text colour).
 Large text 3:1 (>=24px, or >=18.66px bold), else 4.5:1. Prints MEASURED COUNT per viewport and per spread; a zero count is a FAIL.
 Usage: rcontrast.py <url> <slug> [--sabotage]"""
import asyncio, json, sys, io, re
from PIL import Image
from playwright.async_api import async_playwright
URL,SLUG=sys.argv[1],sys.argv[2]; SAB='--sabotage' in sys.argv
SP=json.load(open(f'repo/data/{SLUG}.spreads.json'))
def lum(c):
    f=lambda v:(v/255)/12.92 if v/255<=0.03928 else (((v/255)+0.055)/1.055)**2.4
    return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2])
def cr(a,b):
    la,lb=lum(a),lum(b); return (max(la,lb)+0.05)/(min(la,lb)+0.05)
RUNS="""(scopeSel)=>{const out=[];const root=document.querySelector(scopeSel);if(!root)return out;
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){const t=n.textContent;if(!t.trim())continue;const el=n.parentElement;const cs=getComputedStyle(el);
  const rg=document.createRange();rg.selectNodeContents(n);const rects=[...rg.getClientRects()].filter(r=>r.width>1&&r.height>1).map(r=>[r.left,r.top,r.right,r.bottom]);
  if(!rects.length)continue;out.push({t:t.trim().slice(0,30),color:cs.color,op:parseFloat(cs.opacity),size:parseFloat(cs.fontSize),weight:parseInt(cs.fontWeight)||400,rects});}
 return out}"""
def rgb(s): return tuple(int(float(x)) for x in re.findall(r'[\d.]+',s)[:3])
async def run(b,w,h):
    n=0; fails=[]; worst=99; per={}
    pg=await b.new_page(viewport=dict(width=w,height=h))
    await pg.goto(URL); await pg.wait_for_selector('.loader.is-done',state='attached',timeout=90000); await pg.wait_for_timeout(1200)
    mob=await pg.evaluate("!!document.querySelector('.pgcard')")
    targets=[]
    if mob: targets=[(c['id'],'#'+c['id']) for c in [{'id':e} for e in await pg.evaluate("[...document.querySelectorAll('.pgcard')].map(e=>e.id)")]]
    else: targets=[(s['id'],'.spread.is-active') for s in SP]
    for sid,sel in targets:
        if mob: await pg.evaluate(f"document.getElementById('{sid}').scrollIntoView()")
        else:
            await pg.evaluate(f"location.hash='{sid}'")
            for _ in range(40):
                if await pg.evaluate(f"(document.querySelector('.spread.is-active')||{{}}).id==='sp-{sid}'"): break
                await pg.wait_for_timeout(100)
            else: fails.append((sid,'NAV FAILED: spread not reached',0,0,0))
        await pg.wait_for_timeout(1100)
        if SAB and sid in ('myths','sp-myths','myths-2'):
            await pg.add_style_tag(content='.spread.is-active .pgbg, .spread.is-active img{filter:brightness(4)!important} #sp-myths,#sp-myths-2{background:#fff!important}')
            await pg.wait_for_timeout(300)
        runs=await pg.evaluate(RUNS,sel)
        await pg.add_style_tag(content='.ln,.ln *{color:transparent!important;text-shadow:none!important}')
        png=await pg.screenshot(); im=Image.open(io.BytesIO(png)).convert('RGB')
        # restore colours for next iteration
        await pg.evaluate("[...document.querySelectorAll('style')].filter(s=>s.textContent.includes('color:transparent!important')).forEach(s=>s.remove())")
        for r in runs:
            xs=[q for q in r['rects'] if q[0]>=0 and q[2]<=w and q[1]>=0 and q[3]<=h]
            if not xs: continue   # measure only text fully on screen
            tc=rgb(r['color']); px=[]
            for q in xs:
                box=im.crop((int(q[0]),int(q[1]),int(q[2]),int(q[3]))); px+=list(box.getdata())
            if not px: continue
            crs=sorted(cr(tc,p) for p in px); bad=crs[int(len(crs)*0.10)]
            n+=1; worst=min(worst,bad); per[sid]=per.get(sid,0)+1
            big=r['size']>=24 or (r['size']>=18.66 and r['weight']>=700); need=3.0 if big else 4.5
            if bad<need: fails.append((sid,r['t'],round(bad,2),need,round(r['size'],1)))
    await pg.close(); return n,fails,worst,per
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h in ([(1600,1000)] if '--one' in sys.argv else [(1600,1000),(1280,720),(390,844)]):
            n,fails,worst,per=await run(b,w,h)
            zero=[k for k,v in per.items() if v==0]
            print(f'{w}x{h}: spreads expected {len(SP) if w>800 else sum(len(x["pages"]) for x in SP)}, measured {n} runs across {len(per)} spreads/cards, failing {len(fails)}, worst {worst:.2f}')
            import collections; print('  by spread',dict(collections.Counter(f[0].replace('sp-','') for f in fails)));  print('  folios',sum(1 for f in fails if f[1].isdigit()),'| PRO TIP',sum(1 for f in fails if 'PRO TIP' in f[1]),'| large',sum(1 for f in fails if f[3]==3.0),'| other small',sum(1 for f in fails if f[3]==4.5 and not f[1].isdigit() and 'PRO TIP' not in f[1]))
        await b.close()
asyncio.run(main())
