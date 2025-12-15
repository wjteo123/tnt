from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base
import enum

# --- Enums for strict typing ---
class RoleEnum(str, enum.Enum):
    admin = "admin"
    staff = "staff"

class ShipmentStatusEnum(str, enum.Enum):
    pending = "pending"
    picked_up = "picked_up"
    in_transit = "in_transit"
    delivered = "delivered"
    cancelled = "cancelled"

# --- Tables ---

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    password_hash = Column(String(255))
    role = Column(Enum(RoleEnum), default=RoleEnum.staff)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    active_session_token = Column(String(64), nullable=True, unique=True)
    active_session_expires_at = Column(DateTime(timezone=True), nullable=True)

class Shipment(Base):
    __tablename__ = "shipments"
    id = Column(Integer, primary_key=True, index=True)
    job_number = Column(String(50), unique=True, index=True) # JOB-2025-001
    do_number = Column(String(50), nullable=True) # DO-88821

    # Locations
    pickup_address = Column(Text)
    dropoff_address = Column(Text)
    pickup_datetime = Column(DateTime, nullable=True)
    dropoff_datetime_est = Column(DateTime, nullable=True)
    
    # Cargo
    cargo_description = Column(Text)
    quantity = Column(Integer)
    
    # Status
    status = Column(Enum(ShipmentStatusEnum), default=ShipmentStatusEnum.pending)
    
    # Proof of Delivery
    receiver_name = Column(String(100), nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    signed_do_image_path = Column(String(255), nullable=True)
    
    # Meta
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships for easy access
    creator = relationship("User")