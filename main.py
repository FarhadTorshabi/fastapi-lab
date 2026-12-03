from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from database import get_db
from exceptions import ProductNotFoundError
from routers import auth, users
from routers.categories import router as categories_router
from routers.products import router as products_router

app = FastAPI()
app.include_router(products_router)
app.include_router(categories_router)
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])

@app.get("/")
def root():
    return {"message": "Hello World"}

@app.get("/about")
def about():
    return {"message": "This is my FastAPI learning project."}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/hello")
def hello():
    return {"message": "Hello!"}


@app.get("/items/{item_id}")
def get_item(item_id: int, name: str=""):
    if not name.strip():
        return {
            "item_id": item_id,
            "name": "Unknown"
        }

    return {
        "item_id": item_id,
        "name": name
    }

def my_dependency():
    return {"message": "Hello from dependency"}

@app.get("/test")
def dependency_test(data = Depends(my_dependency)):
    return data

def my_dependecy_2():
    return {
        "username": "admin"
    }

@app.get("/test2")
def dependecy_test_2(user_data = Depends(my_dependecy_2)):
    if user_data["username"] == "admin":
        return {
            "message": "Welcome admin"
        }

def my_dependency_3(username: str):
    return {
        "username": username
    }

@app.get("/test3")
def dependency_test_3(username: dict = Depends(my_dependency_3)):
    return {
        "message": f"Welcome {username['username']}"
    }

@app.get("/test4")
def dependency_admin_test(username: dict = Depends(my_dependency_3)):
    if username["username"] == "admin":
        return {
            "message": "Welcome admin"
        }

    raise HTTPException(status_code=403, detail="Forbidden")

def admin_check(username: str):
    if username != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    return {
        "username": username
    }

@app.get("/test5")
def dependency_admin_without_check(username: dict = Depends(admin_check)):
    return {
        "message": "Welcome admin"
    }

@app.delete("/test6")
def test6(username: dict = Depends(admin_check)):
    return {
        "message": "Admin can delete"
    }

def get_current_user(username: str):
    if username == "alice":
        role = "admin"
    else:
        role = "user"
    return {
        "username": username,
        "role": role
    }

@app.get("/profile")
def profile(user: dict = Depends(get_current_user)):
    return {
        "username": user["username"],
        "role": user["role"]
    }

def get_admin_user(user: dict = Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    return user

@app.get("/admin-profile")
def admin_profile(user: dict = Depends(get_admin_user)):
    return {
        "username": user["username"],
        "role": user["role"]
    }


@app.get("/db-test")
def db_test(db: Session = Depends(get_db)):
    return {"message": "Database session received"}

@app.exception_handler(ProductNotFoundError)
async def product_not_found_handler(
    request: Request,
    exc: ProductNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": 404,
                "message": str(exc)
            }
        }
    )

@app.get("/test-error")
def test_error():
    raise ProductNotFoundError("Product with ID 10 was not found")

@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exc: HTTPException
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.status_code,
                "message": exc.detail
            }
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    
    details = []

    for error in exc.errors():
        details.append({"field": error["loc"][-1], "message": error["msg"]})

    content = {
        "error": {
            "code": 422,
            "message":"Validation failed",
            "details": details
        }
    }

    return JSONResponse(
        status_code=422,
        content=content
    )

    """ return JSONResponse(
        status_code=422,
        content=jsonable_encoder({
            "error": {
                "code": 422,
                "message": exc.errors()
            }
        })
    ) """