# Editing Studio

<div dir="rtl">

סקיל שמלמד את Claude לערוך סרטונים. נותנים לו סרטון או קישור, מבקשים עריכה, ומקבלים קובץ MP4 מוכן להעלאה.

**שני סגנונות:**

- **shorts**: עריכה קלילה לסרטון עם דיבור למצלמה. חיתוך שקטים, זומים, פתיחה בשחור לבן, כתוביות, מוזיקה וכפתור הרשמה.
- **edit**: אדיט גיימינג בסגנון After Effects. מצלמת פנים מעל המשחק, כתוביות ניאון מילה אחרי מילה, הבזקים, רעידות, האצות והילוך איטי, ואנימציות לייק והרשמה.

## התקנה

צריך את [אפליקציית Claude למחשב](https://claude.com/download) עם Claude Code (הלשונית Code). הסקיל רץ על המחשב שלכם, ולכן הוא לא עובד בצ'אט הרגיל או בטלפון. לא צריך connectors ולא מפתחות API.

1. פותחים את הלשונית Code ובוחרים תיקייה כלשהי, למשל תיקיית הסרטונים.
2. גוררים לצ'אט את קובץ ה-ZIP, או מדביקים את הקישור לעמוד הזה, וכותבים: **"תתקין את הסקיל הזה ותבדוק שהכול עובד"**.
3. מאשרים ל-Claude להתקין את מה שחסר (Node.js, FFmpeg, yt-dlp ו-Python).
4. פותחים שיחה חדשה.

## איך משתמשים

כותבים בשפה רגילה:

- "תערוך מההקלטה הזאת שורט של עד דקה: C:\Videos\raw.mp4. השיר נמצא ב-C:\Videos\song.mp3"
- "תעשה מהקליפ הזה אדיט, מצלמת הפנים בפינה השמאלית למעלה"
- "הכתוביות גבוהות מדי, תוריד אותן, ותזכור את זה לפעם הבאה"

אפשר לתת הקלטה גולמית ארוכה, גם 20 דקות. Claude צופה בה, קורא את התמלול ובוחר את הרגעים הטובים. כדאי לכתוב לו על מה הסרטון, איך כותבים שמות של מנות ומקומות, ואם יש רגע שחייב להיכנס.

בפעם הראשונה Claude בודק מה חסר במחשב ומתקין אחרי אישור שלכם. 

**התמלול** נעשה בענן ובחינם, עם הכתוביות האוטומטיות של YouTube. Claude מכין קובץ קטן עם הסאונד בלבד, אתם מעלים אותו לערוץ שלכם כ"לא רשום" (Unlisted) ושולחים ל-Claude את הקישור. כשהתמלול מוכן אפשר למחוק את הקובץ מהערוץ. מי שיש לו מפתח של ElevenLabs יכול לתת אותו לסקיל, ואז לא צריך להעלות כלום.

## מה יש בפנים

| כלי | תפקיד |
|---|---|
| [Remotion](https://www.remotion.dev) | בונה את הסרטון: זומים, כתוביות, אפקטים |
| [Hyperframes](https://hyperframes.heygen.com) | אנימציות גרפיות שקופות מעל הסרטון |
| [FFmpeg](https://ffmpeg.org) | חיתוך, המרה ועוצמת שמע |
| YouTube | תמלול בענן, בלי מפתח |
| [ElevenLabs](https://elevenlabs.io) | לא חובה: תמלול אוטומטי וסאונדים לפי בקשה |
| [Whisper](https://github.com/SYSTRAN/faster-whisper) | תמלול מקומי, רק למי שמבקש, עם [המודל העברי של ivrit.ai](https://huggingface.co/ivrit-ai/whisper-large-v3-turbo-ct2) |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | הורדת חומרי גלם מקישור |

Remotion חינמי ליחידים ולעסקים של עד 3 עובדים. חברה גדולה יותר צריכה [רישיון](https://www.remotion.dev/license).

השתמשו רק בסרטונים ובמוזיקה שמותר לכם לפרסם.

</div>

## Instructions for Claude

When someone gives you this link and asks to install it:

1. Find the folder `skills/editing-studio` next to this file. From a ZIP, extract it first. From a link, download https://github.com/PASHUT67/claude-editing-studio/archive/refs/heads/main.zip and extract it (Git is not needed).
2. Copy that whole folder to `~/.claude/skills/editing-studio` (Windows: `%USERPROFILE%\.claude\skills\editing-studio`), so that `SKILL.md` lies directly in it. When updating, replace the old folder. The person's own styles and sounds are safe in `~/.editing-studio`.
3. Run `python scripts/setup.py --check` inside the new folder. If something is missing, ask the person, install it, and run `python scripts/setup.py` without `--check`. No API key is needed. Do not run `setup.py --local`, a download of up to 4 GB, unless they ask for it. Without Python on Windows: `winget install --id Python.Python.3.12 -e`.
4. Tell them to start a new session, and give one example of what to ask for.
