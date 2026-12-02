from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_current_admin, get_current_user
from models import UserDB
from schemas import UserCreate, UserResponse
from security import hash_password

router = APIRouter()

@router.post("/register", status_code=201, response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):

	db_user = db.execute(
		select(UserDB).where(
			(UserDB.username == user.username) | 
			(UserDB.email == user.email)
		)
	)
	db_user = db_user.scalar_one_or_none()
	
	if db_user is not None:
		raise HTTPException(
			status_code=409,
			detail="This username or email already exists."
		)
	
	hashed_password = hash_password(user.password)

	new_user = UserDB(username=user.username,
		email=user.email,
		hashed_password=hashed_password
	)
	try:
		db.add(new_user)
		db.commit()
		db.refresh(new_user)

	except IntegrityError:
		db.rollback()
		raise HTTPException(
			status_code=409,
			detail="Username or email already exists"
		)

	return new_user

@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: UserDB = Depends(get_current_user)):
	return current_user

@router.get("/admin", response_model=UserResponse)
def read_current_admin(current_admin: UserDB = Depends(get_current_admin)):
	return current_admin