# 3-Loyiha: Database Optimizatsiya va Redis Cache-Aside Servisi
# SQL indeksi, EXPLAIN QUERY PLAN, N+1 yechimi (joinedload) va Redis cache-aside.
from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import init_db, seed_data
from routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ishga tushishda: jadvallarni yaratish va demo ma'lumotlar
    await init_db()
    await seed_data()
    yield


app = FastAPI(
    title="DB Optimizatsiya va Redis Cache-Aside",
    description=(
        "SQL indekslar, EXPLAIN QUERY PLAN, N+1 yechimi (joinedload) "
        "va Redis Cache-Aside pattern namoyishi."
    ),
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/")
async def read_root():
    return {
        "servis": "Database Optimizatsiya va Redis Cache-Aside",
        "endpoints": {
            "GET /products": "Barcha mahsulotlar (bitta JOIN so'rov, N+1 yo'q)",
            "GET /products/{id}": "Cache-Aside: Redis -> DB -> Redis (TTL 300s)",
            "PATCH /products/{id}/price": "Narx yangilash + kesh invalidatsiyasi",
            "GET /explain?name=Laptop": "EXPLAIN QUERY PLAN: indeks tekshiruvi",
            "GET /categories/{id}/products": "category_id indeksi bilan filtr",
            "DELETE /cache/product/{id}": "Keshni qo'lda tozalash",
            "GET /cache/stats": "Redis hits/misses statistikasi",
        },
    }
