"""End-to-end checks for the Quick Look (three-card product view). Serve app/ on :8772 first."""
import asyncio, json
from playwright.async_api import async_playwright
BASE = 'http://localhost:8772/app/index.html'
HASH = "(sel) => { const c=document.querySelector(sel); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=0; for(let i=0;i<d.length;i+=97) h=(h*31+d[i])>>>0; return h; }"
RECT = "(sel) => { const c=document.querySelector(sel), r=c.getBoundingClientRect(), v=c.closest('.vis').getBoundingClientRect(); return [r.x-v.x,r.y-v.y,r.width,r.height].map(Math.round); }"
CARDS = ['.pc[data-p=art] .cw canvas:not(.old)', '.pc[data-p=tee] .cw canvas:not(.old)', '.pc[data-p=sweatshirt] .cw canvas:not(.old)']
async def hashes(pg): return [await pg.evaluate(HASH, c) for c in CARDS]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        res = {}
        for name, W, H, mob in [('desktop', 1440, 900, False), ('laptop', 1280, 720, False), ('tablet', 834, 1112, True), ('phone', 390, 844, True)]:
            ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2 if mob else 1, has_touch=mob, is_mobile=mob and W < 600)
            pg = await ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
            r = {}
            await pg.goto(BASE); await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f'/tmp/q5_{name}_1.jpg', type='jpeg', quality=82)
            r['s1'] = await pg.evaluate("() => ({fits: document.querySelector('#s1').scrollHeight <= innerHeight + 1, lede: !!document.querySelector('.lede'), note: document.querySelector('.note1').textContent})")
            for si, sid in enumerate(['colfax', 'moscow', 'grand-oaks']):
                await pg.goto(BASE); await pg.wait_for_timeout(600)
                await pg.click(f'.team >> nth={si}'); await pg.wait_for_timeout(1200)
                counts = []
                for k in range(4):
                    await pg.click(f'#sports .pill >> nth={k}'); await pg.wait_for_timeout(600)
                    counts.append(await pg.evaluate("[document.querySelectorAll('#grid .tile').length, document.querySelector('#grid').lastElementChild.classList.contains('more'), location.search]"))
                r[sid] = counts
            # gallery → products, from deep in the gallery (Colfax, all sports)
            await pg.goto(BASE + '?school=colfax'); await pg.wait_for_timeout(1000)
            await pg.screenshot(path=f'/tmp/q5_{name}_2.jpg', type='jpeg', quality=82)
            await pg.mouse.wheel(0, 900); await pg.wait_for_timeout(700)
            y0 = await pg.evaluate('scrollY')
            tgt = await pg.evaluate("""() => { const ts = [...document.querySelectorAll('#grid .tile')]; return (ts.find(c => { const r = c.getBoundingClientRect(); return r.top > 160 && r.bottom < innerHeight - 20; }) || ts.find(c => c.getBoundingClientRect().top > 120)).dataset.id; }""")
            await pg.click(f'#grid .tile[data-id="{tgt}"]')
            await pg.wait_for_timeout(50)
            r['early'] = await pg.evaluate("getComputedStyle(document.querySelector('#cards')).opacity")
            await pg.wait_for_function("document.querySelector('#cards').classList.contains('ready')", timeout=10000)
            await pg.wait_for_timeout(900)
            await pg.screenshot(path=f'/tmp/q5_{name}_3.jpg', type='jpeg', quality=85, full_page=False)
            h0 = await hashes(pg); rect0 = [await pg.evaluate(RECT, c) for c in CARDS]
            r['dl'] = await pg.evaluate("[document.querySelector('#dl .get').getAttribute('aria-disabled'), (document.querySelector('#dl .note')||{}).textContent]")
            # change only the T-shirt: it stays put, the others don't change
            await pg.click('.pc[data-p=tee] .sw button >> nth=2'); await pg.wait_for_timeout(120)
            mid = await pg.evaluate(RECT, CARDS[1])
            await pg.wait_for_timeout(700)
            h1 = await hashes(pg); rect1 = [await pg.evaluate(RECT, c) for c in CARDS]
            r['teeOnly'] = [h1[0] == h0[0], h1[1] != h0[1], h1[2] == h0[2]]
            r['stationary'] = rect0 == rect1 and mid == rect0[1]
            await pg.click('.pc[data-p=sweatshirt] .sw button >> nth=0'); await pg.wait_for_timeout(700)
            await pg.click('.pc[data-p=art] .sw button >> nth=1'); await pg.wait_for_timeout(700)
            h2 = await hashes(pg)
            r['artOnly'] = [h2[0] != h1[0], h2[1] == h1[1]]
            r['artNote'] = await pg.evaluate("[document.querySelectorAll('.pc[data-p=art] .sw .var').length, (document.querySelector('#dl .note')||{}).textContent, location.search]")
            async with pg.expect_download() as dl_info:
                await pg.click('.pc[data-p=tee] .get.alt')
            d = await dl_info.value; path = await d.path()
            from PIL import Image
            im = Image.open(path); r['png'] = [d.suggested_filename, im.size, im.mode, im.getchannel('A').getextrema() if im.mode == 'RGBA' else None]
            await pg.screenshot(path=f'/tmp/q5_{name}_3b.jpg', type='jpeg', quality=85, full_page=True)
            await pg.go_back(); await pg.wait_for_timeout(900)
            r['back'] = await pg.evaluate(f"() => [document.querySelector('#s3').hidden, scrollY, {y0}, document.activeElement.dataset.id, '{tgt}']")
            await pg.click(f'#grid .tile[data-id="{tgt}"]'); await pg.wait_for_timeout(1200)
            await pg.click('#back'); await pg.wait_for_timeout(900)
            r['backBtn'] = await pg.evaluate(f"() => [document.querySelector('#s3').hidden, scrollY, {y0}]")
            await pg.click('#change'); await pg.wait_for_timeout(1100)
            r['home'] = await pg.evaluate("() => [document.querySelector('#s1').hidden, location.search]")
            # deep links
            await pg.goto(BASE + '?sport=baseball'); await pg.wait_for_timeout(800)
            await pg.click('.team >> nth=2'); await pg.wait_for_timeout(1200)
            r['sportLink'] = await pg.evaluate("[location.search, document.querySelectorAll('#grid .tile').length]")
            await pg.goto(BASE + '?school=moscow&design=bb03&tee=black&sweatshirt=team&bg=black'); await pg.wait_for_function("document.querySelector('#cards').classList.contains('ready')", timeout=10000)
            await pg.wait_for_timeout(700)
            await pg.screenshot(path=f'/tmp/q5_{name}_link.jpg', type='jpeg', quality=85)
            r['link'] = await pg.evaluate("[location.search, [...document.querySelectorAll('.sw button[aria-checked=true]')].map(b=>b.getAttribute('aria-label'))]")
            await pg.click('#back'); await pg.wait_for_timeout(900)
            r['linkBack'] = await pg.evaluate("[document.querySelector('#s3').hidden, location.search]")
            r['overflow'] = await pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            r['errors'] = errs
            res[name] = r
            await ctx.close()
        print(json.dumps(res, indent=1))
        await b.close()
asyncio.run(main())
