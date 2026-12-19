from main import create_app
from productsrepository import ProductAlreadyExistsError
from decimal import Decimal


class FakeJWTManager:
    def __init__(self, role="user"):
        self.role = role

    def decode(self, token):
        return {"id": 2, "role": self.role}

    def encode(self, payload):
        return "fake-token"

class FakeUser:
    def __init__(self, username):
        self.username = username
        self.id = 1
        self.role = "user"

    def to_dict(self):
        return {
            "id": 1,
            "username": self.username,
            "role": "user",
        }

class FakeUsersRepository:
    def add_user(self, username, password):
        return FakeUser(username)

    def check_credentials(self, username, password):
        if username == "test_user" and password == "testpassword123!":
            return FakeUser(username)
        return None

class FakeProduct:
    def __init__(self, name, price, stock_quantity):
        self.id = 1
        self.name = name
        self.price = price
        self.stock_quantity = stock_quantity
        self.status = "active"

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "stock_quantity": self.stock_quantity,
            "status": self.status,
        }

class FakeProductsRepository:
    def add_product(self, name, price, stock_quantity):
        return FakeProduct(name, price, stock_quantity)


class FakeCacheManager:
    def delete_data(self, key):
        pass

class FakeDuplicateProductRepository:
    def add_product(self, name, price, stock_quantity):
        raise ProductAlreadyExistsError(
            "This product already exists in the database. Instead, add the stock to it"
        )

class FakeEmptyCartRepository:
    def get_cart_by_user(self, user_id):
        return None

class FakeCartDetail:
    def __init__(self, product_id, quantity):
        self.product_id = product_id
        self.quantity = quantity
        self.product = FakeProduct(
            "correa azul",
            Decimal("12.50"),
            10,
        )

class FakeCart:
    def __init__(self, detail):
        self.cart_details = [detail]
        detail.cart = self


class FakeAddCartRepository:
    def add_product_to_cart(self, user_id, product_id, quantity):
        detail = FakeCartDetail(product_id, quantity)
        return FakeCart(detail)

class FakeUpdateCartRepository:
    def update_quantity(self, user_id, product_id, quantity):
        detail = FakeCartDetail(product_id, quantity)
        FakeCart(detail)
        return detail

class FakeEmptyCart:
    cart_details = []

class FakeRemoveCartRepository:
    def remove_product_from_cart(self, user_id, product_id):
        pass

    def get_cart_by_user(self, user_id):
        return FakeEmptyCart()

class FakeEmptyInvoiceRepository:
    def get_invoices_by_user(self, user_id):
        return []

class FakeMissingInvoiceRepository:
    def get_invoice_by_id(self, invoice_id):
        return None
    
def test_liveness_returns_200():
    app = create_app(
        users_repo=None,
        products_repo=None,
        invoices_repo=None,
        carts_repo=None,
        jwt_manager=None,
        cache_manager=None,
    )
    app.config["TESTING"] = True
    client = app.test_client()

    response = client.get("/liveness")

    assert response.status_code == 200
    assert response.get_data(as_text=True) == "<h1>Hello, World!</h1>"

def test_products_requires_authentication():
    app = create_app(None, None, None, None, None, None)
    client = app.test_client()

    response = client.get("/products")

    assert response.status_code == 401
    assert response.get_json() == {
        "error": "Authorization token is missing"
    }

def test_user_cannot_create_product():
    app = create_app(None, None, None, None, FakeJWTManager(), None)
    client = app.test_client()

    response = client.post(
        "/products",
        headers={"Authorization": "Bearer test-token"},
        json={},
    )

    assert response.status_code == 403
    assert response.get_json() == {
        "error": "User is not allowed to perform this action"
    }

def test_register_user():
    app = create_app(FakeUsersRepository(), None, None, None, None, None)
    client = app.test_client()

    response = client.post(
        "/register",
        json= {
            "username": "test_user",
            "password": "testpassword123!"
        },
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "id": 1,
        "username": "test_user",
        "role": "user",
    }

def test_register_rejects_password_with_only_spaces():
    app = create_app(None, None, None, None, None, None)
    client = app.test_client()

    response = client.post(
        "/register",
        json={
            "username": "test_user",
            "password": "   ",
        },
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Password cannot be empty or just spaces"
    }

def test_login_rejects_invalid_credentials():
    app = create_app(FakeUsersRepository(), None, None, None, None, None)
    client = app.test_client()

    response = client.post(
        "/login",
        json={
            "username": "unknown_user",
            "password": "wrong_password",
        },
    )

    assert response.status_code == 401
    assert response.get_json() == {
        "error": "Invalid credentials"
    }

def test_login_returns_token_with_valid_credentials():
    app = create_app(
        FakeUsersRepository(),
        None,
        None,
        None,
        FakeJWTManager(),
        None,
    )
    client = app.test_client()

    response = client.post(
        "/login",
        json={
            "username": "test_user",
            "password": "testpassword123!",
        },
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "token": "fake-token"
    }

def test_get_products_rejects_empty_name():
    app = create_app(None, None, None, None, FakeJWTManager(), None)
    client = app.test_client()

    response = client.get(
        "/products?name=%20%20",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Product name cannot be empty"
    }

def test_admin_cannot_add_product_without_name():
    app = create_app(None, None, None, None, FakeJWTManager(role="admin"), None)
    client = app.test_client()

    response = client.post(
        "/products",
        headers={"Authorization": "Bearer test-token"},
        json={},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Product name is missing"
    }

def test_admin_cannot_add_product_with_boolean_price():
    app = create_app(None, None, None, None, FakeJWTManager(role="admin"), None)
    client = app.test_client()

    response = client.post(
        "/products",
        headers={"Authorization": "Bearer test-token"},
        json={
            "name": "correa roja",
            "price": True,
            "stock_quantity": 3,
        },
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Price cannot be a boolean"
    }

def test_admin_can_add_product():
    app = create_app(
        None,
        FakeProductsRepository(),
        None,
        None,
        FakeJWTManager(role="admin"),
        FakeCacheManager(),
    )
    client = app.test_client()

    response = client.post(
        "/products",
        headers={"Authorization": "Bearer test-token"},
        json={
            "name": "correa azul",
            "price": 12.50,
            "stock_quantity": 10,
        },
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "id": 1,
        "name": "correa azul",
        "price": 12.5,
        "stock_quantity": 10,
        "status": "active",
    }

def test_admin_cannot_add_duplicate_product():
    app = create_app(
        None,
        FakeDuplicateProductRepository(),
        None,
        None,
        FakeJWTManager(role="admin"),
        None,
    )
    client = app.test_client()

    response = client.post(
        "/products",
        headers={"Authorization": "Bearer test-token"},
        json={
            "name": "correa azul",
            "price": 12.50,
            "stock_quantity": 10,
        },
    )

    assert response.status_code == 409
    assert response.get_json() == {
        "error": "This product already exists in the database. Instead, add the stock to it"
    }

def test_cart_rejects_quantity_sent_as_string():
    app = create_app(None, None, None, None, FakeJWTManager(), None)
    client = app.test_client()

    response = client.post(
        "/cart",
        headers={"Authorization": "Bearer test-token"},
        json={
            "product_id": 1,
            "quantity": "2",
        },
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Quantity must be an integer number"
    }

def test_get_cart_returns_empty_cart_when_user_has_none():
    app = create_app(None, None, None, FakeEmptyCartRepository(), FakeJWTManager(), None)
    client = app.test_client()

    response = client.get(
        "/cart",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "items": [],
        "total": 0.0,
    }

def test_user_can_add_product_to_cart():
    app = create_app(
        None,
        None,
        None,
        FakeAddCartRepository(),
        FakeJWTManager(),
        None,
    )
    client = app.test_client()

    response = client.post(
        "/cart",
        headers={"Authorization": "Bearer test-token"},
        json={"product_id": 1, "quantity": 2},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "items": [
            {
                "product_id": 1,
                "product_name": "correa azul",
                "product_price": 12.5,
                "quantity": 2,
                "subtotal": 25.0,
            }
        ],
        "total": 25.0,
    }

def test_user_can_update_cart_quantity():
    app = create_app(
        None,
        None,
        None,
        FakeUpdateCartRepository(),
        FakeJWTManager(),
        None,
    )
    client = app.test_client()

    response = client.put(
        "/cart/product/1",
        headers={"Authorization": "Bearer test-token"},
        json={"quantity": 3},
    )

    assert response.status_code == 200
    assert response.get_json()["items"][0]["quantity"] == 3
    assert response.get_json()["total"] == 37.5

def test_user_can_remove_product_from_cart():
    app = create_app(
        None,
        None,
        None,
        FakeRemoveCartRepository(),
        FakeJWTManager(),
        None,
    )
    client = app.test_client()

    response = client.delete(
        "/cart/product/1",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "items": [],
        "total": 0.0,
    }

def test_checkout_requires_payment_amount():
    app = create_app(None, None, None, None, FakeJWTManager(), None)
    client = app.test_client()

    response = client.post(
        "/sales/checkout",
        headers={"Authorization": "Bearer test-token"},
        json={"billing_address": "San José, Costa Rica"},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Payment amount is missing"
    }

def test_user_without_invoices_gets_empty_list():
    app = create_app(
        None,
        None,
        FakeEmptyInvoiceRepository(),
        None,
        FakeJWTManager(),
        None,
    )
    client = app.test_client()

    response = client.get(
        "/invoices",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.get_json() == []

def test_get_invoice_returns_404_when_missing():
    app = create_app(
        None,
        None,
        FakeMissingInvoiceRepository(),
        None,
        FakeJWTManager(),
        None,
    )
    client = app.test_client()

    response = client.get(
        "/invoices/999",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 404
    assert response.get_json() == {
        "error": "This invoice does not exist"
    }