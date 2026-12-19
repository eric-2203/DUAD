from flask import jsonify, request, Response
from functools import wraps

def requires_authentication(jwt_manager):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            token = request.headers.get('Authorization')
            if token is None:
                return jsonify(error="Authorization token is missing"), 401

            token = token.replace("Bearer ", "")
            decoded = jwt_manager.decode(token)
            if decoded is None:
                return jsonify(error="Invalid authorization token"), 401

            return function(*args, decoded=decoded, **kwargs)
        
        return wrapper
    
    return decorator

def requires_role(role, jwt_manager):
    def decorator(function):
        @wraps(function)
        @requires_authentication(jwt_manager)
        def wrapper(decoded, *args, **kwargs):

            user_role = decoded["role"]

            if user_role == role:
                return function(*args, **kwargs)

            return jsonify(error="User is not allowed to perform this action"), 403
        
        return wrapper
    
    return decorator

def authentication_routes(app, users_repo, jwt_manager):
    @app.route("/register", methods=['POST'])
    def register_user():
        try:
            data = request.get_json()
            if not isinstance(data, dict):
                return jsonify(error="Request body must be a JSON object"), 400
            
            username = data.get("username")
            password = data.get("password")

            if not isinstance(username, str):
                return jsonify(error="Username must be a string"), 400

            if not isinstance(password, str):
                return jsonify(error="Password must be a string"), 400

            if password.strip() == "":
                return jsonify(error="Password cannot be empty or just spaces"), 400

            username = username.strip().lower()

            if not username:
                return jsonify(error="Username is missing"), 400

            result = users_repo.add_user(username, password)

            user_dict = result.to_dict()

        except ValueError as error:
            return jsonify(error=str(error)), 400
        return jsonify(user_dict), 201

    @app.route("/login", methods=['POST'])
    def login():
        try:
            data = request.get_json()
            if not isinstance(data, dict):
                return jsonify(error="Request body must be a JSON object"), 400
            
            username = data.get("username")
            password = data.get("password")

            if not isinstance(username, str):
                return jsonify(error="Username must be a string"), 400

            if not isinstance(password, str):
                return jsonify(error="Password must be a string"), 400

            if password.strip() == "":
                return jsonify(error="Password cannot be empty or just spaces"), 400

            username = username.strip().lower()

            if not username:
                return jsonify(error="Username is missing"), 400

            result = users_repo.check_credentials(username, password)

            if result is None:
                return jsonify(error="Invalid credentials"), 401

            payload = {
                "id": result.id,
                "role": result.role
            }

            token = jwt_manager.encode(payload)

            if token is None:
                return jsonify(error="System was not able to generate a token"), 500

        except ValueError as error:
            return jsonify(error=str(error)), 400
        return jsonify(token=token), 200

    @app.route('/me', methods=['GET'])
    @requires_authentication(jwt_manager)
    def me(decoded):
        try:
            user_id = decoded["id"]

            user = users_repo.get_user_by_id(user_id)
            if user is None:
                return jsonify(error="User does not exist"), 404

            return jsonify(id=user_id, username=user.username, role=user.role)

        except Exception as e:
            return Response(status=500)

    @app.route("/test-admin")
    @requires_role("admin", jwt_manager)
    def test_admin():
        return jsonify(message="You are an admin")