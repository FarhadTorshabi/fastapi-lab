from datetime import UTC, datetime, timedelta

import jwt

SECRET_KEY = "wcDo0KNjgzNou9r9DFj5yr_W9lBp-HGV5JupyvheftM"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(user_id: int, is_admin: bool):
	expire = datetime.now(UTC) + timedelta(
		minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
	
	payload = {
		"sub": str(user_id),
        "is_admin": is_admin,
		"exp": expire
	}

	token = jwt.encode(payload,
		SECRET_KEY, algorithm=ALGORITHM)

	return token
	
def decode_access_token(token: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        return payload

    except jwt.InvalidTokenError:
        return None
