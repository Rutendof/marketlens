from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import catalog, datasets, health, prices
from app.core.config import settings

app = FastAPI(
    title="MarketLens API",
    description="Food price exploration over freely available public datasets.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(catalog.router)
app.include_router(prices.router)
app.include_router(datasets.router)
