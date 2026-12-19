from models import Invoice, InvoiceDetails, Product, User, Cart
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from decimal import Decimal, InvalidOperation

class InvoiceRepository:
    def __init__(self, session):
        self.session = session

    def get_all_invoices(self):
        result = self.session.execute(
            select(Invoice).options(
                selectinload(Invoice.invoice_details)
                .selectinload(InvoiceDetails.product)
            )
        )
        return result.scalars().all()

    def get_invoice_by_id(self, invoice_id):
        result = self.session.get(Invoice, invoice_id)
        return result

    def get_invoices_by_user(self, user_id):
        result = self.session.execute(
            select(Invoice)
            .options(
                selectinload(Invoice.invoice_details)
                .selectinload(InvoiceDetails.product)
            )
            .where(Invoice.user_id == user_id)
        )
        return result.scalars().all()

    def get_invoice_details(self, invoice_id):
        existing_invoice = self.get_invoice_by_id(invoice_id)
        if existing_invoice is None:
            raise ValueError("This invoice does not exist")

        result = self.session.execute(select(InvoiceDetails).where(InvoiceDetails.invoice_id == invoice_id))
        return result.scalars().all()

    def create_invoice(self, user_id, billing_address, payment_amount):
        existing_user = self.session.get(User, user_id)
        if existing_user is None:
            raise ValueError("User does not exist in the database")

        result = self.session.execute(
            select(Cart).where(Cart.user_id == user_id))
        
        existing_cart = result.scalars().first()

        if existing_cart is None:
            raise ValueError("This user does not have a cart assigned")

        if not existing_cart.cart_details:
            raise ValueError("The cart is empty, please add products to complete a purchase")

        invoice_items = []
        subtotals = []

        for cart_detail in existing_cart.cart_details:
            product_id = cart_detail.product_id
            quantity = cart_detail.quantity
            product = cart_detail.product

            if product is None:
                raise ValueError("This product does not exist in the database")

            if product.status != "active":
                raise ValueError("This product is currently not available for purchase")

            if not isinstance(quantity, int):
                raise ValueError("Quantity must be an integer")
            
            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero")

            if product.stock_quantity < quantity:
                raise ValueError(f"There is not enough stock of {product.name} available to complete this purchase")

            subtotal = quantity * product.price

            invoice_items.append({"product_id": product_id, "product_name": product.name, "quantity": quantity, "unit_price": product.price})
            subtotals.append(subtotal)

        try:
            payment_amount = Decimal(str(payment_amount))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Payment amount is not valid")

        if not payment_amount.is_finite():
            raise ValueError("Payment amount is not valid")

        if payment_amount <= 0:
            raise ValueError("Payment amount should be greater than zero")
        
        total = sum(subtotals)
        if payment_amount != total:
            raise ValueError("Payment was declined")

        try: 
            invoice = Invoice(user_id=user_id, total=total, billing_address=billing_address, payment_method="SINPE", payment_status="approved")
            self.session.add(invoice)
            self.session.flush()

            for item in invoice_items:
                invoice_details = InvoiceDetails(invoice_id=invoice.id, product_id=item["product_id"], product_name=item["product_name"], sold_quantity=item["quantity"], unit_price=item["unit_price"]
        )

                self.session.add(invoice_details)

            for item in invoice_items:
                product = self.session.get(Product, item["product_id"])
                product.stock_quantity -= item["quantity"]

            existing_cart.cart_details.clear()
            self.session.commit()

        except Exception:
            self.session.rollback()
            raise

        return invoice

    def return_invoice(self, invoice_id):
        existing_invoice = self.get_invoice_by_id(invoice_id)
        if existing_invoice is None:
            raise ValueError("This invoice does not exist")

        if existing_invoice.invoice_status == "returned":
            raise ValueError("This invoice was already returned")

        if existing_invoice.payment_status != "approved":
            raise ValueError("This invoice cannot be returned as payment status is not approved")

        try: 
            for invoice_detail in existing_invoice.invoice_details:
                product = invoice_detail.product
                product.stock_quantity += invoice_detail.sold_quantity

            existing_invoice.invoice_status = "returned"
            self.session.commit()

        except Exception:
            self.session.rollback()
            raise

        return existing_invoice