# FastAPI route'lari
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from services import CatalogService
from cache import redis_client, product_cache_key

router = APIRouter()


class PriceUpdate(BaseModel):
    price: float = Field(gt=0, description="Yangi narx")


@router.get("/products/{product_id}")
async def get_product(product_id: int):
    """Cache-Aside: avval Redis, keyin DB (JOIN bilan, N+1 yo'q)."""
    product = await CatalogService.get_product_detail(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")
    return product


@router.patch("/products/{product_id}/price")
async def update_price(product_id: int, body: PriceUpdate):
    """Narxni yangilaydi va Redis keshni invalidatsiya qiladi."""
    result = await CatalogService.update_product_price(product_id, body.price)
    if not result:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")
    return result


@router.get("/products")
async def list_products_with_categories():
    """N+1 yechimi: joinedload bilan bitta JOIN so'rovda barcha mahsulotlar."""
    return await CatalogService.get_products_with_categories()


@router.get("/explain")
async def explain_index(name: str = Query("Laptop", description="Mahsulot nomi")):
    """EXPLAIN QUERY PLAN: name indeksi qo'llanilayotganini ko'rsatadi."""
    plan = await CatalogService.explain_index_usage(name)
    uses_index = any("USING INDEX" in row["detail"].upper() for row in plan)
    return {
        "query": f"SELECT * FROM products WHERE name = '{name}'",
        "uses_index": uses_index,
        "plan": plan,
    }


@router.get("/categories/{category_id}/products")
async def category_products(category_id: int):
    """category_id indeksi orqali tez filtrlangan mahsulotlar."""
    return await CatalogService.get_products_by_category(category_id)


@router.delete("/cache/product/{product_id}")
async def clear_product_cache(product_id: int):
    """Bitta mahsulot keshini qo'lda tozalash."""
    deleted = await redis_client.delete(product_cache_key(product_id))
    return {"deleted": bool(deleted), "key": product_cache_key(product_id)}


@router.get("/cache/stats")
async def cache_stats():
    """Redis server statistikasi (hits/misses)."""
    info = await redis_client.info("stats")
    return {
        "keyspace_hits": info.get("keyspace_hits", 0),
        "keyspace_misses": info.get("keyspace_misses", 0),
        "connected_clients": (await redis_client.info("clients")).get(
            "connected_clients", 0
        ),
    }
