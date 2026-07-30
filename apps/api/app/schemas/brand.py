from pydantic import BaseModel


class BrandSummary(BaseModel):
    id: str
    name: str
    slug: str
