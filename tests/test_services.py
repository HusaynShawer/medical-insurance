from datetime import date, time, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.agent.functions import (
    confirm_booking as tool_confirm_booking,
    get_slots as tool_get_slots,
    search_doctors as tool_search_doctors,
)
from app.models import (
    Appointment,
    Base,
    Customer,
    Doctor,
    DoctorNetwork,
    DoctorSlot,
    Package,
    Policy,
)
from app.services.booking_service import confirm_booking, search_doctors
from app.services.status_service import update_appointment_status
from app.services.validation_service import validate_monthly_limit


@pytest.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as s:
        basic = Package(name="Basic", max_visits_per_month=2)
        gold = Package(name="Gold", max_visits_per_month=8)
        customer = Customer(
            name="أحمد محمد",
            national_id="12345678901234",
            phone="01000000001",
            city="Cairo",
        )
        expired_customer = Customer(
            name="محمد حسن",
            national_id="11122233344455",
            city="Cairo",
        )
        s.add_all([basic, gold, customer, expired_customer])
        await s.flush()

        s.add_all([
            Policy(
                customer_id=customer.id,
                package_id=basic.id,
                start_date=date.today() - timedelta(days=10),
                end_date=date.today() + timedelta(days=10),
            ),
            Policy(
                customer_id=expired_customer.id,
                package_id=basic.id,
                start_date=date.today() - timedelta(days=100),
                end_date=date.today() - timedelta(days=10),
            ),
        ])

        neuro = Doctor(name="د. خالد سعيد", specialization="Neurology", city="Cairo")
        cardio = Doctor(name="د. منى أحمد", specialization="Cardiology", city="Cairo")
        other_city = Doctor(name="د. كريم حسن", specialization="Neurology", city="Alexandria")
        s.add_all([neuro, cardio, other_city])
        await s.flush()

        s.add_all([
            DoctorNetwork(doctor_id=neuro.id, package_id=basic.id),
            DoctorNetwork(doctor_id=cardio.id, package_id=basic.id),
            DoctorNetwork(doctor_id=other_city.id, package_id=gold.id),
        ])

        tomorrow = date.today() + timedelta(days=1)
        slot_1 = DoctorSlot(
            doctor_id=neuro.id,
            slot_date=tomorrow,
            slot_time=time(10, 0),
            is_available=True,
        )
        slot_2 = DoctorSlot(
            doctor_id=neuro.id,
            slot_date=tomorrow,
            slot_time=time(12, 0),
            is_available=True,
        )
        s.add_all([slot_1, slot_2])
        await s.commit()

        yield {
            "session": s,
            "customer": customer,
            "expired_customer": expired_customer,
            "neuro": neuro,
            "cardio": cardio,
            "other_city": other_city,
            "slot_1": slot_1,
            "slot_2": slot_2,
            "basic": basic,
        }

    await engine.dispose()


async def test_search_filters_by_symptom_city_and_network(session):
    s = session["session"]
    result = await search_doctors("12345678901234", "صداع", s)
    assert result["specialization"] == "Neurology"
    assert result["city"] == "Cairo"
    assert [d["name"] for d in result["doctors"]] == ["د. خالد سعيد"]


async def test_search_tool_returns_error_for_expired_policy(session):
    s = session["session"]
    result = await tool_search_doctors("11122233344455", "صداع", s)
    assert "error" in result
    assert "بوليصة" in result["error"]


async def test_search_not_blocked_by_pending_appointment(session):
    s = session["session"]
    customer = session["customer"]
    neuro = session["neuro"]
    s.add(
        Appointment(
            customer_id=customer.id,
            doctor_id=neuro.id,
            appointment_date=date.today(),
            status="pending",
        )
    )
    await s.commit()

    result = await search_doctors("12345678901234", "صداع", s)
    assert result["doctors"]


async def test_get_slots_tool_lists_available_slots(session):
    s = session["session"]
    result = await tool_get_slots(session["neuro"].id, s)
    assert result["doctor_name"] == "د. خالد سعيد"
    assert len(result["slots"]) == 2


async def test_confirm_booking_sets_slot_and_cancel_releases_it(session):
    s = session["session"]
    customer = session["customer"]
    neuro = session["neuro"]
    slot = session["slot_1"]

    booking = await confirm_booking(
        national_id=customer.national_id,
        doctor_id=neuro.id,
        slot_id=slot.id,
        session=s,
    )
    assert booking["status"] == "pending"
    assert booking["slot_id"] == slot.id

    appointment = await s.get(Appointment, booking["appointment_id"])
    assert appointment.slot_id == slot.id

    await s.refresh(slot)
    assert slot.is_available is False

    updated = await update_appointment_status(appointment.id, "cancelled", s)
    assert updated.status == "cancelled"
    await s.refresh(slot)
    assert slot.is_available is True


async def test_agent_tool_confirm_booking_blocks_second_pending(session):
    s = session["session"]
    customer = session["customer"]
    neuro = session["neuro"]
    first = session["slot_1"]
    second = session["slot_2"]

    booked = await tool_confirm_booking(
        national_id=customer.national_id,
        doctor_id=neuro.id,
        slot_id=first.id,
        session=s,
    )
    assert booked["success"] is True

    blocked = await tool_confirm_booking(
        national_id=customer.national_id,
        doctor_id=neuro.id,
        slot_id=second.id,
        session=s,
    )
    assert "error" in blocked
    assert "معلق" in blocked["error"]


async def test_monthly_limit_ignores_cancelled_appointments(session):
    s = session["session"]
    customer = session["customer"]
    neuro = session["neuro"]
    basic = session["basic"]
    today = date.today()

    s.add_all([
        Appointment(
            customer_id=customer.id,
            doctor_id=neuro.id,
            appointment_date=today,
            status="cancelled",
        ),
        Appointment(
            customer_id=customer.id,
            doctor_id=neuro.id,
            appointment_date=today,
            status="completed",
        ),
    ])
    await s.commit()
    await validate_monthly_limit(customer.id, basic.id, s)

    s.add(
        Appointment(
            customer_id=customer.id,
            doctor_id=neuro.id,
            appointment_date=today,
            status="completed",
        )
    )
    await s.commit()
    with pytest.raises(ValueError):
        await validate_monthly_limit(customer.id, basic.id, s)
