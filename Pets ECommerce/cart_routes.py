from flask import jsonify, request
from authentication_routes import requires_role, requires_authentication
from formatters import format_cart

def carts_routes(app, carts_repo, jwt_manager):

    @app.route("/cart", methods=['GET'])
    @requires_authentication(jwt_manager)
    def get_cart(decoded):

        user_id = decoded["id"]
        existing_cart = carts_repo.get_cart_by_user(user_id)
        if existing_cart is None:
            return jsonify({"items": [], "total": 0.0}), 200

        formatted_cart = format_cart(existing_cart)

        return jsonify(formatted_cart), 200

    @app.route("/cart", methods=['POST'])
    @requires_authentication(jwt_manager)
    def add_product_to_cart(decoded):

        user_id = decoded["id"]
        data = request.get_json()

        try: 
            if not isinstance(data, dict):
                return jsonify(error="Request body must be a JSON object"), 400

            product_id = data.get("product_id")
            quantity = data.get("quantity")

            if product_id is None:
                return jsonify(error="Product ID is missing"), 400

            if quantity is None:
                return jsonify(error="Product quantity is missing"), 400

            if isinstance(quantity, bool):
                return jsonify(error="Quantity cannot be a boolean"), 400

            if isinstance(product_id, bool):
                return jsonify(error="Product ID cannot be a boolean"), 400

            if not isinstance(quantity, int):
                return jsonify(error="Quantity must be an integer number"), 400

            if not isinstance(product_id, int):
                return jsonify(error="Product ID must be an integer number"), 400

            if quantity <= 0:
                return jsonify(error="Quantity should be greater than zero"), 400

            if product_id <= 0:
                return jsonify(error="Product ID should be greater than zero"), 400

            result = carts_repo.add_product_to_cart(user_id, product_id, quantity)

            formatted_result = format_cart(result)

        except ValueError as error:
            return jsonify(error=str(error)), 400

        return jsonify(formatted_result), 200

    @app.route("/cart/product/<int:product_id>", methods=['PUT'])
    @requires_authentication(jwt_manager)
    def update_product_quantity(decoded, product_id):

        user_id = decoded["id"]
        data = request.get_json()

        try: 
            if not isinstance(data, dict):
                return jsonify(error="Request body must be a JSON object"), 400

            quantity = data.get("quantity")

            if quantity is None:
                return jsonify(error="Product quantity is missing"), 400

            if isinstance(quantity, bool):
                return jsonify(error="Quantity cannot be a boolean"), 400

            if not isinstance(quantity, int):
                return jsonify(error="Quantity must be an integer number"), 400

            if quantity <= 0:
                return jsonify(error="Quantity should be greater than zero"), 400

            result = carts_repo.update_quantity(user_id, product_id, quantity)

            formatted_result = format_cart(result.cart)

        except ValueError as error:
            return jsonify(error=str(error)), 400

        return jsonify(formatted_result), 200

    @app.route("/cart/product/<int:product_id>", methods=['DELETE'])
    @requires_authentication(jwt_manager)
    def remove_product(decoded, product_id):
        user_id = decoded["id"]
        try: 
            carts_repo.remove_product_from_cart(user_id, product_id)
            existing_cart = carts_repo.get_cart_by_user(user_id)
            formatted_result = format_cart(existing_cart)

        except ValueError as error:
            return jsonify(error=str(error)), 404

        return jsonify(formatted_result), 200
