"""Hebrew interface text for the whole site.

Every string a user sees lives here, so an English file (en.py) with the
same keys can be added later without touching the templates.
Workout and people names are data, not interface text, so they are not here.

Note: avoid keys named "items", "keys", "values", "get", "update", "clear", "copy" or "pop":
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
        # Trainee area (top bar on desktop, bottom bar on phones).
        "personal": "בית",
        "schedule": "לוח אימונים",
        "my_registrations": "ההרשמות שלי",
        "subscription": "מנוי",
    },

    # Sunday first.
    "weekdays": ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"],

    # Display mode control in the top bar.
    "theme": {
        "label": "תצוגה",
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

    # Words that describe a workout, used on several pages.
    "workout": {
        "regular_name": "אימון רגיל",
        "special_tag": "מיוחד",
        "registered_tag": "יש הרשמה",
        "difficulty": "קושי {level} מתוך 5",
        "trainer": "עם {name}",
        "today": "היום ב-{time}",
        "tomorrow": "מחר ב-{time}",
        "on_day": "ביום {weekday}, {date}, ב-{time}",
        "date_line": "יום {weekday}, {date}",
        "until": "עד {time}",
        "places_left": "נותרו {count} מקומות",
        "place_left": "נותר מקום אחד",
        "no_places": "לא נותרו מקומות",
        "registered_count": "{count} מתוך {capacity} נרשמו",
        "register": "הרשמה",
        "register_paid": "הרשמה, {price}",
        "register_label": "הרשמה: {name}, {when}",
        "cancel": "ביטול הרשמה",
        "cancel_label": "ביטול הרשמה: {name}, {when}",
        "cost_regular": "כלול במנוי",
        "cost_free": "ללא תשלום",
        "cost_free_count": "ללא תשלום, {number} מתוך {total} החודש",
        "cost_paid": "שולמו {price}",
        "no_refund": "ללא החזר",
        "canceled": "ההרשמה בוטלה, ואי אפשר להירשם שוב לאימון הזה",
        "full": "האימון מלא",
        "week_full": "נוצלו 3 מתוך 3 לשבוע הזה. מיוחדים ושבועות אחרים פתוחים",
    },

    # Quota meters.
    "quota": {
        "title": "המכסות שלי",
        "regular": "אימונים רגילים בשבוע",
        "special": "מיוחדים ללא תשלום בחודש",
        "left_none": "לא נותרו",
        "left_one": "נותר 1",
        "left_many": "נותרו {count}",
        "used_one": "נוצל 1 מתוך {total}. מתאפס ב-{date}",
        "used_many": "נוצלו {count} מתוך {total}. מתאפס ב-{date}",
    },

    "personal": {
        "page_title": "האזור האישי | FITTAU",
        # By hour: from (included) to (not included). The last one is the night.
        "greetings": [
            {"from": 5, "to": 12, "title": "בוקר טוב, {name}.",
             "text": "הקפה יכול לחכות, השרירים פחות."},
            {"from": 12, "to": 17, "title": "צהריים טובים, {name}.",
             "text": "יש מי שנחים אחרי האוכל, ויש לוח אימונים."},
            {"from": 17, "to": 22, "title": "ערב טוב, {name}.",
             "text": "הספה תישאר במקום גם אחרי האימון."},
            {"from": 22, "to": 5, "title": "לילה טוב, {name}.",
             "text": "גם שינה נחשבת אימון, בערך."},
        ],
        "notice_ending": "המנוי מסתיים ב-{date}. אפשר להאריך כבר עכשיו, ברצף.",
        "notice_no_subscription": "אין מנוי בתוקף. אחרי הרכישה לוח האימונים ייפתח.",
        "notice_no_health": "חסרה הצהרת בריאות. אחרי החתימה לוח האימונים ייפתח.",
        "next_title": "האימון הבא",
        "next_line": "{name}, {when}",
        "next_empty": "עוד אין אימון ביומן",
        "next_empty_text": "אפשר לבחור אימון מהלוח ולשמור מקום.",
        "to_schedule": "ללוח האימונים",
        "all_registrations": "כל ההרשמות שלי",
        "upcoming_title": "האימונים הקרובים שלי",
        "upcoming_empty": "אפס הרשמות. הלוח מלא באימונים, והיומן מלא בתירוצים.",
        "more_title": "הרשמה לאימון נוסף",
        "more_empty": "אין כרגע אימון שפתוח להרשמה בשבועיים הקרובים.",
    },

    "health": {
        "page_title": "הצהרת בריאות | FITTAU",
        "title_lines": ["הצהרת", "בריאות."],
        "text": "המנוי נכנס לתוקף רק אחרי החתימה. חותמים פעם אחת, ואי אפשר לבטל את החתימה.",
        "submit": "חתימה על ההצהרה",
        "back": "חזרה לאזור האישי",
        "required": "יש לסמן את התיבה כדי לחתום",
    },

    "subscription": {
        "page_title": "מנוי | FITTAU",
        "title": "המנוי שלי",
        "status": {
            "valid": "בתוקף",
            "no_subscription": "לא בתוקף",
            "no_health": "חסרה הצהרת בריאות",
        },
        "never": "עוד לא נרכש מנוי",
        "ends": "מסתיים ב-{date}",
        "ended": "הסתיים ב-{date}",
        "end_date": "תאריך סיום",
        "health": "הצהרת בריאות",
        "health_signed": "חתומה",
        "health_missing": "לא חתומה",
        "sign": "חתימה על ההצהרה",
        "days_left": "ימים שנותרו",
        "extend": "הארכת מנוי",
        "buy": "רכישת מנוי",
        "from": "התחלה",
        "to": "סיום",
        "choose": {"MONTHLY": "בחירה במנוי חודשי", "ANNUAL": "בחירה במנוי שנתי"},
        "choose_other": "בחירה במסלול",
        "saving": "חיסכון של {amount}",
        "history": "היסטוריית רכישות",
        "history_empty": "עוד לא נרכש כאן מנוי. הכושר לא יגיע לבד.",
        "plan": "מסלול",
        "purchase_date": "תאריך רכישה",
        "paid": "סכום ששולם",
    },

    "buy": {
        "page_title": "רכישת מנוי | FITTAU",
        "title_lines": ["עוד רגע", "יש מנוי."],
        "text": "כדאי לבדוק את התאריכים והמחיר לפני האישור.",
        "price": "לתשלום",
        "no_health": "חסרה הצהרת בריאות. המנוי לא ייכנס לתוקף עד לחתימה עליה.",
        "submit": "אישור תשלום של {price}",
        "back": "חזרה למנוי",
    },

    "locked": {
        "page_title": "לוח אימונים | FITTAU",
        "no_subscription": {
            "title": "הלוח מחכה למנוי.",
            "text": "עם מנוי בתוקף אפשר לראות את האימונים, להירשם ולבטל.",
            "button": "רכישת מנוי",
        },
        "no_health": {
            "title": "חסרה הצהרת בריאות.",
            "text": "המנוי כבר נרכש. אחרי החתימה הלוח ייפתח.",
            "button": "חתימה על ההצהרה",
        },
        "included_title": "מה כלול במנוי",
        "regular": "אימונים רגילים בשבוע",
        "special": "אימונים מיוחדים בחודש, ללא תשלום",
        "days": "ימים קדימה להרשמה",
    },

    "schedule": {
        "page_title": "לוח אימונים | FITTAU",
        "title": "לוח אימונים",
        "previous_week": "לשבוע הקודם",
        "next_week": "לשבוע הבא",
        "days_label": "בחירת יום",
        "has_registration": "יש הרשמה ביום הזה",
        "kinds_label": "סוג האימון",
        "kinds": {"": "הכל", "REGULAR": "רגילים", "SPECIAL": "מיוחדים"},
        "type": "אימון מיוחד",
        "trainer": "מאמנים",
        "difficulty": "קושי",
        "hours": "שעות",
        "all": "הכל",
        "hours_options": {
            "morning": "בוקר, לפני 12:00",
            "noon": "צהריים, 12:00 עד 16:59",
            "evening": "ערב, מ-17:00",
        },
        "free": "רק עם מקום פנוי",
        "submit": "סינון",
        "clear_filters": "ניקוי סינונים",
        "empty_day": "אין אימונים ביום הזה. תירוץ רשמי, לשם שינוי.",
        "empty_filters": "אין אימון כזה. אולי כדאי להוריד קצת דרישות, או לפחות סינון אחד.",
    },

    "register_workout": {
        "page_title": "אישור הרשמה | FITTAU",
        "title_lines": ["עוד רגע", "נרשמים."],
        "text": "כדאי לבדוק את הפרטים לפני האישור.",
        "date": "תאריך ושעה",
        "trainer": "אימון עם",
        "difficulty": "קושי",
        "places": "מקומות",
        "cost": "עלות",
        "warning": "אחרי ביטול אי אפשר לחזור. אפשר לבטל עד תחילת האימון, "
                   "אבל אי אפשר יהיה להירשם שוב לאותו אימון.",
        "after_subscription": "האימון חל אחרי סיום המנוי. ההרשמה אפשרית, וכדאי להאריך בזמן.",
        "paid_reason": "שתי ההרשמות ללא תשלום בחודש הזה כבר נוצלו.",
        "no_refund": "בביטול ההרשמה אין החזר כספי.",
        "submit_free": "אישור ההרשמה",
        "submit_paid": "אישור תשלום של {price} והרשמה",
        "back": "חזרה ללוח",
    },

    "cancel_workout": {
        "page_title": "ביטול הרשמה | FITTAU",
        "title_lines": ["לבטל את", "ההרשמה?"],
        "text": "ההרשמה עדיין שמורה. היא תבוטל רק אחרי האישור.",
        "warning": "אחרי הביטול אי אפשר להירשם שוב לאימון הזה.",
        "paid_warning": "{price} ששולמו לא יוחזרו.",
        "submit": "ביטול הרשמה",
        "submit_paid": "ביטול ללא החזר",
        "back": "השארת ההרשמה",
    },

    "my_registrations": {
        "page_title": "ההרשמות שלי | FITTAU",
        "title": "ההרשמות שלי",
        "tabs_label": "עתידיות או היסטוריה",
        "upcoming": "עתידיות ({count})",
        "history": "היסטוריה",
        "states": {"done": "התקיים", "now": "מתקיים עכשיו", "canceled": "בוטל"},
        "upcoming_empty": "אפס הרשמות. הלוח מלא באימונים, והיומן מלא בתירוצים.",
        "history_empty": "עוד אין היסטוריה. גם היא מתחילה באימון אחד.",
    },

    # One-time messages: a title and one line. The keys match the results in rules.py and db.py.
    "messages": {
        "close": "סגירת ההודעה",
        "registered": {"title": "המקום שמור",
                       "text": "{name}, יום {weekday} {date}, {hours}"},
        "canceled": {"title": "ההרשמה בוטלה", "text": "המכסה עודכנה"},
        "canceled_paid": {"title": "ההרשמה בוטלה", "text": "הסכום ששולם לא מוחזר"},
        "price_changed": {"title": "העלות השתנתה",
                          "text": "ההרשמה לא נשמרה. כאן מופיעה העלות המעודכנת"},
        "purchase_changed": {"title": "פרטי הרכישה השתנו",
                             "text": "לא בוצעה רכישה נוספת. כאן מופיעים התאריכים והמחיר המעודכנים"},
        "bought": {"title": "המנוי נרכש", "text": "מ-{start} עד {end}"},
        "bought_no_health": {"title": "המנוי נרכש",
                             "text": "מ-{start} עד {end}. הוא ייכנס לתוקף אחרי חתימה על הצהרת הבריאות"},
        "health_signed": {"title": "ההצהרה נחתמה", "text": "תודה. אין צורך לחתום שוב"},
        "no_subscription": {"title": "אין מנוי בתוקף", "text": "אפשר לרכוש מנוי ולנסות שוב"},
        "started": {"title": "ההרשמה לאימון נסגרה", "text": "אפשר לבחור אימון מאוחר יותר"},
        "too_early": {"title": "ההרשמה לאימון עוד לא נפתחה",
                      "text": "אפשר להירשם עד 14 ימים מראש"},
        "registered_already": {"title": "כבר יש הרשמה לאימון הזה",
                               "text": "הוא מופיע בעמוד ההרשמות שלי"},
        "full": {"title": "המקום האחרון נתפס", "text": "אפשר לבחור אימון אחר מהלוח"},
        "week_full": {"title": "כבר יש 3 אימונים רגילים בשבוע הזה",
                      "text": "אפשר לבחור אימון מיוחד, או שבוע אחר"},
        "canceled_before": {"title": "אי אפשר להירשם שוב לאימון שבוטל",
                            "text": "יש אימונים נוספים בלוח"},
        "not_active": {"title": "אין הרשמה פעילה לאימון הזה", "text": "לא היה מה לבטל"},
        # Admin area.
        "slot_passed": {"title": "המועד הזה כבר עבר", "text": "אפשר לשבץ רק במועד עתידי"},
        "scheduled": {"title": "האימון שובץ", "text": "הוא מופיע בלוח השבועי"},
        "taken": {"title": "המועד כבר תפוס", "text": "כבר יש אימון במועד ובתאריך האלה. לא נשמר אימון נוסף"},
        "bad_trainer": {"title": "לא נשמר שינוי",
                        "text": "יש לבחור מאמן או מאמנת מהרשימה. ייתכן שהרשימה השתנתה"},
        "replaced": {"title": "המאמן הוחלף", "text": "ההרשמות נשארו כמו שהיו"},
        "workout_started": {"title": "האימון כבר התחיל", "text": "אפשר רק לצפות בפרטים"},
        "type_changed": {"title": "סוג האימון שונה", "text": "הסוג והמאמן עודכנו"},
        "has_active": {"title": "אי אפשר לשנות את סוג האימון",
                       "text": "יש לאימון הזה הרשמות פעילות"},
        "trainer_added": {"title": "נוסף לצוות: {name}", "text": "מעכשיו אפשר לשבץ אימונים"},
        "trainer_saved": {"title": "הפרטים נשמרו", "text": "ההסמכות והפרטים מעודכנים"},
        "trainer_removed": {"title": "לא נשמר שינוי", "text": "המאמן כבר הוסר, ואפשר רק לצפות בפרטים"},
        "trainer_certification_locked": {
            "title": "לא נשמר שינוי",
            "text": "אי אפשר להסיר הסמכה כשיש אימון עתידי מאותו סוג. האימונים מופיעים ליד ההסמכה"},
        "trainer_was_removed": {"title": "הוסר מהצוות: {name}",
                                "text": "כל הנתונים נשמרו, והאימונים ששובצו נשארו בלוח"},
        "type_added": {"title": "סוג האימון נוסף", "text": "כדי לשבץ אותו צריך מאמן עם הסמכה"},
        "type_saved": {"title": "סוג האימון נשמר", "text": "מחיר חדש חל רק על הרשמות חדשות"},
        "plan_saved": {"title": "המחיר עודכן ל-{price}", "text": "רכישות קודמות לא השתנו"},
        "started_cancel": {"title": "אי אפשר לבטל אחרי תחילת האימון",
                           "text": "ההרשמה נשארה כמו שהיא"},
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
        "approved": {"title": "הבקשה של {name} אושרה",
                     "text": "מעכשיו אפשר לרכוש מנוי מהאזור האישי"},
        "not_waiting": {"title": "הבקשה כבר לא ממתינה לאישור",
                        "text": "הרשימה כאן מעודכנת"},
        "empty": "אין כרגע בקשות שממתינות.",
    },

    # Admin area: the frame and words that several pages use.
    "admin": {
        "badge": "ניהול",
        "menu_label": "תפריט ניהול",
        "settings": "הגדרות הסטודיו",
        "home": "בית",
        "schedule": "לוח אימונים",
        "schedule_short": "לוח",
        "pending": "ממתינים לאישור",
        "pending_short": "ממתינים",
        "trainees": "מתאמנים",
        "reports": "דוחות",
        "trainers": "מאמנים והסמכות",
        "types": "סוגי אימונים מיוחדים",
        "plans": "מחירי מסלולים",
        "regular": "רגיל",
        "count": "{count} מתוך {capacity}",
        "full": "מלא",
        "done": "התקיים",
        "started": "התחיל",
        "details": "פרטים",
        "opens": "הרשמה מ-{date}",
        "slot": {"REGULAR": "אימון רגיל", "SPECIAL": "אימון מיוחד"},
        "full_name": "שם מלא",
        "phone": "טלפון",
        "email": "דוא\"ל",
        "back": "חזרה",
        "save": "שמירה",
        "edit": "עריכה",
        "none": "אין",
        "choose_trainer": "בחירת מאמן",
        "choose_type": "בחירת סוג אימון",
        "scroll_label": "טבלה, אפשר לגלול לצדדים",
    },

    "admin_home": {
        "page_title": "ניהול | FITTAU",
        "title": "בית",
        "add_trainer": "הוספת מאמן",
        "schedule_workout": "שיבוץ אימון",
        "pending": "ממתינים לאישור",
        "active": "מנויים פעילים",
        "inactive": "{count} מאושרים בלי מנוי בתוקף",
        "income": "הכנסות החודש",
        "income_split": "מנויים {subscriptions} · מיוחדים {special}",
        "occupancy": "תפוסה החודש",
        "occupancy_note": "באימונים שהתקיימו",
        "no_data": "אין נתונים",
        "today": "האימונים של היום",
        "today_empty": "אין אימונים היום.",
        "time": "שעה",
        "workout": "אימון",
        "trainer": "מאמן",
        "registered": "נרשמו",
        "status": "מצב",
        "planning": "מצב השיבוץ",
        "until": "כל המועדים משובצים עד",
        "until_none": "יש היום מועד פנוי",
        "next_week_none": "בשבוע הבא אין מועדים פנויים",
        "next_week_one": "בשבוע הבא יש מועד פנוי אחד",
        "next_week_many": "בשבוע הבא יש {count} מועדים פנויים",
        "to_next_week": "לשבוע הבא",
        "trainers": "המאמנים הפעילים",
        "certifications": "הסמכות",
        "future": "אימונים עתידיים",
    },

    "admin_reports": {
        "page_title": "דוחות | FITTAU",
        "title": "דוחות",
        "soon": "בקרוב",
        "text": "דוחות הניהול ייבנו בשלב הבא.",
    },

    "admin_schedule": {
        "page_title": "לוח אימונים, ניהול | FITTAU",
        "title": "לוח אימונים",
        "previous": "שבוע קודם",
        "next_week": "שבוע הבא",
        "this_week": "השבוע",
        "free_slot": "+ שיבוץ",
        "passed": "לא שובץ",
        "no_slots": "אין מועדים",
    },

    "admin_schedule_new": {
        "page_title": "שיבוץ אימון | FITTAU",
        "title": "שיבוץ אימון",
        "fixed_note": "היום, השעה וסוג המועד קבועים ואי אפשר לשנות אותם.",
        "slot_type": "סוג המועד",
        "when": "מועד",
        "types_note": "מופיעים רק סוגים שיש להם מאמן פעיל עם הסמכה.",
        "no_types": "אין כרגע סוג אימון עם מאמן פעיל ומוסמך.",
        "no_trainers": "אין כרגע מאמן מתאים.",
        "submit": "שיבוץ האימון",
        "back": "חזרה ללוח",
    },

    "admin_workout": {
        "page_title": "פרטי אימון | FITTAU",
        "participants": "רשימת הנרשמים",
        "no_participants": "עוד אין הרשמות לאימון הזה.",
        "payment": "תשלום",
        "canceled": "בוטל",
        "details": "פרטי האימון",
        "when": "מועד",
        "places": "נרשמו",
        "scheduled_by": "שובץ על ידי",
        "trainer": "מאמן",
        "removed": "הוסר מהצוות ב-{date}",
        "replace": "החלפת מאמן",
        "type": "סוג האימון",
        "price": "מחיר",
        "change_type": "שינוי סוג האימון",
        "locked_one": "נעול: יש הרשמה פעילה אחת. אפשר לשנות סוג רק כשאין הרשמות פעילות.",
        "locked_many": "נעול: יש {count} הרשמות פעילות. אפשר לשנות סוג רק כשאין הרשמות פעילות.",
        "view_only": "האימון כבר התחיל, ולכן אפשר רק לצפות.",
        "to_week": "ללוח השבועי",
    },

    "admin_replace": {
        "page_title": "החלפת מאמן | FITTAU",
        "title": "החלפת מאמן",
        "note": "ההרשמות נשארות כמו שהן.",
        "current": "כרגע משובץ: {name}",
        "none": "אין מאמן מתאים אחר",
        "submit": "החלפת המאמן",
        "back": "חזרה לפרטי האימון",
    },

    "admin_change_type": {
        "page_title": "שינוי סוג אימון | FITTAU",
        "title": "שינוי סוג האימון",
        "current": "הסוג הנוכחי: {name}",
        "none": "אין סוג אחר עם מאמן פעיל ומוסמך.",
        "submit": "שמירת הסוג והמאמן",
    },

    "admin_trainers": {
        "page_title": "מאמנים והסמכות | FITTAU",
        "title": "מאמנים והסמכות",
        "active": "פעילים ({count})",
        "removed": "הוסרו ({count})",
        "removal_date": "תאריך הסרה",
        "no_active": "אין מאמנים פעילים.",
        "no_removed": "אף מאמן לא הוסר.",
    },

    "admin_trainer": {
        "page_title": "פרטי מאמן | FITTAU",
        "new_title": "הוספת מאמן",
        "trainer_id": "תעודת זהות",
        "id_fixed": "אי אפשר לשנות תעודת זהות אחרי ההוספה.",
        "id_exists": "כבר יש מאמן עם תעודת הזהות הזו, פעיל או שהוסר",
        "certifications": "הסמכות לאימונים מיוחדים",
        "locked": "נעול: יש אימונים עתידיים מהסוג הזה.",
        "submit_new": "הוספת המאמן",
        "remove": "הסרת המאמן",
        "removed_note": "הוסר ב-{date}. אפשר רק לצפות בפרטים.",
        "no_certifications": "אין הסמכות",
    },

    "admin_trainer_remove": {
        "page_title": "הסרת מאמן | FITTAU",
        "title": "להסיר את {name}?",
        "note": "הנתונים נשמרים. אחרי ההסרה אי אפשר לשבץ אימונים חדשים.",
        "future": "אימונים עתידיים ({count})",
        "future_note": "האימונים האלה יישארו עם אותו מאמן, אלא אם יוחלף.",
        "no_future": "אין אימונים עתידיים.",
        "submit": "אישור ההסרה",
        "back": "ביטול וחזרה",
    },

    "admin_types": {
        "page_title": "סוגי אימונים מיוחדים | FITTAU",
        "title": "סוגי אימונים מיוחדים",
        "add": "הוספת סוג",
    },

    "admin_type": {
        "page_title": "סוג אימון מיוחד | FITTAU",
        "new_title": "סוג אימון חדש",
        "workout_name": "שם",
        "difficulty_level": "קושי, 1 עד 5",
        "max_participants": "מקסימום משתתפים, 1 עד 20",
        "registration_fee": "מחיר בשקלים",
        "price_note": "מחיר חדש חל רק על הרשמות חדשות. תשלומים קודמים לא משתנים.",
        "errors": {
            "name_exists": "כבר יש סוג אימון בשם הזה",
            "difficulty_level": "יש להזין מספר שלם בין 1 ל-5",
            "max_participants": "יש להזין מספר שלם בין 1 ל-20",
            "price": "יש להזין מחיר גדול מ-0, עם עד שתי ספרות אחרי הנקודה",
            "too_low": "באימון עתידי מהסוג הזה כבר יש {count} הרשמות פעילות, ולכן אי אפשר לרדת מתחת ל-{count}",
        },
    },

    "admin_plans": {
        "page_title": "מחירי מסלולים | FITTAU",
        "title": "מחירי מסלולים",
        "note": "אפשר לשנות רק את המחיר. הוא חל על רכישות חדשות, ורכישות קודמות לא משתנות.",
        "current": "המחיר הנוכחי",
        "new_price": "מחיר חדש בשקלים",
        "submit": "עדכון המחיר",
    },

    "admin_trainees": {
        "page_title": "מתאמנים | FITTAU",
        "title": "מתאמנים",
        "tabs": {"all": "הכל", "active": "פעילים", "inactive": "לא פעילים", "new": "חדשים"},
        "tab": "{name} ({count})",
        "search": "חיפוש לפי שם",
        "submit": "חיפוש",
        "clear_search": "ניקוי החיפוש",
        "status": "מצב מנוי",
        "plan": "מסלול",
        "end_date": "סיום אחרון",
        "never": "עוד לא נרכש",
        "no_results": "אין מתאמנים שמתאימים לחיפוש.",
        "page": "עמוד {page} מתוך {pages}",
        "previous": "הקודם",
        "next_page": "הבא",
        "pages_label": "מעבר בין עמודים",
    },

    "admin_trainee": {
        "page_title": "פרטי מתאמן | FITTAU",
        "personal": "פרטים אישיים",
        "address": "כתובת",
        "address_line": "{street} {number}, {city}",
        "registered_on": "תאריך רישום",
        "registrations": "הרשמות לאימונים",
        "history": "היסטוריה ({count})",
        "no_upcoming": "אין הרשמות עתידיות.",
        "no_history": "אין היסטוריה.",
        "no_purchases": "עוד לא נרכש מנוי.",
        "date": "מועד",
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
    "not_found": {
        "title": "העמוד לא נמצא",
        "text": "אולי הכתובת השתנתה, או שחסר בה משהו.",
    },
    "back_home": "לדף הבית",

    "footer": {
        "tagline": "סטודיו לכושר עם אימונים רגילים ומיוחדים.",
        "rights": "© {year} FITTAU",
    },
}
