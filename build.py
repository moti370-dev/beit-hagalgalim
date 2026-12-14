# -*- coding: utf-8 -*-
"""בונה את שלוש הגרסאות הנגזרות מגרסת האמת, כדי שלא ייווצר פער ביניהן."""
import io, os, re, sys
ROOT = '/home/claude/beit-hagalgalim'
SRC  = os.path.join(ROOT, 'index.html')
s0 = io.open(SRC, encoding='utf-8').read()

STORE_PROD = "const BHG_STORE_URL = 'https://bhg-state.moti-370.workers.dev';"
TAG_ANCHOR = '  <div class="spot" id="spot" aria-live="polite"></div>'
assert s0.count(STORE_PROD) == 1 and s0.count(TAG_ANCHOR) == 1, 'עוגן חסר בגרסת האמת'

def one(s, a, b):
    assert s.count(a) == 1, ('לא נמצא פעם אחת: ' + a[:70])
    return s.replace(a, b)

def build(name, store, cfgkey, title, tag, extra=None):
    s = s0
    s = one(s, STORE_PROD, store)
    s = s.replace("'bhg.cfg14'", "'%s'" % cfgkey)
    s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % title, s, count=1, flags=re.S)
    if tag:
        s = one(s, TAG_ANCHOR, '  <div class="test-tag">%s</div>\n' % tag + TAG_ANCHOR)
    if extra:
        s = extra(s)
    out = os.path.join(ROOT, name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    io.open(out, 'w', encoding='utf-8').write(s)
    print('%-22s %7.1f KB' % (name, len(s.encode('utf-8')) / 1024.0))

# ---------- שינויים שנבחנים בגרסת הבדיקה לפני שהם עוברים לאמת ----------

def slide_order(s):
    """סדר חדש: כל היעדים (החדשים ראשונים) → בתים → קטגוריות."""
    a = s.index('  const wantHouses = stacked')
    b = s.index('  if(CFG.showCatsPage &&')
    mid = s[a:b]
    decl_end = mid.index('  if(wantHouses){')
    decls, rest = mid[:decl_end], mid[decl_end:]
    hstart = rest.index('  if(wantHouses){')
    astart = rest.index('  if(wantAll){')
    houses, allg = rest[hstart:astart], rest[astart:]
    return s[:a] + decls + allg.rstrip('\n') + '\n\n' + houses + s[b:]

def demo300(s):
    """300 שגרירים לדוגמה, יעדים 1,800–25,000, עם שמות קטגוריות."""
    a = s.index('const DEMO_GOALS=')
    b = s.index('function demoData(){')
    head = s[:a]
    end = s.index('}));\n}', b) + len('}));\n}')
    tail = s[end:]
    gen = """const DEMO_GOALS=[1800,2200,2500,3000,3600,4200,5000,6000,7200,8500,
                 10000,11000,12500,14000,15000,18000,20000,22000,25000];
/* קטלוג הקטגוריות של בית הגלגלים, לצורכי ההדגמה בלבד */
const DEMO_CATS = [
  {title:'עלות מחנה נגיש לחניך אחד', price:3000},
  {title:'עלות שנתית להסעות נגישות לחניך אחד לאורך השנה', price:5000},
  {title:'עלות סדנת חוויה מתגלגלת אחת', price:3500},
  {title:'עלות שנתית לסופי שבוע לחניך אחד', price:3500},
  {title:'עלות חוגים ופעילויות פנאי למשתתף אחד', price:3000},
  {title:'עלות יום טיול נגיש לקבוצה שלמה', price:5000}
];
/* גרסת בדיקה: 300 שגרירים, כדי לראות את הסליידר בעומס אמיתי. */
function demoData(){
  const titles = LIVE_DATA.map(c=>c.title).concat([
    "בית הגלגלים – סניף חיפה","מרכז הגלגלים – באר שבע","גלגלים בתנועה – מודיעין"]);
  const N = 300, n = titles.length;
  const per = titles.map((_,i)=> Math.floor(N/n) + (i < N % n ? 1 : 0));
  const T0 = Date.now();
  let k = 0;
  const out = titles.map((title,i)=>({ id:'cmp_'+String(i+1).padStart(3,'0'), title,
    ambassadors: Array.from({length:per[i]},()=>{
    k++;
    /* הזמנים מפוזרים בין הבתים, אחרת "החדשים ביותר" כולם מאותו בית */
    const age = ((k * 137) % N) * 70000;
    return { id:'amb_'+String(k).padStart(4,'0'),
             name: `${DEMO_FIRST[k%DEMO_FIRST.length]} ${DEMO_SECOND[(k*5)%DEMO_SECOND.length]}`,
             goal: DEMO_GOALS[(k*7)%DEMO_GOALS.length],
             createdAt: new Date(T0 - age).toISOString(),
             /* פיזור שמכסה את כל המצבים: לא התחילו, התחילו ונתקעו,
                באמצע, קרובים ליעד, ועברו אותו. גם תורם בודד גדול
                וגם הרבה תורמים קטנים. */
             ...(function(){
               const g = DEMO_GOALS[(k*7)%DEMO_GOALS.length];
               const bucket = (k*53) % 100;
               let pct = bucket < 26 ? 0
                       : bucket < 42 ? 0.05 + ((k*11)%18)/100
                       : bucket < 66 ? 0.28 + ((k*13)%42)/100
                       : bucket < 86 ? 0.76 + ((k*17)%22)/100
                       :               1.02 + ((k*19)%55)/100;
               const raised = Math.round(g * pct / 50) * 50;
               const donors = raised <= 0 ? 0
                            : (k % 9 === 0) ? 1
                            : Math.max(1, Math.round(raised / (350 + ((k*29)%1400))));
               const lastAt = raised > 0
                 ? new Date(T0 - ((k*83) % 2600) * 60000).toISOString() : null;
               return { raised, donors, lastAt,
                        link: 'https://www.charidy.com/beithagalgalim' + (1+(i%9)) + '/c' + k };
             })(),
             /* פיזור לא אחיד בין שש הקטגוריות, כמו בקמפיין אמיתי */
             cats: ((k*31)%10 < 4) ? [] :
               Array.from({length: 1 + ((k*17)%3===0 ? 1 : 0)}, (_,j)=>{
                 const c = DEMO_CATS[((k*k + k*7 + j*11) >> 1) % DEMO_CATS.length];
                 return {title:c.title, price:c.price, count: 1 + ((k*13+j*5)%3), image:null};
               }) };
  })}));
  out.campaignRaised = Math.round(out.reduce((s,c)=>
    s + c.ambassadors.reduce((x,a)=>x + (a.raised||0), 0), 0) * 1.08 / 50) * 50;
  out.campaignDonations = out.reduce((s,c)=>
    s + c.ambassadors.reduce((x,a)=>x + (a.donors||0), 0), 0) + 37;
  return out;
}"""
    return head + gen + tail

def demo_extra(s):
    s = one(s, '  demo      : false  // true = נתוני הדגמה. בייצור false',
               '  demo      : true   // הדגמה: נתוני דוגמה מובנים')
    s = one(s, 'let APPROVED = new Set(), OFFLINE = [], CONFETTI_ON = false, MANUAL = true, AUTO_SEC = 0;',
               'let APPROVED = new Set(), OFFLINE = [], CONFETTI_ON = false, MANUAL = false, AUTO_SEC = 0;')
    # ההדגמה לא נוגעת ברשת: לא בצ׳רידי ולא בשרת המצב
    s = one(s, 'if(typeof window.BHG_FETCH === \'function\'){',
               'window.BHG_FETCH = null;\nwindow.BHG_PROBE = null;\nif(typeof window.BHG_FETCH === \'function\'){')
    return s

def test_extra(s):
    s = slide_order(s)
    s = demo300(s)
    s = demo_extra(s)
    # בבדיקה כל 300 מוצגים מיד, כדי לראות את הסליידר מלא
    s = one(s, "  approval  : true,", "  approval  : false,")
    # תצוגת הגיוס נבחנת בטסט לפני שהיא עולה ללייב
    s = one(s, "  showRaised: false,", "  showRaised: true, ")
    s = one(s, "  showTable : false,", "  showTable : true, ")
    s = one(s, "  manual:   !d || d.manual === undefined ? true : d.manual !== false",
               "  manual:   !d || d.manual === undefined ? false : d.manual !== false")
    return s

build('test/index.html',
      "const BHG_STORE_URL = '';   // גרסת בדיקה: הכול מקומי, בלי נתוני אמת",
      'bhg.cfg14.test', 'בית הגלגלים – גרסת בדיקה', 'גרסת בדיקה', test_extra)
build('demo/index.html',
      "const BHG_STORE_URL = '';   // הדגמה: הכול מקומי, בלי שרת ובלי רשת",
      'bhg.cfg14.demo', 'הדגמה · חפ"ק יעדים חי לימי נתינה', 'הדגמה · נתוני דוגמה', demo_extra)
build('charidy/index.html',
      "const BHG_STORE_URL = '';   // ← תפר 3: מלאו כאן את הנתיב הפנימי של שירות המצב המשותף.",
      'bhg.cfg14', 'חפ"ק יעדים חי – מסך תצוגה וניהול', None)
import shutil
shutil.copy(os.path.join(ROOT, 'demo/index.html'), os.path.join(ROOT, 'charidy/demo.html'))
print('charidy/demo.html        הועתק')
