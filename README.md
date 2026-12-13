# Remix VJ Skills · מים ואש

שבעה סקילים ל־Codex שמחברים בין שתי הקלטות, מיקס סטריאו, וידאו שמגיב למוזיקה וקבצים לשיתוף. החבילה כוללת את הקוד של ״מים ואש״, שישה עולמות ב־Metal, דוגמה מקורית שאפשר להריץ ללא חיבור לרשת אחרי התקנת התלויות ומפת האזנה אינטראקטיבית בעברית.

## התחלה מהירה

חלצו את כל הארכיון, פתחו מסוף בתיקיית החבילה והפעילו את הפקודות הבאות. נדרשים Python מגרסה 3.11, ‏FFmpeg ו־FFprobe. בדוגמה אין צורך ב־Demucs או ב־GPU.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
S="$PWD/skills/remix-vj-studio/scripts/studio.py"
python "$S" doctor
python "$S" demo projects/demo --backend cpu --height 360 --fps 24
```

בתיקייה `projects/demo/exports` נמצאים מאסטר WAV, קובצי MP3 בקצבים 128 ו־320, וידאו מלא, עותק קל, דוח בדיקות וקובץ `listen.html` עם נגן. הדמו באורך שמונה שניות. בכל הרצה בחרו תיקיית פלט חדשה.

## התקנה ב־Codex

```sh
python install.py
```

המתקין מעתיק את כל שבע התיקיות יחד אל תיקיית הסקילים של Codex. הוא עוצר אם קיימת שם גרסה קודמת. אפשר להגדיר יעד חלופי באמצעות `--dest`. פתחו שיחה חדשה והפעילו את הסקיל הרצוי. אם חבילות Python מותקנות בסביבה וירטואלית, ציינו לסוכן את הנתיב ל־`.venv/bin/python` בתיקיית החבילה.

| סקיל | שימוש |
|---|---|
| `$remix-vj-studio` | ניהול התהליך המלא, משתי הקלטות עד למסירה |
| `$remix-intake` | קליטת קבצים או קישורים, מדידת קצב והערכת סולם |
| `$remix-stems` | הפרדת שירה, תופים, בס וליווי |
| `$remix-arrange` | חיתוך משפטים, התאמת סולמות, סינתזה ומאסטר |
| `$remix-visuals` | סנכרון מצלמה, צבע וצורה למוזיקה |
| `$remix-deliver` | MP3 קל, וידאו בגודל מוגבל ובדיקות סנכרון |
| `$remix-listening-map` | נגן מקומי עם פרקים, תמונות והסברים בעברית |

## פרויקט עם שני שירים

> $remix-vj-studio נתח את שני השירים שצירפתי. בנה שיחה בין הפזמונים, תן לכלי הנגינה לענות לשירה והכן גרסת VJ מלאה, עותק מתחת ל־30 MB וקובץ MP3 קל.

התקינו את התלויות הנוספות לפי [מדריך הסביבה](skills/remix-vj-studio/references/setup.md). להפרדה נדרש Demucs. הקלטות בקצבים שונים או שינויי גובה צליל דורשים Rubber Band. לקישורים נתמכים נדרש yt-dlp. השתמשו בחומר שיש לכם הרשאה לעבד.

```sh
python "$S" init "first.wav" "second.wav" projects/song --stems --bpm 128
```

עברו על קובצי הניתוח ועל `projects/song/plan.json` לפי [מדריך העריכה](skills/remix-vj-studio/references/score.md). התוכנית הראשונית היא סקיצה אוטומטית. בדקו את הקצב, הסולם והכניסות בהאזנה, קבעו את נקודות החיתוך, כתבו כותרות לפרקים ובחרו את רגעי השיא. השמטת `--stems` תכין עריכה של ההקלטות המלאות. ליצירת מאסטר וקליפ לאחר העריכה הפעילו את הפקודה הבאה.

```sh
python "$S" run projects/song projects/bounce-01 --height 1080 --fps 60 --backend metal --mb 30 --title "רמיקס"
```

במק עם Metal ואמצעי הפיתוח של Swift זמינים ששת העולמות של הקליפ המקורי. במחשב ללא Metal השתמשו ב־`--backend cpu` לקבלת אנימציה פשוטה יותר. מדידת פעילות של ערוצי מיקס מדויקת יותר מהערכת תדרים בקובץ סטריאו יחיד.

## משימות נפרדות

```sh
python "$S" analyze "song.wav" analysis.json
python "$S" mp3 "master.wav" light.mp3 --kbps 128
python "$S" video "master.wav" show.mp4 --bpm 132 --backend metal --height 1080 --fps 60
python "$S" compact show.mp4 share.mp4 --mb 30 --audio "master.wav"
python "$S" check share.mp4 --mb 30 --reference "master.wav"
python "$S" map "master.wav" show.mp4 projects/song/plan.json listen.html --title "רמיקס"
```

הגבלת הנפח נמדדת במיליוני בתים. התהליך בודק את הקובץ בפועל ומשאיר את המקור במקומו. קובץ מפת ההאזנה כולל עותק שמע ותמונות מוטמעים. שמרו אותו לצד החומרים המיועדים לאותו קהל.

## שחזור ובדיקות

[שחזור ״מים ואש״](skills/remix-vj-studio/references/water-fire.md) כולל את מפת התיבות, הקוד של העיבוד והוראות התזמון. שתי ההקלטות המקוריות, ערוצי השירה ומשקלי המודל אינם חלק מהחבילה. כלי העבודה והתלויות החיצוניות מותקנים בנפרד.

```sh
python -m unittest discover -s tests -v
```

הבדיקות מתקינות עותק זמני ומריצות דמו מקומי. הן בודקות את גודל הקובץ, תזמון האודיו, המעברים בין סצנות, המטא־דאטה של הסקילים ותקינות הנגן.
