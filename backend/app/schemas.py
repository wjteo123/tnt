from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ShipmentStatus(str, Enum):
    pending = "pending"
    picked_up = "picked_up"
    in_transit = "in_transit"
    delivered = "delivered"
    cancelled = "cancelled"


class UserRole(str, Enum):
    admin = "admin"
    staff = "staff"


class ShipmentBase(BaseModel):
    do_number: Optional[str] = None
    pickup_address: str
    dropoff_address: str
    pickup_datetime: Optional[datetime] = None
    dropoff_datetime_est: Optional[datetime] = None
    cargo_description: str
    quantity: Optional[int] = 1


class ShipmentCreate(ShipmentBase):
    pass


class ShipmentUpdate(BaseModel):
    status: Optional[ShipmentStatus] = None
    receiver_name: Optional[str] = None
    delivered_at: Optional[datetime] = None


class ShipmentResponse(ShipmentBase):
    id: int
    job_number: str
    status: ShipmentStatus
    created_at: datetime
    receiver_name: Optional[str] = None
    delivered_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserBase(BaseModel):
    username: str
    role: UserRole = UserRole.staff


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=72)
    name: Optional[str] = None
    email: Optional[str] = None


class UserResponse(UserBase):
    id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    username: str
    password: str = Field(..., min_length=8, max_length=72)
    force: bool = False


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    expires_in: int


class PasswordResetRequest(BaseModel):
    username: str
    new_password: str = Field(..., min_length=8, max_length=72)