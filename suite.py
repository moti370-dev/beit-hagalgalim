# -*- coding: utf-8 -*-
import asyncio, json
from playwright.async_api import async_playwright
P='http://localhost:8765/'; S='http://127.0.0.1:8766/'
R=[]
def ok(n,t,d=''): R.append((n,'PASS' if t else 'FAIL',d))

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        errs={'admin':[],'display':[],'phone':[]}
        async def mk(name, vp, frag, mobile=False, key=True):
            ctx = await b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
            await ctx.route('**/fonts.g*/**', lambda r: r.abort())
            await ctx.route('**/api.charidy.com/**', lambda r: r.abort())
            init = "localStorage.setItem('bhg.cfg14', JSON.stringify({demo:true, mode:'%s'}));" % ('mobile' if mobile and name=='phone' else ('mobile' if mobile else 'barco'))
            if key: init += "localStorage.setItem('bhg.admin.key', JSON.stringify({k:'sod1234',at:Date.now()}));"
            await ctx.add_init_script(init)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errs[name].append(str(e)))
            pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
            await pg.goto(P+frag+('&' if '?' in frag else '?')+'store='+S)
            await pg.wait_for_timeout(2200)
            return pg
        adm = await mk('admin', {'width':412,'height':820}, '#admin', True)
        dsp = await mk('display', {'width':1500,'height':820}, '')
        phn = await mk('phone', {'width':412,'height':820}, '', True)

        # --- A infrastructure ---
        for n,pg in (('display',dsp),('admin',adm),('phone',phn)):
            ok(f'2 {n}: ללא שגיאות', not errs[n], str(errs[n][:1]))
            c = await pg.evaluate("BHG_SELFCHECK()")
            ok(f'3-4 {n}: אתחול ובדיקה עצמית', c['ok'], ','.join(c['boot']))
            ok(f'6 {n}: לוגו', await pg.evaluate("$('charidyImg').naturalWidth>0"))
        ok('5 שרת מגיב', (await adm.evaluate("STORE.kind")) == 'שרת')

        # --- C publish modes ---
        ok('14 אישור ידני פעיל', await adm.evaluate("MANUAL"))
        await adm.evaluate("$('admMenu').click()"); await adm.wait_for_timeout(400)
        ok('28b פאנל הכלים נפתח', await adm.evaluate("$('admDrawer').classList.contains('is-on')"))
        await adm.evaluate("$('admScrim').click()"); await adm.wait_for_timeout(300)
        await adm.evaluate("$('modeHold').click()"); await adm.wait_for_timeout(900)
        ok('14b מצב אוטומטי בהשהיה', await adm.evaluate("[curMode(), AUTO_SEC>0, MANUAL]") == ['hold', True, True])
        await adm.evaluate("$('modeManual').click()"); await adm.wait_for_timeout(700)
        ok('20 מצב מהשרת', (await dsp.evaluate("MANUAL")) == (await adm.evaluate("MANUAL")))
        nm = await adm.evaluate("(()=>{const x=data.flatMap(c=>c.ambassadors).filter(y=>y.goal>0)[0];window.__i=x.id;window.__g=x.goal;return x.name;})()")
        g = await adm.evaluate("window.__g")
        await adm.evaluate("setApproved(window.__i,true)"); await dsp.wait_for_timeout(6500)
        ok('15 פרסום יחיד עובר למסך אחר', (await dsp.evaluate("totals(vis()).grand")) == g, f'{nm} {g}')
        ok('34 מופע פרסום', await dsp.evaluate("SPOT_SEEN && SPOT_SEEN.size>0"))
        await adm.evaluate("$('admAll').click()"); await adm.wait_for_timeout(1500); await dsp.wait_for_timeout(6500)
        allsum = await dsp.evaluate("totals(vis()).grand")
        ok('16 פרסום הכל', allsum > g, str(allsum))
        await adm.evaluate("$('admNone').click()"); await adm.wait_for_timeout(1200); await dsp.wait_for_timeout(6500)
        ok('17 הסתרת הכל', (await dsp.evaluate("totals(vis()).grand")) == 0)
        await adm.evaluate("setManual(false)"); await adm.wait_for_timeout(1200); await dsp.wait_for_timeout(6500)
        auto = await dsp.evaluate("[MANUAL, totals(vis()).grand]")
        ok('18 מעבר לאוטומטי משפיע על המסך', auto[0] is False and auto[1] > 0, str(auto))
        await adm.evaluate("setManual(true)"); await adm.wait_for_timeout(1200); await dsp.wait_for_timeout(6500)
        ok('19 חזרה לידני', (await dsp.evaluate("[MANUAL, totals(vis()).grand]")) == [True, 0])

        # --- 10 counters ---
        t = await dsp.evaluate("[totals(vis()).listed, data.reduce((s,c)=>s+c.ambassadors.length,0)]")
        ok('10 שגרירים ברשימה סופר הכל', t[0] == t[1] and t[0] > 0, str(t))

        # --- D admin actions ---
        await adm.evaluate("$('admOffBtn').click()"); await adm.wait_for_timeout(400)
        await adm.click('#mdlOk'); await adm.wait_for_timeout(400)
        ok('21 אופליין: שדות חסרים נחסמים', (await adm.evaluate("$('offErr').textContent")) != '' and await adm.evaluate("$('mdl').classList.contains('is-on')"))
        await adm.fill('#offName','בדיקה אופליין'); await adm.fill('#offGoal','12345')
        await adm.click('#mdlOk'); await adm.wait_for_timeout(1500)
        ok('21b אופליין נוסף והחלון נסגר', (await adm.evaluate("OFFLINE.length")) == 1 and not await adm.evaluate("$('mdl').classList.contains('is-on')"))
        await dsp.wait_for_timeout(6500)
        ok('22 אופליין מופיע במסך אחר', (await dsp.evaluate("[OFFLINE.length, totals(vis()).grand]")) == [1, 12345])
        await adm.evaluate("removeOffline(OFFLINE[0].id)"); await adm.wait_for_timeout(1200)
        ok('23 הסרת אופליין', (await adm.evaluate("OFFLINE.length")) == 0)
        await adm.evaluate("setConfetti(true)"); await dsp.wait_for_timeout(6500)
        ok('24 קונפטי נדלק במסך', await dsp.evaluate("[CONFETTI_ON, $('confetti').classList.contains('is-on'), CONF_P.length>0]") == [True,True,True])
        await adm.evaluate("setConfetti(false)"); await dsp.wait_for_timeout(6500)
        ok('24b קונפטי נכבה', (await dsp.evaluate("CONFETTI_ON")) is False)
        await adm.evaluate("$('admHousesBtn').click()"); await adm.wait_for_timeout(400)
        rows = await adm.evaluate("document.querySelectorAll('.mdl-row').length")
        await adm.evaluate("document.querySelectorAll('.mdl-row')[0].click()"); await adm.wait_for_timeout(500)
        hid = await adm.evaluate("Object.keys(CFG.houseHidden||{}).length")
        await adm.evaluate("document.querySelectorAll('.mdl-row')[0].click()"); await adm.wait_for_timeout(400)
        ok('25 בחירת בתים', rows>0 and hid==1 and (await adm.evaluate("Object.keys(CFG.houseHidden||{}).length"))==0, f'{rows} בתים')
        await adm.evaluate("closeModal()")
        srt=[]
        for v in ['new','abc','goal']:
            await adm.evaluate(f"document.querySelector('.sortb[data-s={v}]').click()"); await adm.wait_for_timeout(300)
            srt.append(await adm.evaluate("document.querySelectorAll('.arow-m b').length>0"))
        g = "(()=>[...document.querySelectorAll('.arow-g')].map(e=>Number(e.textContent.replace(/[^0-9]/g,''))))()"
        await adm.evaluate("ADM_SORT_KEY='goal';ADM_GOAL_DESC=true;renderAdmin()"); await adm.wait_for_timeout(300)
        d = await adm.evaluate(g)
        await adm.evaluate("document.querySelector('.sortb[data-s=goal]').click()"); await adm.wait_for_timeout(300)
        u = await adm.evaluate(g)
        desc = all(d[i-1] >= d[i] for i in range(1, len(d)))
        asc  = all(u[i-1] <= u[i] for i in range(1, len(u)))
        await adm.evaluate("document.querySelector('.sortb[data-s=goal]').click()"); await adm.wait_for_timeout(300)
        ok('26 מיונים ושני כיווני סכום', all(srt) and desc and asc, f'יורד {desc} עולה {asc}')
        await adm.evaluate("$('admDrawer').classList.add('is-on')"); await adm.wait_for_timeout(350)
        await adm.fill('#admQ','חבורת'); await adm.wait_for_timeout(400)
        nq = await adm.evaluate("document.querySelectorAll('.arow-m b').length")
        await adm.evaluate("$('admDrawer').classList.add('is-on')"); await adm.wait_for_timeout(250)
        await adm.fill('#admQ',''); await adm.wait_for_timeout(300)
        na = await adm.evaluate("document.querySelectorAll('.arow-m b').length")
        ok('27 חיפוש', 0 < nq < na, f'{nq}/{na}')
        w0 = await adm.evaluate("ADM_ONLY_WAIT")
        await adm.evaluate("$('admFilter').click()"); await adm.wait_for_timeout(400)
        ok('28 רק ממתינים', (await adm.evaluate("ADM_ONLY_WAIT")) != w0)
        await adm.evaluate("$('admFilter').click()")

        # --- E security ---
        r1 = await adm.evaluate("""(async()=>{const r=await fetch('"""+S+"""',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({approved:[]})});return r.status;})()""")
        ok('29 כתיבה בלי סיסמה נדחית', r1 == 401, str(r1))
        r2 = await adm.evaluate("""(async()=>{const r=await fetch('"""+S+"""',{method:'POST',headers:{'Content-Type':'application/json','X-BHG-Key':'nope'},body:JSON.stringify({approved:[]})});return r.status;})()""")
        ok('30 סיסמה שגויה נדחית', r2 == 401, str(r2))
        exp = await adm.evaluate("(localStorage.setItem('bhg.admin.key', JSON.stringify({k:'x',at:Date.now()-25*3600*1000})), adminKey())")
        ok('31 סיסמה פגה אחרי יממה', exp == '')
        await adm.evaluate("setAdminKey('sod1234')")
        r3 = await adm.evaluate("""(async()=>{const r=await fetch('"""+S+"""');return r.status;})()""")
        ok('33 קריאה פתוחה', r3 == 200)

        # --- F display ---
        await dsp.evaluate("go(slides.length-1,true)"); await dsp.wait_for_timeout(400)
        k0 = await dsp.evaluate("slides[index].key")
        await adm.evaluate("setApproved(window.__i,true)"); await dsp.wait_for_timeout(6500)
        ok('35 המסך נשאר על אותו עמוד', (await dsp.evaluate("slides[index].key")) == k0, k0)
        await dsp.evaluate("CFG.auto=true; CFG.holdSec=3; restart()"); i0 = await dsp.evaluate("index")
        await dsp.wait_for_timeout(4000)
        ok('36 דפדוף אוטומטי', (await dsp.evaluate("index")) != i0)
        await dsp.evaluate("$('pause').click()"); p0 = await dsp.evaluate("index"); await dsp.wait_for_timeout(4000)
        ok('36b השהיה', (await dsp.evaluate("index")) == p0)
        await dsp.evaluate("$('pause').click()")
        th = []
        for m in ['only','first','off']:
            await dsp.evaluate(f"CFG.threshMode='{m}'; CFG.countAll=true; commit()"); await dsp.wait_for_timeout(600)
            th.append(await dsp.evaluate("slides.some(s=>s.items.length>0)"))
        ok('37 סף יעד בשלושת המצבים', all(th), str(th))
        await dsp.evaluate("CFG.threshMode='first'; CFG.countAll=false; commit()")
        lifo = await dsp.evaluate("""(()=>{const f=allGoals(vis()); if(f.length<2) return true;
            return f.every((a,i)=> i===0 || cmpNew(f[i-1],a) <= 0);})()""")
        ok('38 סדר LIFO', lifo)
        clip = await dsp.evaluate("""(()=>{let bad=0;document.querySelectorAll('.lrow-name,.row-name,.card-title').forEach(e=>{
            if(e.scrollHeight > e.clientHeight+2 || e.scrollWidth > e.clientWidth+2) bad++;});return bad;})()""")
        ok('39 טקסט לא נחתך', clip == 0, f'{clip} חריגות')
        ok('40 אין גלילה לצדדים בנייד', (await phn.evaluate("innerWidth")) == (await phn.evaluate("document.documentElement.scrollWidth")))
        await phn.evaluate("CFG.demo=true; data=currentData(); commit()"); await phn.wait_for_timeout(600)
        picks = await phn.evaluate("document.querySelectorAll('.pick').length")
        # נבחר בית אמיתי לפי הערך ולא לפי מיקום, כי נוספו בחירות מיוחדות
        await phn.evaluate("""(()=>{const b=[...document.querySelectorAll('.pick')]
          .find(e=>!['all','__cats','__table'].includes(e.dataset.p)); b.click();})()""")
        await phn.wait_for_timeout(600)
        one = await phn.evaluate("[slides.map(s=>s.kind), document.querySelectorAll('.card').length]")
        await phn.evaluate("document.querySelectorAll('.pick')[0].click()"); await phn.wait_for_timeout(600)
        allv = await phn.evaluate("slides.map(s=>s.kind)")
        ok('41 בורר בתים בנייד', picks>1 and one[0]==['cols'] and one[1]==1 and allv==['list'],
           f'{picks} אפשרויות, מסכים: {allv}')
        ok('42 אין גלגל הגדרות בנייד', (await phn.evaluate("getComputedStyle($('cpBtn')).display")) == 'none')

        # --- G stability ---
        await dsp.evaluate("TICKING = true"); await dsp.wait_for_timeout(200)
        ok('47 שומר לסבב תקוע קיים', await dsp.evaluate("typeof WATCH_AT !== 'undefined'"))
        await dsp.evaluate("TICKING = false")
        await dsp.evaluate("FAILS=0; (async()=>{window.BHG_FETCH_BAK=window.BHG_FETCH; window.BHG_FETCH=async()=>{throw new Error('ניתוק יזום')};})()")
        await dsp.evaluate("pullLive()"); await dsp.evaluate("pullLive()"); await dsp.evaluate("pullLive()")
        await dsp.wait_for_timeout(800)
        down = await dsp.evaluate("[FAILS>=3, $('freshTag').textContent.includes('אין חיבור'), document.querySelectorAll('.card,.lrow').length>0]")
        ok('48 ניתוק רשת: ממשיך ומסמן', down[0] and down[1] and down[2], str(down))
        # שחזור עם מקור תקין, כי ה-API האמיתי חסום בסביבת הבדיקה
        await dsp.evaluate("(async()=>{window.BHG_FETCH=async()=>({campaigns:demoData()}); await pullLive();})()")
        await dsp.wait_for_timeout(1200)
        ok('49 חזרת הרשת', (await dsp.evaluate("FAILS")) == 0 and not (await dsp.evaluate("$('freshTag').textContent")).count('אין חיבור'))

        # --- H logs ---
        await adm.evaluate("blog('בדיקה','שורת בדיקה מהחזרה הגנרלית'); flushLogs()"); await adm.wait_for_timeout(1200)
        lg = await adm.evaluate("(async()=>{const r=await fetch('"+S+"?logs=1');return (await r.json()).length;})()")
        ok('50 יומן נשמר ונקרא', lg > 0, f'{lg} שורות')
        kinds = await adm.evaluate("(async()=>{const r=await fetch('"+S+"?logs=1');const j=await r.json();return [...new Set(j.map(x=>x.k))].join(',');})()")
        ok('51 אירועים חשובים נרשמים', 'פרסום' in kinds and 'מצב' in kinds, kinds)

        for n in errs: ok(f'2-סיכום {n}: אין שגיאות בסוף הריצה', not errs[n], str(errs[n][:2]))
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=0))
    bad=[r for r in R if r[1]=='FAIL']
    print('TOTAL', len(R), 'FAIL', len(bad))
asyncio.run(main())
