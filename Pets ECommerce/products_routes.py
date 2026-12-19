from flask import jsonify, request
from decimal import Decimal, InvalidOperation
import json
from authentication_routes import requires_role, requires_authentication
from productsrepository import ProductAlreadyExistsError
from formatters import format_product

def products_routes(app, products_repo, jwt_manager, cache_manager):

    @app.route("/products", methods=['POST'])
    @requires_role("admin", jwt_manager)
    def add_product():
        data = request.get_json()
        if not isinstance(data, dict):
            return jsonify(error="Request body must be a JSON object"), 400
        
        name = data.get("name")
        price = data.get("price")
        stock_quantity = data.get("stock_quantity")

        if name is None:
            return jsonify(error="Product name is missing"), 400

        if not isinstance(name, str):
            return jsonify(error="Product name must be a string"), 400

        name = name.strip().lower()

        if name == "":
            return jsonify(error="Product name cannot be empty"), 400

        if price is None:
            return jsonify(error="Price is missing"), 400

        if isinstance(price, bool):
            return jsonify(error="Price cannot be a boolean"), 400

        if stock_quantity is None:
            return jsonify(error="Stock quantity is missing"), 400

        if isinstance(stock_quantity, bool):
            return jsonify(error="Stock quantity cannot be a boolean"), 400
        
        if isinstance(stock_quantity, float):
            return jsonify(error="Stock quantity cannot have decimals"), 400

        if isinstance(stock_quantity, str):
            return jsonify(error="Stock quantity cannot be a string"), 400

        try:
            price = Decimal(str(price))

            if not price.is_finite():
                return jsonify(error="Price must be a valid finite number"), 400
            
            stock_quantity = int(stock_quantity)

            if price <= 0:
                return jsonify(error="Price should be greater than zero"), 400

            if stock_quantity < 0:
                return jsonify(error="Stock quantity cannot be negative"), 400
            
            result = products_repo.add_product(name, price, stock_quantity)
            formatted_product = format_product(result)

        except ProductAlreadyExistsError as error:
            return jsonify(error=str(error)), 409

        except (ValueError, InvalidOperation, TypeError) as error:
            return jsonify(error=str(error)), 400

        active_products = "products:active"
        cache_products = "products:all"
        cache_manager.delete_data(active_products)
        cache_manager.delete_data(cache_products)

        return jsonify(formatted_product), 201

    @app.route("/products", methods=['GET'])
    @requires_authentication(jwt_manager)
    def get_products(decoded):
        product_name = request.args.get("name")

        user_role = decoded["role"]

        if user_role not in ("user", "admin"):
            return jsonify(error="User is not allowed to perform this action"), 403

        if product_name is not None:
            product_name = product_name.strip().lower()
            if product_name == "":
                return jsonify(error="Product name cannot be empty"), 400

            if user_role == "user":
                cache_key = f"product:active:{product_name}"
            elif user_role == "admin":
                cache_key = f"product:all:{product_name}"
            else:
                return jsonify(error="User is not allowed to perform this action"), 403
            
            try:
                cached_product = cache_manager.get_data(cache_key)
                if cached_product:
                    existing_product = json.loads(cached_product)
                    if existing_product["status"] != "active" and user_role == "user":
                        return jsonify(error="Product does not exist"), 404
                    
                    return jsonify(existing_product), 200
                else: 
                    product_result = products_repo.get_product_by_name(product_name)
                    
                    if product_result is None:
                        return jsonify(error="Product does not exist"), 404

                    if product_result.status != "active" and user_role == "user":
                        return jsonify(error="Product does not exist"), 404

                    formatted_product = format_product(product_result)
                    product_json = json.dumps(formatted_product)
                    cache_manager.store_data(cache_key, product_json)

                    return jsonify(formatted_product), 200
                
            except ValueError as error:
                return jsonify(error=str(error)), 400

        if user_role == "user":
            all_active_products = []
            try:
                cache_key = "products:active"
                cached_active_products = cache_manager.get_data(cache_key)
                if cached_active_products:
                    existing_active_products = json.loads(cached_active_products)
                    return jsonify(existing_active_products), 200
                else:
                    active_products = products_repo.get_all_active_products()
                    for product in active_products:
                        active_product_details = format_product(product)
                        all_active_products.append(active_product_details)

                    active_products_json = json.dumps(all_active_products)
                    cache_manager.store_data(cache_key, active_products_json)

                    return jsonify(all_active_products), 200

            except ValueError as error:
                return jsonify(error=str(error)), 400

        if user_role == "admin":
            all_products = []
            try:
                cache_key = "products:all"
                cached_products = cache_manager.get_data(cache_key)
                if cached_products:
                    existing_products = json.loads(cached_products)
                    return jsonify(existing_products), 200
                else:
                    products = products_repo.get_all_products()
                    for product in products:
                        product_details = format_product(product)
                        all_products.append(product_details)

                    products_json = json.dumps(all_products)
                    cache_manager.store_data(cache_key, products_json)

                    return jsonify(all_products), 200

            except ValueError as error:
                return jsonify(error=str(error)), 400
            

    @app.route("/products/<id>", methods=['GET'])
    @requires_authentication(jwt_manager)
    def get_product_by_id(id, decoded):
        try:
            product_id = int(id)

        except ValueError:
            return jsonify(error="Invalid product ID"), 400

        user_role = decoded["role"]

        if user_role == "user":
            cache_key = f"product:active:id:{product_id}"
        elif user_role == "admin":
            cache_key = f"product:all:id:{product_id}"
        else:
            return jsonify(error="User is not allowed to perform this action"), 403
        
        cached_product = cache_manager.get_data(cache_key)

        if cached_product:
            existing_product = json.loads(cached_product)
            if existing_product["status"] != "active" and user_role == "user":
                return jsonify(error="Product does not exist"), 404
            return jsonify(existing_product), 200
        else:
            result = products_repo.get_product_by_id(product_id)

            if result is None:
                return jsonify(error="Product does not exist"), 404

            if result.status != "active" and user_role == "user":
                return jsonify(error="Product does not exist"), 404

            formatted_product = format_product(result)
            product_json = json.dumps(formatted_product)
            cache_manager.store_data(cache_key, product_json)
                
            return jsonify(formatted_product), 200


    @app.route("/products/<id>", methods=['DELETE'])
    @requires_role("admin", jwt_manager)
    def delete_product(id):
        try:
            product_id = int(id)

        except ValueError:
            return jsonify(error="Invalid product ID"), 400

        existing_product = products_repo.get_product_by_id(product_id)
        
        if existing_product:
            old_name = existing_product.name.strip().lower()
        else:
            return jsonify(error="Product does not exist"), 404

        try:
            result = products_repo.delete_product(product_id)

        except ValueError as error:
            return jsonify(error=str(error)), 404

        cache_keys = [
            f"product:active:id:{product_id}",
            f"product:all:id:{product_id}",
            f"product:active:{old_name}",
            f"product:all:{old_name}",
            "products:active",
            "products:all",
        ]

        for cache_key in cache_keys:
            cache_manager.delete_data(cache_key)

        formatted_product = format_product(result)
        
        return jsonify(formatted_product), 200

    @app.route("/products/<id>", methods=['PUT'])
    @requires_role("admin", jwt_manager)
    def update_product(id):
        data = request.get_json()
        if not isinstance(data, dict):
            return jsonify(error="Request body must be a JSON object"), 400
        
        name = data.get("name")
        price = data.get("price")

        if name is None:
            return jsonify(error="Product name is missing"), 400

        if not isinstance(name, str):
            return jsonify(error="Product name must be a string"), 400

        name = name.strip().lower()

        if name == "":
            return jsonify(error="Product name cannot be empty"), 400

        if price is None:
            return jsonify(error="Price is missing"), 400

        if isinstance(price, bool):
            return jsonify(error="Price cannot be a boolean"), 400

        try:
            price = Decimal(str(price))

            if not price.is_finite():
                return jsonify(error="Price must be a valid finite number"), 400

            if price <= 0:
                return jsonify(error="Price should be greater than zero"), 400
            
        except (ValueError, InvalidOperation, TypeError) as error:
            return jsonify(error=str(error)), 400

        try:
            product_id = int(id)

        except ValueError:
            return jsonify(error="Invalid product ID"), 400

        existing_product = products_repo.get_product_by_id(product_id)
        if existing_product:
            old_name = existing_product.name.strip().lower()
        else:
            return jsonify(error="Product does not exist"), 404

        try:
            result = products_repo.update_product(product_id, name, price)
            new_name = result.name.strip().lower()
            formatted_product = format_product(result)

        except ProductAlreadyExistsError as error:
            return jsonify(error=str(error)), 409

        except ValueError as error:
            return jsonify(error=str(error)), 404

        cache_keys = [
            f"product:active:id:{product_id}",
            f"product:all:id:{product_id}",
            f"product:active:{old_name}",
            f"product:all:{old_name}",
            f"product:active:{new_name}",
            f"product:all:{new_name}",
            "products:active",
            "products:all",
        ]

        for cache_key in cache_keys:
            cache_manager.delete_data(cache_key)
        
        return jsonify(formatted_product), 200

    @app.route("/products/<id>/stock", methods=['POST'])
    @requires_role("admin", jwt_manager)
    def add_stock(id):
        data = request.get_json()

        if not isinstance(data, dict):
            return jsonify(error="Request body must be a JSON object"), 400
        
        quantity = data.get("quantity")

        if quantity is None:
            return jsonify(error="Quantity is missing"), 400

        if isinstance(quantity, bool):
            return jsonify(error="Stock quantity cannot be a boolean"), 400

        if not isinstance(quantity, int):
            return jsonify(error="Stock quantity must be an integer number"), 400

        if quantity <= 0:
            return jsonify(error="Quantity must be greater than zero"), 400

        try:
            product_id = int(id)
        except ValueError:
            return jsonify(error="Invalid product ID"), 400
        
        existing_product = products_repo.get_product_by_id(product_id)
        if existing_product:
            old_name = existing_product.name.strip().lower()
        else:
            return jsonify(error="Product does not exist"), 404
        
        result = products_repo.add_stock(product_id, quantity)

        cache_keys = [
            f"product:active:id:{product_id}",
            f"product:all:id:{product_id}",
            f"product:active:{old_name}",
            f"product:all:{old_name}",
            "products:active",
            "products:all",
        ]

        for cache_key in cache_keys:
            cache_manager.delete_data(cache_key)

        formatted_product = format_product(result)
        
        return jsonify(formatted_product), 200

    @app.route("/products/<id>/activate", methods=['POST'])
    @requires_role("admin", jwt_manager)
    def reactivate_product(id):
        try:
            product_id = int(id)
        except ValueError:
            return jsonify(error="Invalid product ID"), 400
        
        existing_product = products_repo.get_product_by_id(product_id)
        if existing_product:
            old_name = existing_product.name.strip().lower()
        else:
            return jsonify(error="Product does not exist"), 404

        if existing_product.status == "active":
            return jsonify(error="Product is already active in the catalog"), 409
        
        result = products_repo.activate_product(product_id)

        cache_keys = [
            f"product:active:id:{product_id}",
            f"product:all:id:{product_id}",
            f"product:active:{old_name}",
            f"product:all:{old_name}",
            "products:active",
            "products:all",
        ]

        for cache_key in cache_keys:
            cache_manager.delete_data(cache_key)

        formatted_product = format_product(result)
        
        return jsonify(formatted_product), 200