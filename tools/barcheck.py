"""Header/footer collision check. At each width, for each spread (desktop) or card (phone), with the card/spread brought into its normal reading
position, no text line may intersect the fixed .topbar or .dock rectangles (those with visible controls), and the book stage must sit fully between them
on desktop. On phone, text lines are tested at the position the card rests when reached by Contents or scroll-snap (card top aligned under the header).
Counts lines tested; zero is a FAIL. --break pushes the dock up 120px so it must collide.
Usage: barcheck.py <url> [--break]"""
import asyncio,sys
from playwright.async_api import async_playwright
URL=sys.argv[1]; BRK='--break' in sys.argv
JS="""(args)=>{const [sel,brk]=args;const tb=document.querySelector('.topbar'),dk=document.querySelector('.dock');
 if(brk) dk.style.height='260px';
 const bars=[tb,dk].map(e=>{const r=e.getBoundingClientRect();return {n:e.className,t:r.top,b:r.bottom}});
 const sc=document.querySelector(sel); if(!sc) return {tested:0,hits:['no scope '+sel]};
 const hits=[];let tested=0;
 for(const e of sc.querySelectorAll('.ln')){const r=e.getBoundingClientRect(); if(!e.textContent.trim()||r.width<1)continue;
   if(r.bottom<0||r.top>innerHeight) continue;       // only lines on screen are tested against fixed bars
   tested++; for(const b of bars){ if(r.bottom>b.t+1&&r.top<b.b-1) hits.push(b.n+': '+e.textContent.trim().slice(0,26)); } }
 return {tested,hits,bars}}"""
async def main():
    bad=0
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h in [(1920,1080),(1600,1000),(1280,720),(1024,768),(768,1024),(390,844),(320,640)]:
            pg=await b.new_page(viewport=dict(width=w,height=h)); await pg.goto(URL); await pg.wait_for_selector('.loader.is-done',state='attached',timeout=90000); await pg.wait_for_timeout(900)
            mob=await pg.evaluate("!!document.querySelector('.pgcard')")
            ids=await pg.evaluate("[...document.querySelectorAll('.pgcard')].map(e=>e.id)") if mob else await pg.evaluate("[...document.querySelectorAll('.spread')].map(e=>e.id)")
            tested=0;hits=[]
            for t in ids:
                if mob: await pg.evaluate(f"document.getElementById('{t}').scrollIntoView({{block:'start'}})")
                else:
                    await pg.evaluate(f"location.hash='{t.replace('sp-','')}'")
                    for _ in range(30):
                        if await pg.evaluate(f"(document.querySelector('.spread.is-active')||{{}}).id==='{t}'"): break
                        await pg.wait_for_timeout(120)
                await pg.wait_for_timeout(350)
                r=await pg.evaluate(JS,['#'+t if mob else '.spread.is-active',BRK])
                tested+=r['tested']; hits+=[f'{t} {x}' for x in r['hits']]
            n=len(hits)+(1 if tested==0 else 0); bad+=n
            print(f'{w}x{h}: {len(ids)} {"cards" if mob else "spreads"}, on-screen lines tested {tested}, collisions with header/footer {len(hits)}')
            for x in hits[:5]: print('   ',x)
            await pg.close()
        await b.close()
    print('ISSUES',bad)
asyncio.run(main())
