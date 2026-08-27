# 3. Optimized Service with Redis Cache-Aside Pattern
import json

from sqlalchemy import select, text
from sqlalchemy.orm import joinedload

from models import Product, Category
from database import AsyncSessionLocal
from cache import redis_client, product_cache_key, CACHE_TTL


class CatalogService:
    # ---------------- Cache-Aside: bitta mahsulot ----------------
    @staticmethod
    async def get_product_detail(product_id: int):
        cache_key = product_cache_key(product_id)

        # Step 1: Redis Cache Check (Cache Hit)
        cached_product = await redis_client.get(cache_key)
        if cached_product:
            print("⚡ [CACHE HIT] Ma'lumot Redis'dan qaytarildi!")
            return json.loads(cached_product)

        # Step 2: Database Fetch with Query Optimization (Cache Miss)
        print("🐢 [CACHE MISS] Ma'lumot Bazadan qidirilmoqda...")
        async with AsyncSessionLocal() as session:
            # JOIN orqali N+1 muammosisiz bitta so'rovda olish
            stmt = (
                select(Product)
                .options(joinedload(Product.category))
                .where(Product.id == product_id)
            )
            result = await session.execute(stmt)
            product = result.scalar_one_or_none()

            if not product:
                return None

            product_dict = {
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "category": product.category.name,
            }

            # Step 3: Write to Redis with TTL (300 seconds)
            await redis_client.set(cache_key, json.dumps(product_dict), ex=CACHE_TTL)
            return product_dict

    # ---------------- Narx yangilash + kesh invalidatsiyasi ----------------
    @staticmethod
    async def update_product_price(product_id: int, new_price: float):
        # Data yangilanganda Redis Keshni invalidate (o'chirish) qilish shart!
        async with AsyncSessionLocal() as session:
            stmt = select(Product).where(Product.id == product_id)
            res = await session.execute(stmt)
            product = res.scalar_one_or_none()
            if not product:
                return None

            old_price = product.price
            product.price = new_price
            await session.commit()

            # Invalidatsiyalash
            await redis_client.delete(product_cache_key(product_id))
            print(f"🗑️ {product_cache_key(product_id)} keshi tozalandi!")
            return {"id": product.id, "old_price": old_price, "new_price": new_price}

    # ---------------- N+1 muammosi: yechim bilan taqqoslash ----------------
    @staticmethod
    async def get_products_with_categories():
        """
        ❌ N+1 (yomon): 1 ta mahsulotlar so'rovi + har biri uchun alohida
           kategoriya so'rovi = 1 + N ta SQL.
        ✅ Yechim: joinedload() bilan bitta JOIN so'rov.
        """
        async with AsyncSessionLocal() as session:
            stmt = (
                select(Product)
                .options(joinedload(Product.category))
                .order_by(Product.id)
            )
            result = await session.execute(stmt)
            products = result.scalars().all()

            return [
                {
                    "id": p.id,
                    "name": p.name,
                    "price": p.price,
                    "category": p.category.name,
                }
                for p in products
            ]

    # ---------------- SQL indeksi: EXPLAIN QUERY PLAN ----------------
    @staticmethod
    async def explain_index_usage(name: str):
        """
        SQLite'da EXPLAIN QUERY PLAN orqali indeksdan foydalanishni ko'rsatadi.
        products.name ustunida index=True borligi sababli SEARCH ... USING INDEX
        qaytishi kutiladi (to'liq jadval skanerlash emas).
        """
        async with AsyncSessionLocal() as session:
            stmt = text(
                "EXPLAIN QUERY PLAN SELECT * FROM products WHERE name = :name"
            )
            rows = (await session.execute(stmt, {"name": name})).all()
            return [
                {"id": r[0], "parent": r[1], "detail": r[3]} for r in rows
            ]

    # ---------------- Kategoriya bo'yicha mahsulotlar ----------------
    @staticmethod
    async def get_products_by_category(category_id: int):
        """category_id ustunidagi SQL index tezlikni ta'minlaydi."""
        async with AsyncSessionLocal() as session:
            stmt = (
                select(Product)
                .where(Product.category_id == category_id)
                .order_by(Product.price)
            )
            result = await session.execute(stmt)
            return [
                {"id": p.id, "name": p.name, "price": p.price}
                for p in result.scalars().all()
            ]
