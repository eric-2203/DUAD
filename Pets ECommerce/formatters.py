from decimal import Decimal

def format_cart(cart):
    cart_items = []
    total = Decimal("0")

    for cart_detail in cart.cart_details:
        product_id = cart_detail.product_id
        product_name = cart_detail.product.name
        product_price = cart_detail.product.price
        quantity = cart_detail.quantity
        subtotal = product_price * quantity
        total += subtotal

        product_details = {
            "product_id": product_id,
            "product_name": product_name,
            "product_price": float(product_price),
            "quantity": quantity,
            "subtotal": float(subtotal),
        }
        cart_items.append(product_details)

    return {"items": cart_items, "total": float(total)}

def format_invoice(invoice):
    invoice_items = []

    for item in invoice.invoice_details:
        product_id = item.product_id
        product_name = item.product_name
        sold_quantity = item.sold_quantity
        unit_price = item.unit_price
        subtotal = sold_quantity * unit_price

        invoice_details = {
            "product_id": product_id,
            "product_name": product_name,
            "sold_quantity": sold_quantity,
            "unit_price": float(unit_price),
            "subtotal": float(subtotal),
        }
        invoice_items.append(invoice_details)

    general_info = {
        "invoice_id": invoice.id,
        "date_created": invoice.date_created,
        "billing_address": invoice.billing_address,
        "payment_status": invoice.payment_status,
        "invoice_status": invoice.invoice_status,
        "payment_method": invoice.payment_method,
        "total": float(invoice.total),
        "invoice_items": invoice_items,
    }

    return general_info

def format_product(product):
    formatted_product = product.to_dict()
    formatted_product["price"] = float(formatted_product["price"])
    return formatted_product