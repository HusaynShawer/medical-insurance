from google.generativeai.types import FunctionDeclaration, Tool

search_doctors_func = FunctionDeclaration(
    name="search_doctors",
    description="""ابحث عن الأطباء المناسبين لعدم/عرض العميل.
    تستخدم الرقم القومي للتحقق من العميل والبوليصة، ثم تحدد التخصص المناسب
    من الأعراض، وترجع الأطباء المتاحين في مدينة العميل وضمن شبكة تأمينه فقط.""",
    parameters={
        "type": "object",
        "properties": {
            "national_id": {
                "type": "string",
                "description": "الرقم القومي للعميل — 14 رقم",
            },
            "symptom": {
                "type": "string",
                "description": "العرض المرضي أو سبب الزيارة — بالعربي أو الإنجليزي",
            },
        },
        "required": ["national_id", "symptom"],
    },
)

get_slots_func = FunctionDeclaration(
    name="get_slots",
    description="""اجلب المواعيد المتاحة لدكتور معين.
    استخدمها بعد أن يختار العميل دكتوراً من نتيجة search_doctors.
    كل موعد له id يجب استخدامه لاحقاً في confirm_booking.""",
    parameters={
        "type": "object",
        "properties": {
            "doctor_id": {
                "type": "integer",
                "description": "معرف الدكتور من نتيجة search_doctors",
            }
        },
        "required": ["doctor_id"],
    },
)

confirm_booking_func = FunctionDeclaration(
    name="confirm_booking",
    description="""أكد حجز الموعد بعد موافقة العميل الصريحة.
    لا تستخدم هذه الأداة إلا بعد أن يوافق العميل بوضوح على الدكتور والموعد المحدد.
    ترجع تفاصيل الحجز النهائية.""",
    parameters={
        "type": "object",
        "properties": {
            "national_id": {
                "type": "string",
                "description": "الرقم القومي للعميل",
            },
            "doctor_id": {
                "type": "integer",
                "description": "معرف الدكتور المختار",
            },
            "slot_id": {
                "type": "integer",
                "description": "معرف الموعد المختار من نتيجة get_slots",
            },
        },
        "required": ["national_id", "doctor_id", "slot_id"],
    },
)

booking_tools = Tool(
    function_declarations=[
        search_doctors_func,
        get_slots_func,
        confirm_booking_func,
    ]
)
