from datetime import UTC, datetime, timedelta

import jwt

SECRET_KEY = "wcDo0KNjgzNou9r9DFj5yr_W9lBp-HGV5JupyvheftM"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

def create_access_token(user_id: int, is_admin: bool):
	expire = datetime.now(UTC) + timedelta(
		minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
	
	payload = {
		"sub": str(user_id),
        "type": "access",
        "is_admin": is_admin,
		"exp": expire
	}

	token = jwt.encode(payload,
		SECRET_KEY, algorithm=ALGORITHM)

	return token

def create_refresh_token(user_id: int):
    expire = datetime.now(UTC) + timedelta(
        days=REFRESH_TOKEN_EXPIRE_DAYS
    )

    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": expire
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token

def decode_access_token(token: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        if payload.get("type") != "access":
             return None

        return payload

    except jwt.InvalidTokenError:
        return None

def decode_refresh_token(token: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        if payload.get("type") != "refresh":
            return None

        return payload

    except jwt.InvalidTokenError:
         return None