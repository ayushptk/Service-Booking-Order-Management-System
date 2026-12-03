"""Create and remove uniquely identified browser-test accounts. Reads credentials from stdin."""
import json, sys
from uuid import UUID
from sqlalchemy import delete
from sqlalchemy.orm import Session
from app.db.session import get_engine
from app.models import User, Service, Booking, UserRole
from app.core.security import hash_password

data = json.load(sys.stdin)
with Session(get_engine()) as db:
    ids = [UUID(data['admin_id']), UUID(data['customer_id'])]
    if data['action'] == 'create':
        for uid, role in zip(ids, [UserRole.ADMIN, UserRole.CUSTOMER]):
            db.add(User(id=uid, full_name='Demo ' + role.value.title(), email=f'{uid}@example.com', hashed_password=hash_password(data['password']), role=role))
    else:
        db.execute(delete(Booking).where(Booking.user_id.in_(ids)))
        db.execute(delete(Service).where(Service.slug == data['slug']))
        db.execute(delete(User).where(User.id.in_(ids)))
    db.commit()
