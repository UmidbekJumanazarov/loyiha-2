# 2. DB Engine, sessiya fabrikasi va so'rovlar sanagichi
import contextlib

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from models import Base, Category, Product

DATABASE_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


# --- N+1 diagnostikasi: bajarilgan SQL so'rovlar sonini sanash ---
_query_counter = {"count": 0}


@event.listens_for(engine.sync_engine, "before_cursor_execute")
def _count_query(conn, cursor, statement, parameters, context, executemany):
    _query_counter["count"] += 1


@contextlib.contextmanager
def count_queries():
    """Blok ichida nechta SQL so'rov bajarilganini sanaydi."""
    _query_counter["count"] = 0
    yield _query_counter


async def init_db():
    """Jadvallarni yaratish (modellar asosida)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_data():
    """Baza bo'sh bo'lsa, demo ma'lumotlar bilan to'ldirish."""
    async with AsyncSessionLocal() as session:
        existing = (await session.execute(select(Category).limit(1))).first()
        if existing:
            return

        elektronika = Category(name="Elektronika")
        kiyim = Category(name="Kiyim")
        kitob = Category(name="Kitob")
        session.add_all([elektronika, kiyim, kitob])
        await session.flush()

        session.add_all([
            Product(name="Laptop", price=1200.0, category_id=elektronika.id),
            Product(name="Smartfon", price=800.0, category_id=elektronika.id),
            Product(name="Quloqchin", price=95.5, category_id=elektronika.id),
            Product(name="Monitor", price=310.0, category_id=elektronika.id),
            Product(name="Futbolka", price=15.0, category_id=kiyim.id),
            Product(name="Jinsi", price=40.0, category_id=kiyim.id),
            Product(name="Kurtka", price=75.0, category_id=kiyim.id),
            Product(name="Python asoslari", price=25.0, category_id=kitob.id),
            Product(name="SQL va indekslar", price=30.0, category_id=kitob.id),
            Product(name="Redis amaliyoti", price=28.0, category_id=kitob.id),
        ])
        await session.commit()
        print("🌱 Demo ma'lumotlar bazaga yozildi")
