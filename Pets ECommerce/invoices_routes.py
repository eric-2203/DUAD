from flask import jsonify, request
from decimal import Decimal, InvalidOperation
from authentication_routes import requires_role, requires_authentication
from formatters import format_invoice

def invoices_routes(app, invoices_repo, jwt_manager, cache_manager):
    @app.route("/invoices", methods=['GET'])
    @requires_authentication(jwt_manager)
    def get_invoices(decoded):
        user_id = decoded["id"]
        user_role = decoded["role"]

        if user_role == "admin":
            invoices = invoices_repo.get_all_invoices()
            all_invoices = []

            for invoice in invoices:
                all_invoices.append(format_invoice(invoice))

            return jsonify(all_invoices), 200

        elif user_role == "user":
            user_invoices = invoices_repo.get_invoices_by_user(user_id)
            all_user_invoices =[]

            for invoice in user_invoices:
                all_user_invoices.append(format_invoice(invoice))

            return jsonify(all_user_invoices), 200

        else:
            return jsonify(error="User role is not allowed"), 403

    @app.route("/invoices/user/<user_id>", methods=['GET'])
    @requires_role("admin", jwt_manager)
    def get_invoices_by_user_id(user_id):
        try:
            user_id = int(user_id)

        except ValueError:
            return jsonify(error="Invalid user ID"), 400

        result = invoices_repo.get_invoices_by_user(user_id)

        all_invoices = []

        for invoice in result:
            all_invoices.append(format_invoice(invoice))

        return jsonify(all_invoices), 200

    @app.route("/invoices/<int:invoice_id>", methods=['GET'])
    @requires_authentication(jwt_manager)
    def get_invoice_by_id(decoded, invoice_id):

        user_id = decoded["id"]
        user_role = decoded["role"]

        result = invoices_repo.get_invoice_by_id(invoice_id)

        if result is None:
            return jsonify(error="This invoice does not exist"), 404

        if user_role == "user":
            if result.user_id != user_id:
                return jsonify(error="This user is not allowed to view this invoice"), 403

        elif user_role != "admin":
            return jsonify(error="User role is not allowed"), 403

        formatted_result = format_invoice(result)

        return jsonify(formatted_result), 200

    @app.route("/invoices/<int:invoice_id>/return", methods=['POST'])
    @requires_role("admin", jwt_manager)
    def return_invoice(invoice_id):
        try: 
            returned_invoice = invoices_repo.return_invoice(invoice_id)
        except ValueError as error:
            return jsonify(error=str(error)), 400

        cache_keys = ["products:active", "products:all"]

        for detail in returned_invoice.invoice_details:
            product = detail.product
            product_name = product.name.strip().lower()

            cache_keys.append(f"product:active:id:{product.id}")
            cache_keys.append(f"product:all:id:{product.id}")
            cache_keys.append(f"product:active:{product_name}")
            cache_keys.append(f"product:all:{product_name}")

        for cache_key in cache_keys:
            cache_manager.delete_data(cache_key)

        formatted_result = format_invoice(returned_invoice)

        return jsonify(formatted_result), 200