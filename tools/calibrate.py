"""Browser-calibrated tracking: render each pinned plain line with letter-spacing 0, measure the true shaped ink width,
then solve letter-spacing = (book ink width - shaped width) / (size * (n-1)). Writes data/calib.json keyed 'spreadId:lineIndex'."""
import asyncio, json
from playwright.async_api import async_playwright
SP=json.load(open('repo/data/envoque-auction-guide.spreads.json'))
L=json.load(open('repo/data/layout_measured.json'))
JS="""() => { const sp=document.querySelector('.spread.is-active');
 const pt=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--pt'));
 return [...sp.querySelectorAll('.ln')].map(e=>{
   if(e.classList.contains('vert')||e.classList.contains('mix')||e.classList.contains('jl')) return null;
   const t=e.firstChild; if(!t||t.nodeType!==3) return null;
   const keep=e.style.letterSpacing; e.style.letterSpacing='0px';
   const rg=document.createRange(); rg.setStart(t,0); rg.setEnd(t,t.textContent.trimEnd().length);
   const w=rg.getBoundingClientRect().width/pt; e.style.letterSpacing=keep; return w; }) }"""
async def main():
    out={}
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport=dict(width=1800,height=1100))
        await pg.goto('http://localhost:8831/'); await pg.wait_for_selector('.loader.is-done',state='attached')
        for s in SP:
            await pg.evaluate(f"location.hash='{s['id']}'"); await pg.wait_for_timeout(1100)
            got=await pg.evaluate(JS)
            for i,(l,w0) in enumerate(zip(L[s['pdf']-1]['lines'],got)):
                if w0 is None: continue
                n=len(l['t'].rstrip())
                if n<3: continue
                out[f"{s['id']}:{i}"]=round((l['iw']-w0)/(l['size']*max(n-1,1)),5)
        await b.close()
    json.dump(out,open('repo/data/calib.json','w'))
    print('calibrated',len(out))
asyncio.run(main())
