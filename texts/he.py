"""Hebrew interface text for the whole site.

Every string a user sees lives here, so an English file (en.py) with the
same keys can be added later without touching the templates.
Workout and people names are data, not interface text, so they are not here.

Note: avoid keys named "items", "keys", "values", "get" or "update":
in Jinja, t.faq.items would return the dict method instead of the value.
"""

TEXTS = {
    "lang": "he",
    "dir": "rtl",
    "site_title": "FITTAU | סטודיו לכושר",
    "skip_to_content": "דילוג לתוכן",
    "logo_alt": "FITTAU",
    "home_link_label": "FITTAU, לדף הבית",
    # Price display, e.g. "2,400 ₪". {amount} is filled in by the price filter.
    "price_format": "{amount} ₪",

    # Shown in place of data sections when the database cannot be reached.
    "db_unavailable": {
        "title": "המידע לא נטען כרגע",
        "text": "לא הצלחנו לטעון את סוגי האימונים והמחירים. כדאי לנסות שוב בעוד כמה דקות.",
    },

    # Guest navigation (top bar on desktop, bottom bar on phones).
    "nav": {
        "label": "ניווט ראשי",
        "types": "סוגי אימונים",
        "prices": "מחירים",
        "faq": "שאלות נפוצות",
        "login": "התחברות",
        "register": "הרשמה",
        # Shown instead of login and register after logging in.
        "greeting": "שלום, {name}",
        "logout": "יציאה",
    },

    # Display mode switcher.
    "theme": {
        "button_label": "החלפת מצב תצוגה",
        "current": "מצב תצוגה",
        "light": "בהיר",
        "dark": "כהה",
        "eran": "ערן",
    },

    "hero": {
        "kicker": "FITTAU · סטודיו לכושר",
        "title": "כושר בקצב אישי.",
        "subtitle": "אימונים רגילים ואימונים מיוחדים עם מאמנים מוסמכים, "
                    "מנוי חודשי או שנתי, ולוח אימונים פתוח להרשמה לשבועיים הקרובים.",
        "cta": "הרשמה",
        "types_label": "סוגי האימונים המיוחדים",
    },

    "about": {
        "kicker": "הסטודיו",
        "title": "על הסטודיו",
        "body": "סטודיו אחד, הרבה דרכים להתאמן. אימוני כוח וסיבולת קבוצתיים לאורך "
                "כל השבוע, ולצידם אימונים מיוחדים: פילאטיס, יוגה, קרוספיט, אגרוף "
                "ועוד. כל מנוי כולל עד 3 אימונים רגילים בשבוע ו-2 מיוחדים בחודש "
                "ללא תשלום נוסף.",
        "features": [
            {
                "icon": "dumbbell",
                "title": "אימונים רגילים",
                "text": "עד 20 משתתפים בכל אימון, כלולים במנוי. "
                        "עד 3 אימונים רגילים בשבוע.",
            },
            {
                "icon": "sparkle",
                "title": "אימונים מיוחדים",
                "text": "קבוצות קטנות וסוגי אימון מגוונים. "
                        "2 אימונים מיוחדים בחודש ללא תשלום.",
            },
            {
                "icon": "calendar",
                "title": "הרשמה מהאתר",
                "text": "לוח אימונים ל-14 הימים הקרובים, "
                        "עם הרשמה וביטול ישירות מהאתר.",
            },
        ],
    },

    "types": {
        "kicker": "האימונים",
        "title": "סוגי האימונים המיוחדים",
        "intro": "אימונים רגילים כלולים במנוי. בכל חודש יש גם 2 אימונים "
                 "מיוחדים ללא תשלום, וכל אימון מיוחד נוסף הוא בתשלום.",
        # Shown in the small tab on top of each card.
        "difficulty": "קושי {level} מתוך 5",
        "max_participants": "עד {count} משתתפים",
    },

    "prices": {
        "kicker": "המנויים",
        "title": "מחירי מסלולים",
        "intro": "המנוי מתחיל היום, או ביום שאחרי סיום המנוי הנוכחי.",
        # Plan names by plan type code (the code comes from the database).
        "plan_names": {
            "MONTHLY": "מנוי חודשי",
            "ANNUAL": "מנוי שנתי",
        },
        "duration_one": "לחודש אחד",
        "duration_many": "ל-{months} חודשים",
        "per_month": "{amount} לחודש בממוצע",
        "featured_tag": "הכי משתלם",
        "saving": "חיסכון של {amount} לעומת 12 חודשים במנוי חודשי",
        "included_title": "מה כלול",
        "included": [
            "עד 3 אימונים רגילים בשבוע",
            "2 אימונים מיוחדים ללא תשלום בכל חודש",
            "הרשמה לאימונים עד 14 יום מראש",
        ],
        "cta": "הרשמה",
    },

    "faq": {
        "kicker": "שאלות",
        "title": "שאלות נפוצות",
        "intro": "כל מה שכדאי לדעת לפני האימון הראשון.",
        "questions": [
            {
                "q": "כמה אימונים רגילים אפשר בשבוע?",
                "a": "עד 3 הרשמות פעילות לאימונים רגילים בכל שבוע, מיום ראשון "
                     "עד שבת. השבוע נקבע לפי תאריך האימון. אימונים מיוחדים "
                     "לא נספרים במכסה הזו.",
            },
            {
                "q": "מה כלול באימונים המיוחדים?",
                "a": "בכל חודש קלנדרי 2 אימונים מיוחדים ללא תשלום, לפי תאריך "
                     "האימון. מהאימון המיוחד השלישי באותו חודש משלמים לפי "
                     "מחיר הסוג. המחיר מוצג לאישור לפני ההרשמה.",
            },
            {
                "q": "כמה זמן מראש אפשר להירשם?",
                "a": "עד 14 יום מראש, ועד תחילת האימון.",
            },
            {
                "q": "אפשר לבטל הרשמה?",
                "a": "כן, עד תחילת האימון. אחרי ביטול אי אפשר להירשם שוב "
                     "לאותו אימון, אבל אפשר להירשם לכל אימון אחר בלוח.",
            },
            {
                "q": "יש החזר על ביטול?",
                "a": "לא. על אימון מיוחד בתשלום אין החזר. ביטול של אימון "
                     "מיוחד ללא תשלום מפנה את הזכאות לאימון מיוחד אחר באותו "
                     "חודש, וביטול של אימון רגיל מפנה מקום במכסה השבועית.",
            },
            {
                "q": "מה צריך כדי להתחיל?",
                "a": "הרשמה באתר, אישור מנהל, רכישת מנוי וחתימה על הצהרת "
                     "בריאות. על ההצהרה אפשר לחתום כבר בהרשמה, או מאוחר יותר "
                     "באזור האישי.",
            },
            {
                "q": "כמה זמן נמשך אימון?",
                "a": "כל האימונים בסטודיו נמשכים 60 דקות.",
            },
        ],
    },

    "register": {
        "page_title": "הרשמה | FITTAU",
        "title_lines": ["מתחילים", "להתאמן."],
        "subtitle": "ממלאים את הטופס פעם אחת, וזהו.",
        "steps_label": "שלבי ההרשמה",
        "steps": [
            {"title": "שליחת הבקשה", "text": "ממלאים את הפרטים בטופס"},
            {"title": "אישור מנהל", "text": "עד האישור החשבון ממתין"},
            {"title": "רכישת מנוי", "text": "חודשי או שנתי"},
        ],
        "form_title": "הרשמה",
        "personal": "פרטים אישיים",
        "address": "כתובת",
        "account": "פרטי התחברות",
        "full_name": "שם מלא",
        "id_number": "תעודת זהות",
        "id_number_hint": "9 ספרות",
        "birth_date": "תאריך לידה",
        "phone_number": "טלפון נייד",
        "phone_number_hint": "050-0000000",
        "city": "עיר",
        "street": "רחוב",
        "house_number": "מספר בית",
        "email": "דוא\"ל",
        "email_hint": "name@example.com",
        "password": "סיסמה",
        "password_hint": "לפחות 8 תווים",
        "confirm_password": "אימות סיסמה",
        "health_title": "הצהרת בריאות",
        "health_text": "אין לי מגבלה רפואית שמונעת ממני להתאמן, והפרטים שמסרתי נכונים.",
        "health_note": "אפשר לאשר גם אחר כך, אבל בלי הצהרה המנוי לא ייכנס לתוקף.",
        "submit": "שליחת הבקשה",
        "have_account": "כבר יש חשבון?",
        "login_link": "להתחברות",
        "error_summary": "הבקשה לא נשלחה. יש לתקן את השדות המסומנים ולהזין שוב את הסיסמה.",
        "errors": {
            "required": "שדה חובה",
            "too_long": "אפשר להזין עד {count} תווים",
            "id_number": "תעודת זהות היא בדיוק 9 ספרות",
            "id_exists": "תעודת הזהות הזו כבר רשומה במערכת",
            "birth_date": "יש להזין תאריך תקין שכבר עבר",
            "phone_number": "יש להזין מספר נייד ישראלי, למשל 050-0000000",
            "house_number": "יש להזין מספר שלם וחיובי",
            "email": "כתובת הדוא\"ל לא תקינה",
            "email_exists": "כתובת הדוא\"ל הזו כבר רשומה במערכת",
            "password": "הסיסמה צריכה לכלול לפחות 8 תווים",
            "confirm_password": "הסיסמאות לא זהות",
        },
    },

    "login": {
        "page_title": "התחברות | FITTAU",
        "title": "טוב לראות אותך שוב.",
        "subtitle": "מתאמנים ומנהלים מתחברים מאותו מסך.",
        "form_title": "התחברות",
        "email": "דוא\"ל",
        "password": "סיסמה",
        "submit": "התחברות",
        "no_account": "עוד אין חשבון?",
        "register_link": "להרשמה",
        # The same text for a wrong email and for a wrong password.
        "error": {
            "title": "הפרטים לא תואמים",
            "text": "כדאי לבדוק את הדוא\"ל והסיסמה ולנסות שוב",
        },
    },

    "pending": {
        "page_title": "הבקשה התקבלה | FITTAU",
        "title": "הבקשה התקבלה.",
        "text": "היא ממתינה לאישור מנהל. אחרי האישור אפשר יהיה לרכוש מנוי ולהירשם לאימונים.",
        "plans_title": "בינתיים, כדאי להכיר את המסלולים",
    },

    # Placeholder until the real personal page is built.
    "personal": {
        "page_title": "האזור האישי | FITTAU",
        "title": "שלום, {name}",
        "text": "החשבון אושר. רכישת מנוי והרשמה לאימונים יופיעו כאן בקרוב.",
    },

    "admin_pending": {
        "page_title": "ממתינים לאישור | FITTAU",
        "title": "ממתינים לאישור",
        "count_one": "בקשה אחת ממתינה",
        "count_many": "{count} בקשות ממתינות",
        "full_name": "שם מלא",
        "phone": "טלפון",
        "email": "דוא\"ל",
        "date": "תאריך רישום",
        "health": "הצהרת בריאות",
        "health_signed": "חתומה",
        "health_missing": "לא חתומה",
        "action": "פעולה",
        "approve": "אישור",
        "approve_label": "אישור הבקשה של {name}",
        "approved": "הבקשה של {name} אושרה",
        "not_waiting": "הבקשה כבר לא ממתינה לאישור",
        "empty": "אין בקשות ממתינות. אפשר לנשום.",
    },

    # Full-page messages (message.html).
    "no_access": {
        "title": "אין הרשאה לעמוד הזה",
        "text": "העמוד פתוח רק לסוג אחר של משתמשים.",
    },
    "server_problem": {
        "title": "משהו לא עבד",
        "text": "אין כרגע חיבור לנתונים. כדאי לנסות שוב בעוד כמה דקות.",
    },
    "back_home": "לדף הבית",

    "footer": {
        "tagline": "סטודיו לכושר עם אימונים רגילים ומיוחדים.",
        "rights": "© {year} FITTAU",
    },
}
