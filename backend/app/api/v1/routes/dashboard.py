"""Aggregate dashboards; counts are computed across all matching records."""
from fastapi import APIRouter
from sqlalchemy import select, func
from app.api.deps import AdminUser, CustomerUser, DBSession
from app.models import User, Service, Booking, UserRole, BookingStatus

router = APIRouter(tags=["dashboard"])

def summary(db, user_id=None):
    condition = [] if user_id is None else [Booking.user_id == user_id]
    counts = dict(db.execute(select(Booking.status, func.count()).where(*condition).group_by(Booking.status)).all())
    return {
        "upcoming": db.scalar(select(func.count()).select_from(Booking).where(*condition, Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]), (Booking.booking_date + Booking.start_time) >= func.localtimestamp())),
        "total_bookings": sum(counts.values()),
        "pending": counts.get(BookingStatus.PENDING, 0),
        "confirmed": counts.get(BookingStatus.CONFIRMED, 0),
        "completed": counts.get(BookingStatus.COMPLETED, 0),
    }

@router.get("/dashboard")
def customer_dashboard(db: DBSession, customer: CustomerUser):
    return summary(db, customer.id)

@router.get("/admin/dashboard")
def admin_dashboard(db: DBSession, admin: AdminUser):
    return {**summary(db),
        "total_customers": db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.CUSTOMER)),
        "total_services": db.scalar(select(func.count()).select_from(Service))}
