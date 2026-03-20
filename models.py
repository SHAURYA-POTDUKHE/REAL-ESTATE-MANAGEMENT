from sqlalchemy import Column, Integer, String, Date, Enum, Numeric
from database import Base
import enum
from sqlalchemy import ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime


class LeadStatus(enum.Enum):
    interested = "Interested"
    thinking = "Thinking"
    not_now = "Not Now"

class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    visit_date = Column(Date, nullable=True)
    status = Column(Enum(LeadStatus), default=LeadStatus.thinking)
    follow_up_date = Column(Date, nullable=True)
    notes = Column(String, nullable=True)


class PlotStatus(enum.Enum):
    available = "Available"
    booked = "Booked"
    sold = "Sold"

class Plot(Base):
    __tablename__ = "plots"

    id = Column(Integer, primary_key=True, index=True)
    plot_number = Column(String, unique=True, nullable=False)
    area_sqft = Column(Numeric(10, 3), nullable=False)
    rate_per_sqft = Column(Integer, nullable=False)
    status = Column(Enum(PlotStatus), default=PlotStatus.available)

class PlotRate(Base):
    __tablename__ = "plot_rates"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("plots.id"), nullable=False)
    rate_per_sqft = Column(Integer, nullable=False)

    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    plot = relationship("Plot", backref="rates")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
