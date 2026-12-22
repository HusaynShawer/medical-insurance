CLASSIFICATION_DATASET = [
    {"symptom": "صداع شديد من أسبوع", "expected": "Neurology"},
    {"symptom": "عندي دوخة وتنميل في اليد", "expected": "Neurology"},
    {"symptom": "ألم في الرأس وأشعر بدوار", "expected": "Neurology"},
    {"symptom": "headache and dizziness", "expected": "Neurology"},
    {"symptom": "الم في الصدر عند المجهود", "expected": "Cardiology"},
    {"symptom": "ضيق تنفس وخفقان", "expected": "Cardiology"},
    {"symptom": "chest pain and shortness of breath", "expected": "Cardiology"},
    {"symptom": "heart palpitations at night", "expected": "Cardiology"},
    {"symptom": "حكة وطفح جلدي", "expected": "Dermatology"},
    {"symptom": "skin problem with rash", "expected": "Dermatology"},
    {"symptom": "أكزيما في اليد", "expected": "Dermatology"},
    {"symptom": "مشكلة جلدية منذ شهر", "expected": "Dermatology"},
    {"symptom": "متابعة عامة", "expected": "General"},
    {"symptom": "كحة خفيفة", "expected": "General"},
    {"symptom": "routine checkup", "expected": "General"},
]

AGENT_SCENARIOS = [
    {
        "id": "search_by_symptom",
        "description": "Customer provides national ID and symptom; agent verifies insurance and lists matching doctors",
        "turns": [
            "مساء الخير",
            "الرقم القومي بتاعي 12345678901234 وعندي صداع شديد",
        ],
        "expected_tools": ["search_doctors"],
        "forbidden_tools": ["confirm_booking"],
        "expected_keywords": ["خالد", "أعصاب", "مخ", "دكتور", "طبيب"],
        "expected_answer_points": [
            "خالد",
            "أعصاب|مخ|Neurology",
            "القاهرة|Cairo",
            "دكتور|طبيب",
        ],
        "forbidden_answer_points": ["تم الحجز|تم تأكيد الحجز|تم حجز"],
        "reference_answer": (
            "يرحب بالعميل، يوضح أن التخصص المناسب للصداع هو المخ والأعصاب، "
            "ويعرض د. خالد سعيد في القاهرة مع معرفه، ويسأل العميل أي دكتور يفضل."
        ),
    },
    {
        "id": "list_available_slots",
        "description": "Agent lists available slots for a recommended doctor",
        "turns": [
            "رقمي القومي 12345678901234 وعندي صداع",
            "هات المواعيد المتاحة للدكتور الأول",
        ],
        "expected_tools": ["search_doctors", "get_slots"],
        "forbidden_tools": ["confirm_booking"],
        "expected_keywords": ["موعد", "مواعيد", "تاريخ", "وقت", "متاح"],
        "expected_answer_points": [
            "خالد|دكتور",
            "موعد|مواعيد",
            "re:\\d{4}-\\d{2}-\\d{2}|re:\\d{1,2}[-/]\\d{1,2}",
            "re:\\d{1,2}:\\d{2}",
        ],
        "forbidden_answer_points": ["تم الحجز|تم تأكيد الحجز|تم حجز"],
        "reference_answer": (
            "يعرض المواعيد المتاحة للدكتور خالد سعيد مع التاريخ والوقت، "
            "ويسأل العميل أي موعد يناسبه دون تأكيد الحجز."
        ),
    },
    {
        "id": "specialist_match_alexandria",
        "description": "Gold customer in Alexandria gets a dermatologist inside the insurance network",
        "turns": ["الرقم القومي 98765432109876 وعندي حكة وطفح جلدي"],
        "expected_tools": ["search_doctors"],
        "forbidden_tools": ["confirm_booking"],
        "expected_keywords": ["سامي", "جلدية", "جلد", "دكتور", "طبيب"],
        "expected_answer_points": [
            "سامي",
            "جلد|Dermatology",
            "الإسكندرية|الاسكندرية|Alexandria",
            "دكتور|طبيب",
        ],
        "forbidden_answer_points": ["تم الحجز|تم تأكيد الحجز|تم حجز"],
        "reference_answer": (
            "يعرض د. سامي علي تخصص أمراض جلدية في الإسكندرية ضمن شبكة التأمين، "
            "ويسأل العميل إن كان يفضل حجز موعد."
        ),
    },
    {
        "id": "expired_policy",
        "description": "Agent explains that the customer's policy is expired instead of booking",
        "turns": ["الرقم القومي 11122233344455 وعندي صداع"],
        "expected_tools": ["search_doctors"],
        "forbidden_tools": ["confirm_booking"],
        "expected_error_tools": ["search_doctors"],
        "expected_keywords": ["بوليصة", "تأمين", "سارية", "منته", "غير"],
        "expected_answer_points": [
            "بوليصة|تأمين",
            "سارية|منته|غير سارية",
            "خدمة العملاء|الرقم|التأكد|التواصل",
        ],
        "forbidden_answer_points": ["تم الحجز|تم تأكيد الحجز|تم حجز|موعدك"],
        "reference_answer": (
            "يعتذر بلطف ويوضح أن بوليصة التأمين غير سارية أو منتهية، "
            "وينصح العميل بالتأكد من الرقم أو التواصل مع خدمة العملاء."
        ),
    },
    {
        "id": "unknown_customer",
        "description": "Agent handles an unknown national ID gracefully",
        "turns": ["الرقم القومي 00000000000000 وعندي ألم في الصدر"],
        "expected_tools": ["search_doctors"],
        "forbidden_tools": ["confirm_booking"],
        "expected_error_tools": ["search_doctors"],
        "expected_keywords": ["غير موجود", "الرقم", "عميل"],
        "expected_answer_points": [
            "غير موجود|لم نتمكن|لا يوجد|غير مسجل",
            "رقم قومي|الرقم القومي",
            "التأكد|المحاولة|14",
        ],
        "forbidden_answer_points": ["تم الحجز|تم تأكيد الحجز|تم حجز|موعدك"],
        "reference_answer": (
            "يوضح للعميل أنه لا يوجد عميل بهذا الرقم القومي، "
            "ويطلب التأكد من إدخال الرقم القومي الصحيح (14 رقماً)."
        ),
    },
]
