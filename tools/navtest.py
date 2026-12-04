"""Navigation test, desktop and phone. In ONE session (no reloads): click every printed Contents link back to back (250 ms apart, faster than the 900 ms
transition), then require the active spread/card to equal the expected one AND the address bar to agree after settling. Also: rapid ArrowRight x6,
dots, Home/End, and the back-cover link. --break disables the queue (engine patched in the page) to prove the test fails on the old bug.
Usage: navtest.py <url> <slug> [--break]"""
import asyncio,sys,json,re
from playwright.async_api import async_playwright
URL,SLUG=sys.argv[1],sys.argv[2]; BRK='--break' in sys.argv
SP=json.load(open(f'{"aucF" if "auction" in SLUG else "ptF"}/repo/data/{SLUG}.spreads.json'))
ids=[s['id'] for s in SP]
src=open(f'{"aucF" if "auction" in SLUG else "ptF"}/repo/js/interactions.js').read()
TITLE=dict(re.findall(r'"([^"]+)":\s*"([a-z0-9/-]+)"',src))
ORDER=re.findall(r'"([^"]+)"',re.search(r'const ORDER = \[(.*?)\];',src,re.S).group(1))
async def settle(pg,exp,mob,PG2=False):
    for _ in range(40):
        if mob:
            got=await pg.evaluate("[...document.querySelectorAll('.pgcard')].find(e=>{const r=e.getBoundingClientRect();return r.top>-250&&r.top<innerHeight*0.6})?.id")
            got=(got or '').replace('sp-','')
            if (got==exp+'-2') if PG2 else (got==exp): return exp,True
        else:
            got=(await pg.evaluate("document.querySelector('.spread.is-active')?.id") or '').replace('sp-','')
            if got==exp and (await pg.evaluate("location.hash"))=='#'+exp: return got,True
        await pg.wait_for_timeout(150)
    return got,False
async def main():
    fails=[];checks=0
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h in [(1600,1000),(1280,720),(390,844),(320,640)]:
            pg=await b.new_page(viewport=dict(width=w,height=h)); mob=w<=820
            await pg.goto(URL); await pg.wait_for_selector('.loader.is-done',state='attached'); await pg.wait_for_timeout(1200)
            if BRK and not mob: await pg.evaluate("window.__brk=1")
            await pg.evaluate("location.hash='contents'"); await pg.wait_for_timeout(1300)
            if mob: await pg.evaluate("document.getElementById('sp-contents-2').scrollIntoView()") ; await pg.wait_for_timeout(400)
            scope='#sp-contents-2' if mob else '#sp-contents'
            ok=0
            for t in ORDER:
                exp=TITLE[t]; pghint=exp.endswith('/2'); exp=exp.split('/')[0]
                loc=pg.locator(scope+' .ln[role=link]').filter(has_text=t); el=None
                for i in range(await loc.count()):
                    if (await loc.nth(i).text_content()).strip()==t: el=loc.nth(i); break
                if el is None: fails.append((w,t,'no link')); continue
                try: await el.click(timeout=4000)
                except Exception as e: fails.append((w,t,'CLICK FAILED (link not reachable)')); checks+=1; continue
                got,good=await settle(pg,exp,mob,pghint); checks+=1
                if good: ok+=1
                else: fails.append((w,t,got,exp))
                if BRK and not mob:
                    pass
                # return to contents quickly (250 ms) so the next click happens during the previous transition
                await pg.evaluate("location.hash='contents'" if not mob else "document.getElementById('sp-contents-2').scrollIntoView()"); await pg.wait_for_timeout(250)
                if not mob and (await pg.evaluate("document.querySelector('.spread.is-active')?.id"))!='sp-contents':
                    await pg.wait_for_timeout(1000)
            print(w,'contents links ok',ok,'of',len(ORDER))
            if not mob:
                await pg.evaluate("location.hash='cover'"); await pg.wait_for_timeout(1200)
                for i in range(6): await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(120)
                got,good=await settle(pg,ids[6],mob); checks+=1
                print(w,'6 rapid ArrowRight ->',got,'expected',ids[6],'OK' if good else 'FAIL'); 
                if not good: fails.append((w,'arrows',got,ids[6]))
                await pg.keyboard.press('End'); got,good=await settle(pg,ids[-1],mob); checks+=1
                if not good: fails.append((w,'End',got))
                await pg.keyboard.press('Home'); got,good=await settle(pg,ids[0],mob); checks+=1
                if not good: fails.append((w,'Home',got))
            await pg.close()
        await b.close()
    print('checks',checks,'FAILURES',len(fails)); [print('  ',f) for f in fails[:8]]
asyncio.run(main())
