"""Opt-in verification against development PostgreSQL; only test-owned rows are removed."""
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date, time, timedelta
from uuid import uuid4
import pytest
from sqlalchemy import delete, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.db.session import get_engine
from app.models import User, Service, Booking, BookingStatus
from app.services.booking import create_booking
from app.schemas.booking import BookingCreate
from app.core.exceptions import BookingConflictError

@pytest.mark.skipif(os.getenv('RUN_LIVE_POSTGRES') != '1', reason='Explicit development database opt-in required')
def test_concurrent_overlap_and_adjacent_slots():
    engine = get_engine()
    assert engine.dialect.name == 'postgresql'
    uid, sid = uuid4(), uuid4()
    barrier = Barrier(2)
    def reserve():
        with Session(engine) as db:
            db.execute(text("SET LOCAL statement_timeout = '10000'"))
            barrier.wait(timeout=10)
            try:
                create_booking(db, customer=User(id=uid), payload=BookingCreate(service_id=sid, booking_date=date.today()+timedelta(days=30), start_time=time(10)))
                return 'created'
            except BookingConflictError:
                db.rollback()
                return 'conflict'
    try:
        with Session(engine) as db:
            db.add(User(id=uid, full_name='Concurrency Test', email=f'{uid}@example.com', hashed_password='not-a-login-account'))
            db.add(Service(id=sid, name='Concurrency Test', slug=f'test-{sid}', price=10, duration_minutes=60))
            db.commit()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(reserve) for _ in range(2)]
            assert sorted(f.result(timeout=20) for f in futures) == ['conflict', 'created']
        with Session(engine) as db:
            db.add(Booking(user_id=uid, service_id=sid, booking_date=date.today()+timedelta(days=30), start_time=time(11), end_time=time(12), price_snapshot=10))
            db.commit()
    finally:
        with Session(engine) as db:
            db.execute(delete(Booking).where(Booking.user_id == uid, Booking.service_id == sid))
            db.execute(delete(Service).where(Service.id == sid))
            db.execute(delete(User).where(User.id == uid))
            db.commit()
