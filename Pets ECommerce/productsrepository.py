from models import Product
from sqlalchemy import select

class ProductAlreadyExistsError(Exception):
    pass

class ProductRepository():
    def __init__(self, session):
        self.session = session

    def get_all_products(self):
        result = self.session.execute(select(Product))
        return result.scalars().all()

    def get_all_active_products(self):
        result = self.session.execute(select(Product).where(Product.status == "active"))
        return result.scalars().all()

    def get_product_by_name(self, product_name):
        result = self.session.execute(select(Product).where(Product.name == product_name))
        return result.scalars().first()

    def add_product(self, name, price, stock_quantity):
        existing_product = self.get_product_by_name(name)
        if existing_product:
            raise ProductAlreadyExistsError("This product already exists in the database. Instead, add the stock to it")

        product = Product(name=name, price=price, stock_quantity=stock_quantity)
        self.session.add(product)
        self.session.commit()
        return product

    def get_product_by_id(self, product_id):
        result = self.session.get(Product, product_id)
        return result

    def update_product(self, product_id, product_name, product_price):
        existing_product = self.get_product_by_id(product_id)
        if existing_product is None:
            raise ValueError("This product does not exist")
        
        product = self.get_product_by_name(product_name)
        if product is not None and product.id != product_id:
            raise ProductAlreadyExistsError("This product already exists")
        
        existing_product.name = product_name
        existing_product.price = product_price
        self.session.commit()

        return existing_product

    def add_stock(self, product_id, quantity):
        existing_product = self.get_product_by_id(product_id)
        if existing_product is None:
            raise ValueError("This product does not exist")

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")

        existing_product.stock_quantity = existing_product.stock_quantity + quantity
        self.session.commit()

        return existing_product

    def activate_product(self, product_id):
        product = self.get_product_by_id(product_id)
        if product is None:
            raise ValueError("The product you are trying to re-activate does not exist in the database")

        if product.status == "active":
            raise ValueError("This product is already active in the catalog")

        product.status = "active"

        self.session.commit()

        return product

    def remove_stock(self, product_id, quantity):
        existing_product = self.get_product_by_id(product_id)
        if existing_product is None:
            raise ValueError("This product does not exist")

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")

        if existing_product.stock_quantity < quantity:
            raise ValueError("Current stock is less than the quantity you want to remove")

        existing_product.stock_quantity = existing_product.stock_quantity - quantity
        self.session.commit()

        return existing_product


    def delete_product(self, product_id):
        product = self.get_product_by_id(product_id)
        if product is None:
            raise ValueError("The product you are trying to delete does not exist in the database")

        product.status = "inactive"

        self.session.commit()

        return product