import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Doctor, DoctorNetwork

SYMPTOM_MAP = {
    "صداع": "Neurology",
    "صداع نصفي": "Neurology",
    "الم في الراس": "Neurology",
    "شقيقة": "Neurology",
    "headache": "Neurology",
    "migraine": "Neurology",
    "دوخة": "Neurology",
    "دوار": "Neurology",
    "dizziness": "Neurology",
    "تنميل": "Neurology",
    "رعشة": "Neurology",
    "تشنجات": "Neurology",
    "نوبات صرع": "Neurology",
    "ضعف في الحركة": "Neurology",
    "ألم في الصدر": "Cardiology",
    "الم في الصدر": "Cardiology",
    "chest pain": "Cardiology",
    "ضيق تنفس": "Cardiology",
    "نهجان": "Cardiology",
    "shortness of breath": "Cardiology",
    "خفقان": "Cardiology",
    "heart palpitations": "Cardiology",
    "ارتفاع ضغط": "Cardiology",
    "ضغط الدم": "Cardiology",
    "مشكلة جلدية": "Dermatology",
    "skin problem": "Dermatology",
    "حكة": "Dermatology",
    "حكه": "Dermatology",
    "itch": "Dermatology",
    "طفح جلدي": "Dermatology",
    "rash": "Dermatology",
    "أكزيما": "Dermatology",
    "اكزيما": "Dermatology",
    "eczema": "Dermatology",
    "حب شباب": "Dermatology",
    "acne": "Dermatology",
    "تساقط شعر": "Dermatology",
    "حروق": "Dermatology",
}

_ARABIC_NORMALIZATION = str.maketrans({
    "أ": "ا",
    "إ": "ا",
    "آ": "ا",
    "ى": "ي",
    "ؤ": "و",
    "ئ": "ي",
    "ة": "ه",
})


def normalize_text(text: str) -> str:
    text = (text or "").lower().strip()
    text = text.translate(_ARABIC_NORMALIZATION)
    text = re.sub(r"[إأآا]+", "ا", text)
    text = re.sub(r"\s+", " ", text)
    return text


_NORMALIZED_SYMPTOM_MAP = sorted(
    ((normalize_text(keyword), specialization) for keyword, specialization in SYMPTOM_MAP.items()),
    key=lambda item: len(item[0]),
    reverse=True,
)


def classify_symptom(symptom: str) -> str:
    normalized = normalize_text(symptom)
    if not normalized:
        return "General"

    for keyword, specialization in _NORMALIZED_SYMPTOM_MAP:
        if keyword in normalized:
            return specialization

    return "General"


async def get_recommended_doctors(
    specialization: str,
    city: str,
    package_id: int,
    session: AsyncSession,
) -> list[Doctor]:
    result = await session.execute(
        select(Doctor)
        .join(DoctorNetwork, DoctorNetwork.doctor_id == Doctor.id)
        .where(
            Doctor.specialization == specialization,
            Doctor.city == city,
            DoctorNetwork.package_id == package_id,
        )
        .order_by(Doctor.name)
    )
    return list(result.scalars().all())


async def run_recommendation(
    symptom: str,
    city: str,
    package_id: int,
    session: AsyncSession,
):
    specialization = classify_symptom(symptom)
    doctors = await get_recommended_doctors(specialization, city, package_id, session)
    if not doctors:
        raise ValueError(
            f"❌ لا يوجد دكتور متخصص في {specialization} في مدينة {city} ضمن شبكة التأمين"
        )
    return specialization, doctors
