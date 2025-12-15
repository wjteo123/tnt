from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models, schemas, security

# --- Shipment Logic ---

def generate_job_number(db: Session):
    """
    Generates a running number like JOB-2025-0001
    """
    current_year = datetime.now().year
    prefix = f"JOB-{current_year}"
    
    # Count how many jobs exist for this year to increment
    # Note: In high traffic, use a sequence table. For SME, this is fine.
    count = db.query(models.Shipment).filter(
        models.Shipment.job_number.like(f"{prefix}%")
    ).count()
    
    return f"{prefix}-{str(count + 1).zfill(4)}"

def create_shipment(db: Session, shipment: schemas.ShipmentCreate, user_id: int):
    attempts = 0
    while attempts < 3:
        new_job_no = generate_job_number(db)
        db_shipment = models.Shipment(
            job_number=new_job_no,
            do_number=shipment.do_number,
            pickup_address=shipment.pickup_address,
            dropoff_address=shipment.dropoff_address,
            pickup_datetime=shipment.pickup_datetime,
            dropoff_datetime_est=shipment.dropoff_datetime_est,
            cargo_description=shipment.cargo_description,
            quantity=shipment.quantity,
            created_by=user_id
        )

        db.add(db_shipment)
        try:
            db.commit()
            db.refresh(db_shipment)
            return db_shipment
        except IntegrityError:
            db.rollback()
            attempts += 1
    raise ValueError("Unable to generate unique job number after retries")

def get_shipments(db: Session, skip: int = 0, limit: int = 100, status: str = None):
    query = db.query(models.Shipment)
    if status:
        query = query.filter(models.Shipment.status == status)
    return (
        query.order_by(models.Shipment.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

def get_shipment_by_id(db: Session, shipment_id: int):
    return db.query(models.Shipment).filter(models.Shipment.id == shipment_id).first()

def update_shipment_status(db: Session, shipment_id: int, update_data: schemas.ShipmentUpdate):
    db_shipment = db.query(models.Shipment).filter(models.Shipment.id == shipment_id).first()
    
    if not db_shipment:
        return None
    
    # Update fields if provided
    if update_data.status:
        db_shipment.status = update_data.status
        # Auto-update delivered time if status changes to delivered
        if update_data.status == "delivered" and not db_shipment.delivered_at:
            db_shipment.delivered_at = datetime.now()
    if update_data.receiver_name:
        db_shipment.receiver_name = update_data.receiver_name
    if update_data.delivered_at:
        db_shipment.delivered_at = update_data.delivered_at
        
    db.commit()
    db.refresh(db_shipment)
    return db_shipment


# --- User Logic ---

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_user_by_id(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()


def create_user(db: Session, user_in: schemas.UserCreate):
    db_user = models.User(
        username=user_in.username,
        password_hash=security.hash_password(user_in.password),
        role=user_in.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username=username)
    if not user:
        return None
    if not security.verify_password(password, user.password_hash):
        return None
    return user


def _now_utc():
    return datetime.utcnow()


def is_user_session_active(user: models.User) -> bool:
    return bool(
        user.active_session_token
        and user.active_session_expires_at
        and user.active_session_expires_at > _now_utc()
    )


def cleanup_expired_session(db: Session, user: models.User) -> bool:
    if (
        user.active_session_token
        and user.active_session_expires_at
        and user.active_session_expires_at <= _now_utc()
    ):
        clear_user_session(db, user)
        return True
    return False


def set_user_session(db: Session, user: models.User, session_token: str, expires_delta) -> models.User:
    user.active_session_token = session_token
    user.active_session_expires_at = _now_utc() + expires_delta
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def clear_user_session(db: Session, user: models.User) -> models.User:
    user.active_session_token = None
    user.active_session_expires_at = None
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user_password(db: Session, user: models.User, new_password: str) -> models.User:
    user.password_hash = security.hash_password(new_password)
    user.active_session_token = None
    user.active_session_expires_at = None
    db.add(user)
    db.commit()
    db.refresh(user)
    return user