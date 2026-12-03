from datetime import UTC, datetime, timedelta

import jwt
from conftest import TestingSessionLocal

from models import UserDB
from schemas import UserResponse
from security import verify_password
from tokens import ALGORITHM, SECRET_KEY, decode_access_token


def test_user_register(empty_client):
    response = empty_client.post(
        "users/register",
        json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "strongpassword123"
        }
    )

    assert response.status_code == 201
    assert response.json()["username"] == "newuser"
    assert response.json()["email"] == "newuser@example.com"
    assert "hashed_password" not in response.json()

def test_register_duplicate_username(empty_client):
    user_data = {
        "username": "newuser",
        "email": "first@example.com",
        "password": "strongpassword123"
    }

    empty_client.post("/users/register", json=user_data)

    user_data["email"] = "second@example.com"

    response = empty_client.post("/users/register", json=user_data)

    assert response.status_code == 409

def test_register_duplicate_email(empty_client):
    user_data = {
        "username": "firstuser",
        "email": "same@example.com",
        "password": "strongpassword123"
    }

    empty_client.post("/users/register", json=user_data)

    user_data["username"] = "seconduser"

    response = empty_client.post("/users/register", json=user_data)

    assert response.status_code == 409

def test_password_is_hashed(empty_client):
    password = "strongpassword123"

    empty_client.post(
        "/users/register",
        json={
            "username": "hashuser",
            "email": "hashuser@example.com",
            "password": password
        }
    )

    db = TestingSessionLocal()
    try:
        user = db.query(UserDB).filter_by(username="hashuser").first()

        assert user.hashed_password  != password
        assert verify_password(password, user.hashed_password)
    finally:
        db.close()

def test_login_successful(empty_client):
    # First, register a user
    register_response = empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    user_id = register_response.json()["id"]

    # Then, log in with the same credentials
    response = empty_client.post(
        "/auth/login",
        json={
            "username": "loginuser",
            "password": "strongpassword123"
        }
    )

    token  = response.json()["access_token"]

    raw_payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )

    print(raw_payload)

    payload = decode_access_token(response.json()["access_token"])

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"

    assert payload is not None
    assert payload["sub"] == str(user_id)

def test_login_invalid_password(empty_client):
    # First, register a user
    empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    # Then, log in with an invalid password
    response = empty_client.post(
        "/auth/login",
        json={
            "username": "loginuser",
            "password": "invalidpassword"
        }
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid username or password."

def test_login_nonexistent_user(empty_client):
    # First, register a user
    empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    # Then, log in with a nonexistent user
    response = empty_client.post(
        "/auth/login",
        json={
            "username": "nonexistentuser",
            "password": "strongpassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid username or password."

def test_authorization_without_header(empty_client):
    
    response = empty_client.get(
        "/users/me"
    )

    assert response.status_code == 401

def test_authorization_with_header(empty_client):

    # First, register a user
    register_response = empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    user_id = register_response.json()["id"]

    # Then, log in with the same credentials
    response_login = empty_client.post(
        "/auth/login",
        json={
            "username": "loginuser",
            "password": "strongpassword123"
        }
    )

    token = response_login.json()["access_token"]

    response = empty_client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["id"] == user_id
    assert response.json()["username"] == register_response.json()["username"]
    assert response.json()["email"] == register_response.json()["email"]

def test_authorization_invalid_token(empty_client):

    token = "Invalid token"

    response = empty_client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401
    

def test_authorization_expired_token(empty_client):
    payload = {
        "sub": "1",
        "exp": datetime.now(UTC) - timedelta(minutes=1)
    } 

    expired_token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = empty_client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401

def test_not_admin_user(empty_client):
    # First, register a user
    register_response = empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    user_id = register_response.json()["id"]

    # Then, log in with the same credentials
    response_login = empty_client.post(
        "/auth/login",
        json={
            "username": "loginuser",
            "password": "strongpassword123"
        }
    )

    token = response_login.json()["access_token"]

    response = empty_client.get(
        "/users/admin",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403

def test_admin_user(empty_client):
    # First, register a user
    register_response = empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    db = TestingSessionLocal()
    try:
        user = db.query(UserDB).filter_by(username="loginuser").first()

        user.is_admin = True
        db.commit()
    finally:
        db.close()

    # Then, log in with the same credentials
    response_login = empty_client.post(
        "/auth/login",
        json={
            "username": "loginuser",
            "password": "strongpassword123"
        }
    )

    token = response_login.json()["access_token"]

    response = empty_client.get(
        "/users/admin",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

def test_admin_access_revoked_after_login(empty_client):
    # First, register a user
    register_response = empty_client.post(
        "/users/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "strongpassword123"
        }
    )

    db = TestingSessionLocal()
    try:
        user = db.query(UserDB).filter_by(username="loginuser").first()

        user.is_admin = True
        db.commit()
    finally:
        db.close()

    # Then, log in with the same credentials
    response_login = empty_client.post(
        "/auth/login",
        json={
            "username": "loginuser",
            "password": "strongpassword123"
        }
    )

    token = response_login.json()["access_token"]

    db = TestingSessionLocal()
    try:
        user = db.query(UserDB).filter_by(username="loginuser").first()
        user.is_admin = False
        db.commit()
    finally:
        db.close()

    response = empty_client.get(
        "/users/admin",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403