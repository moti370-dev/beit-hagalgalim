# בדיקת שפיות לפני כל דחיפה: שלוש התצוגות, בלי שגיאות, אתחול מלא
import asyncio, sys
from playwright.async_api import async_playwright
U = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
VIEWS = [
    ('display', {'viewport':{'width':1500,'height':820}}, ''),
    ('admin',   {'viewport':{'width':1400,'height':820}}, '#admin'),
    ('phone',   {'viewport':{'width':412,'height':820},'is_mobile':True,'has_touch':True}, ''),
]
async def main():
    bad = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        for name, opt, frag in VIEWS:
            ctx = await b.new_context(**opt)
            for u in ['**/fonts.g*/**']: await ctx.route(u, lambda r: r.abort())
            pg = await ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console: '+m.text[:160]) if m.type == 'error'
                  and 'Failed to load resource' not in m.text else None)
            await pg.goto(U + frag); await pg.wait_for_timeout(4000)
            chk = await pg.evaluate("BHG_SELFCHECK()")
            extra = await pg.evaluate("""[
               innerWidth === document.documentElement.scrollWidth,
               $('charidyImg').naturalWidth > 0,
               document.body.className,
               typeof isAudience]""")
            ok = chk['ok'] and not errs and extra[1]
            print(('PASS ' if ok else 'FAIL ') + name, '| boot', ','.join(chk['boot']),
                  '| noSideScroll', extra[0], '| logo', extra[1], '| body', repr(extra[2]))
            if errs: print('   errors:', errs[:4])
            if not ok: bad.append(name)
            await ctx.close()
        await b.close()
    print('RESULT:', 'ALL PASS' if not bad else 'FAILED ' + ','.join(bad))
    sys.exit(1 if bad else 0)
asyncio.run(main())
