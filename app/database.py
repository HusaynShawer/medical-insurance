from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)
from app.config import get_settings
from app.models.base import Base
from app.models import (
    Customer,
    Package,
    Policy,
    Doctor,
    DoctorNetwork,
    Appointment,
    DoctorSlot,
)

settings = get_settings()

engine: AsyncEngine = create_async_engine(
    url=settings.database_url,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)

AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_session() -> AsyncSession:
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def create_all_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ All tables created.")


async def close_db():
    await engine.dispose()
    print("🔒 DB connection closed.")
