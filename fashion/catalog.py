from pathlib import Path
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["shirt", "trousers", "dress", "kurta", "sneakers", "bag", "hoodie", "blazer", "sunglasses"]
Audience = Literal["women", "men", "unisex"]
Color = Literal["black", "white", "blue", "beige", "green", "brown", "grey", "pink", "navy"]

class Product(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    id: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=120)
    brand: str = Field(min_length=1, max_length=80)
    category: Category
    audience: Audience
    color: Color
    price_aed: int = Field(ge=0, le=100000)
    material: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=500)
    tags: tuple[str, ...] = Field(max_length=12)

    def search_text(self) -> str:
        return " ".join((self.name, self.brand, self.category, self.audience, self.color,
                         self.material, self.description, *self.tags))

def load_catalog(path: Path) -> list[Product]:
    if path.suffix.lower() != ".json" or path.stat().st_size > 5_000_000:
        raise ValueError("Use a JSON catalogue no larger than 5 MB.")
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(raw, list) or not 1 <= len(raw) <= 5000:
        raise ValueError("Catalogue must contain 1–5000 product records.")
    # JSON arrays need conversion to immutable tuples; validate every record.
    for row in raw:
        if not isinstance(row, dict) or not isinstance(row.get("tags"), list):
            raise ValueError("Invalid product record or tags.")
        row["tags"] = tuple(row["tags"])
    products = [Product.model_validate(row) for row in raw]
    if len({p.id for p in products}) != len(products):
        raise ValueError("Product IDs must be unique.")
    return products
