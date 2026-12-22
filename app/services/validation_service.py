from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Appointment, Customer, Package, Policy


async def validate_customer(national_id: str, session: AsyncSession) -> Customer:
    result = await session.execute(
        select(Customer).where(Customer.national_id == national_id)
    )
    customer = result.scalar_one_or_none()
    if not customer:
        raise ValueError(f"❌ العميل بالرقم القومي {national_id} غير موجود")
    return customer


async def validate_policy(customer_id: int, session: AsyncSession) -> Policy:
    today = date.today()
    result = await session.execute(
        select(Policy)
        .where(
            Policy.customer_id == customer_id,
            Policy.start_date <= today,
            Policy.end_date >= today,
        )
        .order_by(Policy.end_date.desc())
    )
    policy = result.scalars().first()
    if not policy:
        raise ValueError("❌ لا توجد بوليصة تأمين سارية لهذا العميل")
    return policy


async def validate_monthly_limit(customer_id: int, package_id: int, session: AsyncSession):
    today = date.today()
    first_day = today.replace(day=1)
    if today.month == 12:
        next_month = today.replace(year=today.year + 1, month=1, day=1)
    else:
        next_month = today.replace(month=today.month + 1, day=1)

    result = await session.execute(select(Package).where(Package.id == package_id))
    package = result.scalar_one_or_none()
    if not package:
        raise ValueError("❌ الباقة غير موجودة")

    result = await session.execute(
        select(func.count(Appointment.id)).where(
            Appointment.customer_id == customer_id,
            Appointment.status != "cancelled",
            Appointment.appointment_date >= first_day,
            Appointment.appointment_date < next_month,
        )
    )
    visits_this_month = result.scalar() or 0
    if visits_this_month >= package.max_visits_per_month:
        raise ValueError(
            f"❌ تجاوزت الحد الشهري للزيارات ({package.max_visits_per_month} زيارات/شهر)"
        )


async def validate_no_pending(customer_id: int, session: AsyncSession):
    result = await session.execute(
        select(Appointment).where(
            Appointment.customer_id == customer_id,
            Appointment.status == "pending",
        )
    )
    pending = result.scalars().first()
    if pending:
        raise ValueError("❌ يوجد حجز معلق بالفعل، لا يمكن إنشاء حجز جديد")


async def validate_identity(national_id: str, session: AsyncSession):
    customer = await validate_customer(national_id, session)
    policy = await validate_policy(customer.id, session)
    return customer, policy


async def run_all_validations(national_id: str, session: AsyncSession):
    customer, policy = await validate_identity(national_id, session)
    await validate_monthly_limit(customer.id, policy.package_id, session)
    await validate_no_pending(customer.id, session)
    return customer, policy
