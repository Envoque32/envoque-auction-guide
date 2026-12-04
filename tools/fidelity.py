"""Desktop fidelity: rendered INK width (trailing whitespace trimmed) vs PDF ink width (last visible glyph), per line."""
import asyncio, json, statistics, collections, re, sys
from playwright.async_api import async_playwright
URL=sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8831/'
SP=json.load(open('repo/data/envoque-auction-guide.spreads.json'))
L=json.load(open('repo/data/layout_measured.json'))
JS=r"""() => { const sp=document.querySelector('.spread.is-active'); const r=sp.getBoundingClientRect();
 const pt=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--pt'));
 return [...sp.querySelectorAll('.ln')].map(e=>{
   const tn=[...e.childNodes].filter(n=>n.nodeType===3); let w,x;
   if(tn.length===1 && e.childNodes.length===1){const n=tn[0]; const t=n.textContent; let end=t.length; while(end>0 && /\s/.test(t[end-1])) end--; let st=0; while(st<end && /\s/.test(t[st])) st++;
     const rg=document.createRange(); rg.setStart(n,st); rg.setEnd(n,end); const b=rg.getBoundingClientRect(); w=b.width/pt; x=(b.left-r.left)/pt;}
   else {const b=e.getBoundingClientRect(); w=b.width/pt; x=(b.left-r.left)/pt;}
   return {w,x,vert:e.classList.contains('vert'),cls:e.className}}) }"""
async def main():
    g=collections.defaultdict(list); dx=[]; bad=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport=dict(width=1800,height=1100))
        await pg.goto(URL); await pg.wait_for_selector('.loader.is-done',state='attached',timeout=90000)
        for s in SP:
            await pg.evaluate(f"location.hash='{s['id']}'"); await pg.wait_for_timeout(1200)
            got=await pg.evaluate(JS); exp=L[s['pdf']-1]['lines']
            assert len(got)==len(exp),(s['id'],len(got),len(exp))
            for l,gg in zip(exp,got):
                if gg['vert'] or len(l['t'].strip())<3: continue
                e=(gg['w']-l['iw'])/l['iw']*100
                k='justified' if ' jl' in gg['cls'] else 'mixed' if ' mix' in gg['cls'] else 'plain'
                g[k].append(e); g['all'].append(e); dx.append(abs(gg['x']-l['ix']))
                if abs(e)>4: bad.append((s['id'],round(e,1),repr(l['t'][:34])))
        await b.close()
    for k,v in g.items(): print(k,len(v),'mean abs',round(statistics.mean(abs(x) for x in v),2),'median',round(statistics.median(abs(x) for x in v),2),'max',round(max(abs(x) for x in v),1))
    print('max x drift pt',round(max(dx),2),'| flagged >4%:',len(bad))
    for x in bad[:20]: print(x)
asyncio.run(main())
