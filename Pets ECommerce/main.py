from database import Session, Base, engine
from JWT_Manager import JWT_Manager
from flask import Flask
from usersrepository import UserRepository
from productsrepository import ProductRepository
from invoicesrepository import InvoiceRepository
from CartRepository import CartRepository
from models import User
from sqlalchemy import select
from CacheManager import MyCacheManager
from products_routes import products_routes
from cart_routes import carts_routes
from invoices_routes import invoices_routes
from sales_routes import sales_routes
from authentication_routes import authentication_routes


def create_initial_admin(users_repo):
    existing_admin = users_repo.session.execute(select(User).where(User.role == "admin"))
    result = existing_admin.scalars().first()
    if result:
        return

    users_repo.add_user("admin", "1234", "admin")

app = Flask("user-service")

def create_app(users_repo, products_repo, invoices_repo, carts_repo, jwt_manager, cache_manager):
    app = Flask("user-service")

    @app.route("/liveness")
    def liveness():
        return "<h1>Hello, World!</h1>"

    authentication_routes(app, users_repo, jwt_manager)
    products_routes(app, products_repo, jwt_manager, cache_manager)
    carts_routes(app, carts_repo, jwt_manager)
    sales_routes(app, invoices_repo, jwt_manager, cache_manager)
    invoices_routes(app, invoices_repo, jwt_manager, cache_manager)

    return app


if __name__ == "__main__":
    cache_manager = MyCacheManager(
        host= "cub-helping-plucky-13619.db.redis.io",
        port= "17303",
        password= "PLACEHOLDER",
    )
    with open("keys/private_key.pem", "rb") as file:
        private_key = file.read()

    with open("keys/public_key.pem", "rb") as file:
        public_key = file.read()

    jwt_manager = JWT_Manager(private_key, public_key)
    Base.metadata.create_all(engine)

    session = Session()

    users_repo = UserRepository(session)
    products_repo = ProductRepository(session)
    invoices_repo = InvoiceRepository(session)
    carts_repo = CartRepository(session)

    create_initial_admin(users_repo)

    app = create_app(users_repo, products_repo, invoices_repo, carts_repo, jwt_manager, cache_manager)

    app.run(host="localhost", port=5000, debug=True)