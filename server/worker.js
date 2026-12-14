/**
 * בית הגלגלים — שרת המצב המשותף (Cloudflare Worker)
 * =================================================
 * מחזיק דבר אחד: מה מאושר לפרסום, אילו יעדי אופליין הוזנו, והאם הקונפטי דולק.
 * מסך הניהול כותב, כל שאר המסכים קוראים. כך אפשר לנהל מהטלפון ולהקרין ממחשב אחר.
 *
 * קריאה פתוחה לכולם, כי המידע ממילא מוצג על מסך באולם.
 * כתיבה דורשת את הסיסמה שמוגדרת במשתנה הסביבה ADMIN_PASSWORD.
 *
 * דרוש binding אחד מסוג KV בשם BHG.
 * הוראות התקנה: server/DEPLOY.md
 */

const EMPTY = { approved: [], offline: [], confetti: false, manual: true, updatedAt: 0 };

/* תקרת מכשירים. מכשיר מהקהל מבקש מקום פעם אחת ומקבל מזהה קבוע אצלו,
   ולכן נרשמת כתיבה אחת לכל מכשיר חדש ולא לכל בקשה. מסך ההקרנה וממשק
   הניהול לא נספרים ולעולם לא נחסמים. אפשר לשנות עם משתנה MAX_VIEWERS. */
const SEAT_DEFAULT = 100;   // מיועד למנהלים ולחפ"קים, לא לקהל הרחב

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type,X-BHG-Key',
  'Cache-Control': 'no-store'
};
const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { ...cors, 'Content-Type': 'application/json; charset=utf-8' }
  });

/* מרחב שמות: ?ns=test מפריד מצב של גרסת בדיקה מהמצב של האירוע האמיתי.
   בלי הפרמטר מתקבל המפתח הרגיל, ולכן השינוי לא נוגע במה שכבר רץ. */
const stateKey = url => {
  const ns = new URL(url).searchParams.get('ns');
  return ns ? 'state:' + ns.replace(/[^a-z0-9_-]/gi, '').slice(0, 16) : 'state';
};

export default {
  async fetch(req, env) {
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });

    if (req.method === 'GET') {
      // בדיקת חיים, כדי לוודא מהדפדפן שהשרת ענה
      if (new URL(req.url).searchParams.has('ping')) return json({ ok: true });
      // יומן התקלות של המסכים, לקריאה בדפדפן
      // בקשת מקום למכשיר מהקהל
      const join = new URL(req.url).searchParams.get('join');
      if (join) {
        const limit = Number(env.MAX_VIEWERS) || SEAT_DEFAULT;
        const id = String(join).slice(0, 24);
        let seats = [];
        try { seats = JSON.parse((await env.BHG.get('seats')) || '[]'); } catch (e) { seats = []; }
        if (seats.includes(id)) return json({ ok: true, n: seats.length, limit });
        if (seats.length >= limit) return json({ ok: false, full: true, n: seats.length, limit });
        seats.push(id);
        try { await env.BHG.put('seats', JSON.stringify(seats.slice(0, limit))); } catch (e) {}
        return json({ ok: true, n: seats.length, limit });
      }
      if (new URL(req.url).searchParams.has('seats')) {
        let seats = [];
        try { seats = JSON.parse((await env.BHG.get('seats')) || '[]'); } catch (e) { seats = []; }
        return json({ n: seats.length, limit: Number(env.MAX_VIEWERS) || SEAT_DEFAULT });
      }
      if (new URL(req.url).searchParams.has('logs')) {
        let lg = null;
        try { lg = await env.BHG.get('logs'); } catch (e) {}
        return new Response(lg || '[]', {
          headers: { ...cors, 'Content-Type': 'application/json; charset=utf-8' }
        });
      }
      let raw = null;
      try { raw = await env.BHG.get(stateKey(req.url)); } catch (e) { return json(EMPTY); }
      if (!raw) return json(EMPTY);
      return new Response(raw, {
        headers: { ...cors, 'Content-Type': 'application/json; charset=utf-8' }
      });
    }

    if (req.method === 'POST') {
      let pre;
      try { pre = await req.clone().json(); } catch (e) { pre = null; }

      /* דיווח תקלות. בלי סיסמה בכוונה: מסך שנתקע חייב להצליח לדווח גם
         כשהסיסמה פגה. מוגבל בגודל ובכמות כדי שלא יתפח. */
      if (pre && Array.isArray(pre.log)) {
        let cur = [];
        try { cur = JSON.parse((await env.BHG.get('logs')) || '[]'); } catch (e) { cur = []; }
        const add = pre.log.slice(0, 20).map(e => ({
          t: String(e.t || '').slice(0, 24),
          v: String(e.v || '').slice(0, 16),
          k: String(e.k || '').slice(0, 16),
          m: String(e.m || '').slice(0, 300)
        }));
        const next = cur.concat(add).slice(-200);
        try { await env.BHG.put('logs', JSON.stringify(next)); }
        catch (e) { return json({ error: 'log write failed' }, 500); }
        return json({ ok: true, kept: next.length });
      }

      const key = req.headers.get('X-BHG-Key') || '';
      if (!env.ADMIN_PASSWORD || key !== env.ADMIN_PASSWORD)
        return json({ error: 'unauthorized' }, 401);

      const body = pre;
      if (!body) return json({ error: 'bad json' }, 400);

      // איפוס המונה או היומן, לפני אירוע או אחרי בדיקות
      if (body.reset) {
        if (body.reset === 'state' || body.reset === 'all')
          { try { await env.BHG.put(stateKey(req.url), JSON.stringify(EMPTY)); } catch (e) {} }
        if (body.reset === 'seats' || body.reset === 'all')
          { try { await env.BHG.put('seats', '[]'); } catch (e) {} }
        if (body.reset === 'logs' || body.reset === 'all')
          { try { await env.BHG.put('logs', '[]'); } catch (e) {} }
        return json({ ok: true, reset: body.reset });
      }

      // תקרות, כדי ששגיאה בצד הלקוח לא תמלא את האחסון
      const state = {
        approved: Array.isArray(body.approved) ? body.approved.map(String).slice(0, 5000) : [],
        offline: (Array.isArray(body.offline) ? body.offline : []).slice(0, 500).map(o => ({
          id: String(o.id || '').slice(0, 40),
          name: String(o.name || '').slice(0, 80),
          house: String(o.house || '').slice(0, 120),
          goal: Math.max(0, Math.min(1e9, Number(o.goal) || 0)),
          createdAt: String(o.createdAt || '').slice(0, 40)
        })),
        confetti: !!body.confetti,
        // manual = פרסום רק אחרי אישור ידני. ברירת המחדל היא אישור ידני
        manual: body.manual !== false,
        updatedAt: Date.now()
      };
      try { await env.BHG.put(stateKey(req.url), JSON.stringify(state)); }
      catch (e) { return json({ error: 'store write failed' }, 500); }
      return json(state);
    }

    return json({ error: 'method not allowed' }, 405);
  }
};
