from app.database import SessionLocal
from app.models import User
from app.auth import verify_password

db = SessionLocal()
user = db.query(User).filter(User.national_id == '1199800000001').first()

print(f'User: {user.full_name}')
print(f'National ID: {user.national_id}')
print(f'Hash: {user.password_hash[:50]}...')
print(f'Verify "Mayor@2026": {verify_password("Mayor@2026", user.password_hash)}')
print(f'Verify "wrong": {verify_password("wrong", user.password_hash)}')
