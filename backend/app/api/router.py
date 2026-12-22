from fastapi import APIRouter

from app.api.routes import ai, analytics, auth, demo, orders, products, suppliers

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(products.router)
api_router.include_router(suppliers.router)
api_router.include_router(orders.router)
api_router.include_router(analytics.router)
api_router.include_router(ai.router)
api_router.include_router(demo.router)
