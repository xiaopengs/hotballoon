from sqlalchemy import Column, Integer, String, Numeric, Text, TIMESTAMP, func
from geoalchemy2 import Geography
from database.db import Base


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    type = Column(String(50))
    difficulty = Column(String(50))
    distance_km = Column(Numeric(10, 2))
    elevation_gain_m = Column(Integer)
    duration_min = Column(Integer)
    location = Column(Geography(geometry_type="POINT", srid=4326))
    bounds = Column(Geography(geometry_type="POLYGON", srid=4326))
    gpx_path = Column(String(500))
    gpx_data = Column(Text)
    source = Column(String(100))
    tags = Column(String(255))
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
