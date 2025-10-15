import asyncio
import sys
from pathlib import Path
from typing import List, Optional

sys.path.append(str(Path(__file__).parent))

from fastmcp import FastMCP
from main import Product, ProductORM, async_session, select


mcp = FastMCP(name="Product Catalog MCP Server")



@mcp.tool()
async def list_products() -> List[dict]:
    """Return all products as JSON-serializable dicts."""
    async with async_session() as session:
        result = await session.execute(select(ProductORM))
        products = result.scalars().all()
        return [Product.from_orm(p).dict() for p in products]

@mcp.tool()
async def get_product(product_id: int) -> dict:
    """Return a single product by ID."""
    async with async_session() as session:
        product = await session.get(ProductORM, product_id)
        if not product:
            return {"error": f"Product with ID {product_id} not found"}
        return Product.from_orm(product).dict()

@mcp.tool()
async def create_product(id: int, name: str, price: float, description: Optional[str] = None) -> dict:
    """Create a new product."""
    async with async_session() as session:
        existing = await session.get(ProductORM, id)
        if existing:
            return {"error": f"Product with ID {id} already exists"}
        new_product = ProductORM(id=id, name=name, price=price, description=description)
        session.add(new_product)
        await session.commit()
        await session.refresh(new_product)
        return Product.from_orm(new_product).dict()



if __name__ == "__main__":
    mcp.run()
