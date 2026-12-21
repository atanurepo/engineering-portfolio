from sqlalchemy import Column, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from database import Base

class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "alembic_poc"} 

    user_id = Column(Integer, primary_key=True, index=True)
    role = Column(String(50))
    study_ids = Column(JSONB)
    primary_indication = Column(String(100))
    asset_name = Column(String(100))
    country = Column(String(50))