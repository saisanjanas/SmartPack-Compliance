
from datetime import date
from decimal import Decimal
from typing import Optional, Any

from pydantic import BaseModel, Field, ConfigDict


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: str = Field(min_length=1, max_length=255)
    brand: Optional[str] = None
    category: Optional[str] = None
    manufacturer: Optional[str] = None
    packer: Optional[str] = None
    marketer: Optional[str] = None
    batch_number: Optional[str] = None

    manufacture_date: Optional[date] = None
    packing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    best_before: Optional[str] = None

    mrp: Optional[Decimal] = Field(default=None, ge=0)
    net_quantity: Optional[str] = None
    ingredients: Optional[str] = None
    nutrition_info: Optional[dict[str, Any]] = None
    allergens: Optional[str] = None
    fssai_license_no: Optional[str] = None
    country_of_origin: Optional[str] = None

    source_dataset: Optional[str] = None
    source_record_id: Optional[str] = None


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: Optional[str] = Field(default=None, min_length=1)
    brand: Optional[str] = None
    category: Optional[str] = None
    manufacturer: Optional[str] = None
    packer: Optional[str] = None
    marketer: Optional[str] = None
    batch_number: Optional[str] = None

    manufacture_date: Optional[date] = None
    packing_date: Optional[date] = None
    expiry_date: Optional[date] = None
    best_before: Optional[str] = None

    mrp: Optional[Decimal] = Field(default=None, ge=0)
    net_quantity: Optional[str] = None
    ingredients: Optional[str] = None
    nutrition_info: Optional[dict[str, Any]] = None
    allergens: Optional[str] = None
    fssai_license_no: Optional[str] = None
    country_of_origin: Optional[str] = None

    source_dataset: Optional[str] = None
    source_record_id: Optional[str] = None
