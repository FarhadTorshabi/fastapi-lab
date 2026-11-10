import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import get_db
from main import app
from models import Base, ProductDB

SQLALCHEMY_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(bind=test_engine)

@pytest.fixture
def client():
    # 1. Create database tables in the test database
    Base.metadata.create_all(bind=test_engine)
    
    db = TestingSessionLocal()
    try:
        product = ProductDB(name="Laptop", price=1200.0)
        db.add(product)
        db.commit()
        product_id = product.id
    finally:
        db.close()

    # 2. Define override_get_db()
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # 3. Override_the database dependency
    app.dependency_overrides[get_db] = override_get_db

    try:
        # 4. Create TestClient and yield it to send HTTP requests to our application
        with TestClient(app) as test_client:
            test_client.product_id = product_id
            #. 5 Pytest gives the client to the test function
            yield test_client
    finally:
        # 6. Clean up: remove the dependency override and clears the entries in the dependency_overrides dictionary
        # and remove the dependency replacement rules from FastAPI
        app.dependency_overrides.clear()
        # 7. drop the test tables
        Base.metadata.drop_all(bind=test_engine)


def test_read_products(client):
    # client.get(): sends a GET request
    # response: receives an HTTP response object
    response: Response = client.get("/db-products")

    # response.status_code: returns an integer
    assert response.status_code == 200

    # resonse.json(): converts the JSON body into Python data
    products = response.json()

    assert isinstance(products, list)
    assert len(products) > 0

    assert products[0]["name"] == "Laptop"
    assert products[0]["price"] == 1200.0
    
@pytest.fixture
def empty_client():
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)

def test_read_products_empty(empty_client):
    response: Response = empty_client.get("/db-products")

    assert response.status_code == 200

    assert response.json() == []

def test_product_not_found(client):
    response = client.get("/db-products/99")

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"

def test_product_inserted(client):
    response: Response = client.get(f"/db-products/{client.product_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Laptop"
    assert response.json()["price"] == 1200.0

def test_invalid_product_id(client):
    response: Response = client.get("/db-products/abc")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "product_id"]

def test_create_product(client):
    response: Response = client.post("/db-products", json={"name": "Keyboard", "price": 75.0})

    assert response.status_code == 201
    assert response.json()["id"] is not None
    assert response.json()["name"] == "Keyboard"
    assert response.json()["price"] == 75.0

def test_create_product_invalid_price(client):
    response = client.post("/db-products", json={"name": "Keyboard", "price": "expensive"})

    assert response.status_code == 422

def test_update_product(client):
    response = client.put(
        f"/db-products/{client.product_id}",
        json={"name": "Gaming Laptop", "price": 1500.0}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Gaming Laptop"
    assert response.json()["price"] == 1500.0

def test_update_product_not_found(client):
    response = client.put(
        "/db-products/999",
        json={"name": "Gaming Laptop", "price": 1500.0}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"

def test_delete_product(client):
    response = client.delete(f"/db-products/{client.product_id}")

    assert response.status_code == 200
    assert response.json()["message"] == (f"Product with product id {client.product_id} deleted successfully.")

    # Confirm the product no longer exists
    get_response = client.get(f"/db-products/{client.product_id}")
    assert get_response.status_code == 404