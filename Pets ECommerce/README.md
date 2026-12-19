# Pets ECommerce API

A Flask REST API for a small pet-products store. It uses SQLAlchemy with PostgreSQL for persistence, Redis for product-catalog caching, and RSA-signed JWTs to protect endpoints by user role.

## Features

- User registration and login with JWT authentication.
- `admin` and `user` roles with role-based endpoint access.
- Product catalog management, stock updates, and soft deactivation/reactivation.
- Per-user shopping carts with one line per product.
- Checkout that creates an invoice, reduces inventory, and empties the cart in one database transaction.
- Invoice lookup and full-invoice returns that restore product stock.
- Redis caching for product lookups and lists, with invalidation when catalog data changes.
- API route tests using fake repositories and JWT/cache managers.

Payments are simulated for this project. Checkout records `SINPE` and approves the purchase only when the submitted amount matches the calculated cart total. No real payment provider is contacted.

## Technology

- Python 3.12+
- Flask
- SQLAlchemy
- PostgreSQL
- Redis
- PyJWT with RSA keys
- pytest

Install the Python packages in your virtual environment:

```powershell
python -m pip install Flask SQLAlchemy psycopg2-binary redis PyJWT cryptography pytest
```

## Project setup

1. Create and activate a Python virtual environment.
2. Install and start PostgreSQL. Ensure the PostgreSQL service is running, then create an empty database for this project (the current local database name is `pets_ecommerce`).
3. Configure the SQLAlchemy connection in `database.py` for your local PostgreSQL instance. Keep usernames and passwords out of committed files.
4. Install/start Redis or use a Redis service you can access. Configure its host, port, and password in `main.py`. Do not commit real credentials; environment variables or a local, ignored configuration file are safer.
5. Provide an RSA private/public key pair at `keys/private_key.pem` and `keys/public_key.pem`. Keep the private key secret and out of source control.
6. Start the application from the project root:

```powershell
python main.py
```

The application creates tables from the SQLAlchemy models at startup and listens at `http://localhost:5000`. The PostgreSQL database itself must already exist and be reachable. The app also seeds an initial administrator if no administrator exists. Change the development credentials in `create_initial_admin()` before using the application beyond local development.

The `create_app(...)` factory accepts repositories and managers as arguments. The tests use this factory with fakes, so they do not need a live PostgreSQL or Redis connection.

## Authentication

Register with `POST /register`, then log in with `POST /login` to receive a JWT. Include the token on protected requests:

```http
Authorization: Bearer <token>
```

The token payload contains the user's `id` and `role`. New accounts receive the `user` role; product and administrative invoice operations require `admin`.

## API endpoints

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/liveness` | Public | Basic service health response. |
| `POST` | `/register` | Public | Create a user. JSON: `username`, `password`. |
| `POST` | `/login` | Public | Validate credentials and return a JWT. JSON: `username`, `password`. |
| `GET` | `/me` | Authenticated | Return the current user's identity and role. |
| `GET` | `/test-admin` | Admin | Role-protected admin check endpoint. |
| `GET` | `/products` | Authenticated | List products; users see active products, admins see all. Optional query: `?name=<product-name>`. |
| `GET` | `/products/<id>` | Authenticated | Get a product by ID; users see active products, admins can also see inactive products. |
| `POST` | `/products` | Admin | Create a product. JSON: `name`, `price`, `stock_quantity`. |
| `PUT` | `/products/<id>` | Admin | Update product name and price. JSON: `name`, `price`. |
| `DELETE` | `/products/<id>` | Admin | Deactivate a product (soft delete). |
| `POST` | `/products/<id>/stock` | Admin | Add stock. JSON: `quantity`. |
| `POST` | `/products/<id>/activate` | Admin | Reactivate a product. |
| `GET` | `/cart` | Authenticated | Get the current user's cart and calculated total. |
| `POST` | `/cart` | Authenticated | Add a product or increase its cart quantity. JSON: `product_id`, `quantity`. |
| `PUT` | `/cart/product/<product_id>` | Authenticated | Set the quantity of a product already in the user's cart. JSON: `quantity`. |
| `DELETE` | `/cart/product/<product_id>` | Authenticated | Remove a product line from the user's cart. |
| `POST` | `/sales/checkout` | Authenticated | Check out the current user's cart. JSON: `billing_address`, `payment_amount`. |
| `GET` | `/invoices` | Authenticated | Admins receive all invoices; users receive their own. |
| `GET` | `/invoices/user/<user_id>` | Admin | List invoices for a specified user. |
| `GET` | `/invoices/<invoice_id>` | Authenticated | Admins can view any invoice; users can view only their own. |
| `POST` | `/invoices/<invoice_id>/return` | Admin | Return an approved invoice and restore its products to stock. |

Request validation errors generally return `400`, missing resources return `404`, authentication failures return `401`, and insufficient permissions return `403`. Duplicate products return `409`.

## Database design and technical decisions

The schema is defined in `models.py` with SQLAlchemy ORM models. See [Database Design](docs/database_design.md) and the standalone [ER diagram](docs/database_design.svg) for the entity relationships and normalization notes. The rationale for ORM use, money handling, authorization, cache selection/invalidation, the no-TTL decision, and invoice returns is in [Technical Decisions](docs/technical_decisions.md).

The schema includes users, products, invoices, invoice details, carts, and cart details. A user can have at most one cart, and each product can appear only once in a cart. Invoice details retain the product name and unit price from the time of purchase so later product edits do not change invoice history. Product removal is represented by an inactive status rather than deleting historical product records.

## Cache behavior

Redis is used for product-by-name and product-by-ID responses, plus the active and full product lists. Product creation, updates, stock changes, activation/deactivation, checkout, and invoice returns invalidate the affected product entries and list keys. Cart and invoice responses are not cached because they are user-specific or change frequently.

The current product-cache writes do not set a TTL; entries rely on explicit invalidation. The technical-decision document explains this choice and when a TTL might be useful.

## Tests

Run the test suite from the project root:

```powershell
python run_tests.py
```

The script runs pytest and prints a concise result. It also writes a JUnit XML report to `test-results/junit.xml`. To run pytest directly:

```powershell
python -m pytest -q tests
```

The current tests exercise API routes with fake repositories and managers. They cover representative success and validation/error cases without changing a real database. They do not replace integration tests for PostgreSQL persistence or the full checkout/refund transaction.

## Current project boundaries

- Payments are simulated; there is no real SINPE integration.
- The project provides invoice lookup and returns, but does not edit or delete issued invoices. This preserves the purchase record and supports stock restoration through the return operation.
- Configure database, Redis, and signing-key material locally; never publish passwords, private keys, or live tokens.
