import argparse
import asyncio
import os
import sys
from datetime import date, time, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sqlalchemy import func, select  # noqa: E402

from app.database import AsyncSessionFactory, engine  # noqa: E402
from app.models import (  # noqa: E402
    Base,
    Customer,
    Doctor,
    DoctorNetwork,
    DoctorSlot,
    Package,
    Policy,
)


async def seed(force: bool = False):
    if force:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionFactory() as session:
        existing = await session.execute(select(func.count(Customer.id)))
        if (existing.scalar() or 0) > 0:
            print("Database already seeded. Run with --force to reset it.")
            return

        today = date.today()

        packages = [
            Package(name="Basic", max_visits_per_month=2),
            Package(name="Silver", max_visits_per_month=4),
            Package(name="Gold", max_visits_per_month=8),
        ]
        session.add_all(packages)
        await session.flush()

        customers = [
            Customer(
                name="أحمد محمد",
                national_id="12345678901234",
                phone="01000000001",
                city="Cairo",
            ),
            Customer(
                name="سارة علي",
                national_id="98765432109876",
                phone="01000000002",
                city="Alexandria",
            ),
            Customer(
                name="محمد حسن",
                national_id="11122233344455",
                phone="01000000003",
                city="Cairo",
            ),
        ]
        session.add_all(customers)
        await session.flush()

        doctors = [
            Doctor(name="د. خالد سعيد", specialization="Neurology", city="Cairo"),
            Doctor(name="د. منى أحمد", specialization="Cardiology", city="Cairo"),
            Doctor(name="د. سامي علي", specialization="Dermatology", city="Alexandria"),
            Doctor(name="د. هدى محمود", specialization="General", city="Cairo"),
            Doctor(name="د. كريم حسن", specialization="Neurology", city="Alexandria"),
        ]
        session.add_all(doctors)
        await session.flush()

        policies = [
            Policy(
                customer_id=customers[0].id,
                package_id=packages[1].id,
                start_date=today - timedelta(days=30),
                end_date=today + timedelta(days=335),
            ),
            Policy(
                customer_id=customers[1].id,
                package_id=packages[2].id,
                start_date=today - timedelta(days=30),
                end_date=today + timedelta(days=335),
            ),
            Policy(
                customer_id=customers[2].id,
                package_id=packages[0].id,
                start_date=today - timedelta(days=400),
                end_date=today - timedelta(days=35),
            ),
        ]
        session.add_all(policies)
        await session.flush()

        doctor_network = [
            DoctorNetwork(doctor_id=doctors[0].id, package_id=packages[0].id),
            DoctorNetwork(doctor_id=doctors[3].id, package_id=packages[0].id),
            DoctorNetwork(doctor_id=doctors[0].id, package_id=packages[1].id),
            DoctorNetwork(doctor_id=doctors[1].id, package_id=packages[1].id),
            DoctorNetwork(doctor_id=doctors[3].id, package_id=packages[1].id),
            DoctorNetwork(doctor_id=doctors[0].id, package_id=packages[2].id),
            DoctorNetwork(doctor_id=doctors[1].id, package_id=packages[2].id),
            DoctorNetwork(doctor_id=doctors[2].id, package_id=packages[2].id),
            DoctorNetwork(doctor_id=doctors[3].id, package_id=packages[2].id),
            DoctorNetwork(doctor_id=doctors[4].id, package_id=packages[2].id),
        ]
        session.add_all(doctor_network)

        slots = []
        for doctor in doctors:
            for day_offset in range(1, 6):
                slot_date = today + timedelta(days=day_offset)
                if slot_date.weekday() == 4:
                    continue
                for slot_time in (time(10, 0), time(12, 0), time(14, 30)):
                    slots.append(
                        DoctorSlot(
                            doctor_id=doctor.id,
                            slot_date=slot_date,
                            slot_time=slot_time,
                            is_available=True,
                        )
                    )
        session.add_all(slots)

        await session.commit()
        print("Database seeded successfully!")
        print("=" * 40)
        print(f"Packages      : {len(packages)}")
        print(f"Customers     : {len(customers)}")
        print(f"Doctors       : {len(doctors)}")
        print(f"Policies      : {len(policies)}")
        print(f"DoctorNetwork : {len(doctor_network)}")
        print(f"DoctorSlots   : {len(slots)}")


def main():
    parser = argparse.ArgumentParser(description="Seed the medical insurance database.")
    parser.add_argument("--force", action="store_true", help="Drop existing tables and reseed.")
    args = parser.parse_args()
    asyncio.run(seed(force=args.force))


if __name__ == "__main__":
    main()
