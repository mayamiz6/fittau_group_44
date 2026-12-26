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
        "body": "ב-FITTAU יש 26 אימונים קבועים בכל שבוע: 22 אימונים רגילים "
                "ו-4 אימונים מיוחדים. כל אימון נמשך 60 דקות, וכל אימון מיוחד "
                "מועבר על ידי מאמן או מאמנת עם הסמכה לסוג האימון.",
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

    "footer": {
        "tagline": "סטודיו לכושר עם אימונים רגילים ומיוחדים.",
        "rights": "© {year} FITTAU",
    },
}
