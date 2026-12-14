from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Encroachment(Base):
    __tablename__ = "encroachments"

    id = Column(Integer, primary_key=True, index=True)
    place_name = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    affected_area = Column(Float, default=0.0)
    change_percentage = Column(Float, default=0.0)
    status = Column(String(50), default="Pending Review")
    created_at = Column(DateTime(timezone=True), server_default=func.now())