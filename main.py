from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from sqlalchemy import Column, Integer, String, Float, Text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.future import select

DATABASE_URL = "mysql+aiomysql://root:@localhost:3306/productdb"

app = FastAPI(
    title="Product Catalog API",
    description="A simple API for managing a product catalog"
)

# SQLAlchemy async setup
engine = create_async_engine(DATABASE_URL, echo=True)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

# ORM model
class ProductORM(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    price = Column(Float, nullable=False)
    description = Column(Text, nullable=True)

# Pydantic model
class Product(BaseModel):
    id: int
    name: str
    price: float
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

# Create tables on startup
@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

# API endpoints
@app.get("/products", response_model=List[Product])
async def list_products():
    async with async_session() as session:
        result = await session.execute(select(ProductORM))
        products = result.scalars().all()
        return [Product.from_orm(p) for p in products]

@app.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: int):
    async with async_session() as session:
        product = await session.get(ProductORM, product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        return Product.from_orm(product)

@app.post("/products", response_model=Product)
async def create_product(product: Product):
    async with async_session() as session:
        existing = await session.get(ProductORM, product.id)
        if existing:
            raise HTTPException(status_code=400, detail="Product with this ID already exists")
        new_product = ProductORM(**product.dict())
        session.add(new_product)
        await session.commit()
        await session.refresh(new_product)
        return Product.from_orm(new_product)
