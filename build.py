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

def demo_extra(s):
    s = one(s, '  demo      : false  // true = נתוני הדגמה. בייצור false',
               '  demo      : true   // הדגמה: נתוני דוגמה מובנים')
    s = one(s, 'let APPROVED = new Set(), OFFLINE = [], CONFETTI_ON = false, MANUAL = true, AUTO_SEC = 0;',
               'let APPROVED = new Set(), OFFLINE = [], CONFETTI_ON = false, MANUAL = false, AUTO_SEC = 0;')
    # ההדגמה לא נוגעת ברשת: לא בצ׳רידי ולא בשרת המצב
    s = one(s, 'if(typeof window.BHG_FETCH === \'function\'){',
               'window.BHG_FETCH = null;\nwindow.BHG_PROBE = null;\nif(typeof window.BHG_FETCH === \'function\'){')
    return s

build('test/index.html',
      "const BHG_STORE_URL = 'https://bhg-state.moti-370.workers.dev?ns=test';   // גרסת בדיקה: מצב נפרד",
      'bhg.cfg14.test', 'בית הגלגלים – גרסת בדיקה', 'גרסת בדיקה')
build('demo/index.html',
      "const BHG_STORE_URL = '';   // הדגמה: הכול מקומי, בלי שרת ובלי רשת",
      'bhg.cfg14.demo', 'הדגמה · חפ"ק יעדים חי לימי נתינה', 'הדגמה · נתוני דוגמה', demo_extra)
build('charidy/index.html',
      "const BHG_STORE_URL = '';   // ← תפר 3: מלאו כאן את הנתיב הפנימי של שירות המצב המשותף.",
      'bhg.cfg14', 'חפ"ק יעדים חי – מסך תצוגה וניהול', None)
import shutil
shutil.copy(os.path.join(ROOT, 'demo/index.html'), os.path.join(ROOT, 'charidy/demo.html'))
print('charidy/demo.html        הועתק')
