from pydantic import BaseModel
from datetime import date
from typing import Optional
from models import LeadStatus, PlotStatus
from datetime import date

# ---------- LEAD SCHEMAS ----------

class LeadCreate(BaseModel):
    name: str
    phone: str
    visit_date: Optional[date] = None
    follow_up_date: Optional[date] = None
    notes: Optional[str] = None

class LeadResponse(BaseModel):
    id: int
    name: str
    phone: str
    visit_date: Optional[date]
    status: LeadStatus
    follow_up_date: Optional[date]
    notes: Optional[str]

    class Config:
        from_attributes = True


# ---------- PLOT SCHEMAS ----------

class PlotCreate(BaseModel):
    plot_number: str
    area_sqft: float
    rate_per_sqft: int  # Rs. per Sq. Ft.

class PlotResponse(BaseModel):
    id: int
    plot_number: str
    area_sqft: float
    rate_per_sqft: int
    status: PlotStatus

    class Config:
        from_attributes = True


# ---------- PLOT RATE SCHEMAS ----------

class PlotRateCreate(BaseModel):
    rate_per_sqft: int
    valid_from: date

class PlotRateResponse(BaseModel):
    id: int
    plot_id: int
    rate_per_sqft: int
    valid_from: date
    valid_to: date | None

    class Config:
        from_attributes = True


# ---------- RESPONSE SCHEMAS ----------

class PlotPriceResponse(BaseModel):
    plot_number: str
    area_sqft: float
    rate_per_sqft: int
    total_price: float


# ---------- AUTH SCHEMAS ----------

class UserCreate(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
