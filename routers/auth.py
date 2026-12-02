from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import UserDB
from schemas import UserLogin, RefreshTokenRequest
from security import verify_password
from tokens import create_access_token, decode_refresh_token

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

@router.post("/refresh")
def refresh_access_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):

	payload = decode_refresh_token(request.refresh_token)

	if payload is None:
		raise HTTPException(
			status_code=401,
			detail="Invalid or expired token"
		)

	user_id = payload.get("sub")

	if user_id is None:
		raise HTTPException(
			status_code=401,
			detail="Invalid token payload",
			headers={"WWW-Authenticate": "Bearer"}
		)

	try:
		user_id = int(user_id)
	except (ValueError, TypeError):
		raise HTTPException(
			status_code=401,
			detail="Invalid token payload",
			headers={"WWW-Authenticate": "Bearer"}
		)

	db_user = db.execute(
		select(UserDB).where(UserDB.id == user_id)
	).scalar_one_or_none()

	if db_user is None:
		raise HTTPException(
			status_code=401,
			detail="User not found",
			headers={"WWW-Authenticate": "Bearer"}
		)

	access_token = create_access_token(db_user.id, db_user.is_admin)

	return {
		"access_token": access_token,
		"token_type": "bearer"
	}


	