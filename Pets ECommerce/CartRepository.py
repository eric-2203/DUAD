from models import Cart, Product, CartDetails
from sqlalchemy import select

class CartRepository():
    def __init__(self, session):
        self.session = session

    def get_cart_by_user(self, user_id):
        result = self.session.execute(select(Cart).where(Cart.user_id == user_id))
        return result.scalars().first()

    def add_product_to_cart(self, user_id, product_id, quantity):

        existing_product = self.session.get(Product, product_id)

        if existing_product is None:
            raise ValueError("Product does not exist in the database")
        if existing_product.status != "active":
            raise ValueError("This product is not currently active in the catalog")
        if isinstance(quantity, bool):
            raise ValueError("Quantity cannot be a boolean")
        if not isinstance(quantity, int):
            raise ValueError("Quantity must be an integer number")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")
        if existing_product.stock_quantity < quantity:
            raise ValueError(f"There is not enough stock for {existing_product.name}")
        
        cart = self.get_cart_by_user(user_id)
        if cart is None:
            cart = Cart(user_id=user_id)
            self.session.add(cart)

        product_already_in_cart = False

        try: 
            for cart_detail in cart.cart_details:
                if cart_detail.product_id == product_id:
                    if cart_detail.quantity + quantity > existing_product.stock_quantity:
                        raise ValueError(f"There is not enough stock for {existing_product.name}")
                    cart_detail.quantity = cart_detail.quantity + quantity
                    product_already_in_cart = True
                    break

            if not product_already_in_cart:
                new_cart_detail = CartDetails(cart=cart, product_id=product_id, quantity=quantity)
                self.session.add(new_cart_detail)

            self.session.commit()

        except Exception:
            self.session.rollback()
            raise

        return cart

    def update_quantity(self, user_id, product_id, quantity):
        existing_product = self.session.get(Product, product_id)

        if existing_product is None:
            raise ValueError("Product does not exist in the database")
        if existing_product.status != "active":
            raise ValueError("This product is not currently active in the catalog")
        if isinstance(quantity, bool):
            raise ValueError("Quantity cannot be a boolean")
        if not isinstance(quantity, int):
            raise ValueError("Quantity must be an integer number")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero")
        if existing_product.stock_quantity < quantity:
            raise ValueError(f"There is not enough stock for {existing_product.name}")
        
        cart = self.get_cart_by_user(user_id)
        if cart is None:
            raise ValueError("This user does not have a cart assigned yet")

        updated_detail = None
        try: 
            for cart_detail in cart.cart_details:
                if cart_detail.product_id == product_id:
                    cart_detail.quantity = quantity
                    updated_detail = cart_detail
                    break

            if updated_detail is None:
                raise ValueError("This product is currently not in the cart")

            self.session.commit()
            
        except Exception:
            self.session.rollback()
            raise

        return updated_detail

    def remove_product_from_cart(self, user_id, product_id):

        cart = self.get_cart_by_user(user_id)
        if cart is None:
            raise ValueError("This user does not have a cart assigned yet")

        deleted_item = None
        try: 
            for cart_detail in cart.cart_details:
                if cart_detail.product_id == product_id:
                    cart.cart_details.remove(cart_detail)
                    deleted_item = cart_detail
                    break

            if deleted_item is None:
                raise ValueError("This product is currently not in the cart")

            self.session.commit()

        except Exception:
            self.session.rollback()
            raise

        return deleted_item