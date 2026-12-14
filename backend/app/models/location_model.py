from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class MonitoredLocation(Base):

    __tablename__ = "monitored_locations"

    id = Column(Integer, primary_key=True, index=True)

    place_name = Column(String(255), nullable=False)

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    country = Column(String(100), default="India")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )