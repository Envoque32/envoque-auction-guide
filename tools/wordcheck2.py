"""Word check v2 (flipbook builds). For every printed PDF page: ordered-insensitive word COUNTS from the PDF text layer, with the declared fixes applied
to the PDF side (old line words removed, new line words added), against the words of every .ln element rendered in the active spread. Any difference is printed.
Usage: wordcheck2.py <pdf> <slug-key auction|pt> <spreads.json> <url> <workdir> [--sabotage]"""
import asyncio, json, re, sys, collections
import pymupdf
from playwright.async_api import async_playwright
PDF,KEY,SPJ,URL,WD=sys.argv[1:6]; SAB='--sabotage' in sys.argv
SP=json.load(open(SPJ)); FX=json.load(open('declared_fixes_all.json'))[KEY]
def norm(t): 
    t=t.replace('\u059a','\u2022').replace('’',"'").replace('‘',"'")
    return re.findall(r"\S+",t)
d=pymupdf.open(PDF)
async def main():
    bad=0; tw=0; pages=0
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport=dict(width=1800,height=1100))
        await pg.goto(URL); await pg.wait_for_selector('.loader.is-done',state='attached',timeout=90000)
        for s in SP:
            await pg.evaluate(f"location.hash='{s['id']}'"); await pg.wait_for_timeout(900)
            if SAB and s['id']=='myths': await pg.evaluate("document.querySelector('.spread.is-active .ln').remove()")
            web=await pg.evaluate("""()=>[...document.querySelector('.spread.is-active').querySelectorAll('.ln')].map(e=>e.textContent)""")
            wc=collections.Counter(w for t in web for w in norm(t))
            pc=collections.Counter(norm(d[s['pdf']-1].get_text())); pages+=1
            for r in FX:
                if r['pdf']!=s['pdf']: continue
                for w in norm(r['old']): pc[w]-=1
                for w in norm(r['new']): pc[w]+=1
            pc=+pc; tw+=sum(pc.values())
            miss=pc-wc; extra=wc-pc
            if miss or extra: bad+=1; print('DIFF',s['id'],'missing on web:',dict(miss),'extra on web:',dict(extra))
        await b.close()
    print(f'spreads {pages} printed words (after declared fixes) {tw} spreads with differences {bad}')
asyncio.run(main())
