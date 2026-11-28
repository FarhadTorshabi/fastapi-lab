from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import UserDB
from schemas import UserLogin
from security import verify_password
from tokens import create_access_token

router = APIRouter()

@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
	db_user = db.execute(
			select(UserDB).where(
				UserDB.username == user.username)).scalar_one_or_none()

	if db_user is None:
		raise HTTPException(
			status_code=401,
			detail="Invalid username or password."
		)

	if not verify_password(user.password, db_user.hashed_password):
		raise HTTPException(
			status_code=401,
			detail="Invalid username or password.")

	access_token = create_access_token(db_user.id, db_user.is_admin)
	
	return {
		"access_token": access_token,
		"token_type": "bearer"
	}

