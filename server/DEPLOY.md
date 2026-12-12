# הקמת שרת המצב המשותף, חמש דקות

בלי השרת הזה האישורים נשמרים רק בדפדפן שבו לחצת. איתו אפשר לנהל מהטלפון
ולהקרין ממחשב אחר, וכל מי שפותח את הלינק רואה בדיוק את אותם נתונים.

העלות אפס. התוכנית החינמית של Cloudflare מכסה את האירוע בנוחות.

## השלבים

1. היכנס ל-https://dash.cloudflare.com ופתח חשבון אם אין לך. לא נדרש כרטיס אשראי.

2. בתפריט הצד: **Storage & Databases → KV → Create**.
   תן לו שם `bhg` ולחץ Create.

3. בתפריט הצד: **Compute (Workers) → Create → Start with Hello World → Deploy**.
   תן לו שם, למשל `bhg-state`.

4. אחרי הפריסה, **Edit code**: מחק את כל מה שיש בעורך, הדבק את כל התוכן של
   `server/worker.js` מהריפו, ולחץ **Deploy**.

5. **Settings → Bindings → Add → KV namespace**:
   - Variable name: `BHG`  (באותיות גדולות, בדיוק כך)
   - KV namespace: `bhg`
   שמור.

6. **Settings → Variables and Secrets → Add → Secret**:
   - Name: `ADMIN_PASSWORD`
   - Value: הסיסמה שתבחר לממשק הניהול
   שמור. הסיסמה נשמרת רק אצלך ב-Cloudflare, לא בקוד ולא בריפו.

7. העתק את כתובת ה-Worker. היא נראית כך:
   `https://bhg-state.<השם-שלך>.workers.dev`

## חיבור התצוגה לשרת

פתח את מסך הניהול עם הכתובת כפרמטר, פעם אחת בכל מכשיר:

    https://moti370-dev.github.io/beit-hagalgalim/#admin?store=https://bhg-state.xxx.workers.dev

ואת מסך התצוגה:

    https://moti370-dev.github.io/beit-hagalgalim/?store=https://bhg-state.xxx.workers.dev

הכתובת נשמרת במכשיר, ומהפעם הבאה אפשר להיכנס ללינק הרגיל.
בממשק הניהול תתבקש פעם אחת להקליד את הסיסמה.

## בדיקה שהכול עובד

פתח בדפדפן `https://bhg-state.xxx.workers.dev?ping=1`. אמור לחזור `{"ok":true}`.
בראש מסך הניהול, ליד הכותרת, צריך להופיע **שרת** במקום **מקומי**.
