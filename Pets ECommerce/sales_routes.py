from flask import jsonify, request
from authentication_routes import requires_authentication
from formatters import format_invoice


def sales_routes(app, invoices_repo, jwt_manager, cache_manager):

    @app.route("/sales/checkout", methods=['POST'])
    @requires_authentication(jwt_manager)
    def complete_purchase(decoded):
        user_id = decoded["id"]

        data = request.get_json()

        try: 
            if not isinstance(data, dict):
                return jsonify(error="Request body must be a JSON object"), 400

            billing_address = data.get("billing_address")
            payment_amount = data.get("payment_amount")

            if billing_address is None:
                return jsonify(error="Billing address is missing"), 400

            if not isinstance(billing_address, str):
                return jsonify(error="Billing address must be a string"), 400

            if billing_address.strip() == "":
                return jsonify(error="Billing address cannot be empty"), 400

            billing_address = billing_address.strip()

            if payment_amount is None:
                return jsonify(error="Payment amount is missing"), 400

            result = invoices_repo.create_invoice(user_id, billing_address, payment_amount)

            formatted_info = format_invoice(result)

        except ValueError as error:
            return jsonify(error=str(error)), 400

        cache_keys = ["products:active", "products:all"]

        for detail in result.invoice_details:
            product = detail.product
            product_name = product.name.strip().lower()

            cache_keys.append(f"product:active:id:{product.id}")
            cache_keys.append(f"product:all:id:{product.id}")
            cache_keys.append(f"product:active:{product_name}")
            cache_keys.append(f"product:all:{product_name}")

        for cache_key in cache_keys:
            cache_manager.delete_data(cache_key)

        return jsonify(formatted_info), 201