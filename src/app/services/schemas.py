import datetime

from sqlalchemy import Column, DateTime, Integer, String

from .database import Base


class url_mapping(Base):
    __tablename__ = "url_mapping"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, index=True, unique=True)
    long_url = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.now)
    expire_at = Column(DateTime, timezone=True)
