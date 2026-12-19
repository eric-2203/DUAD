# Technical Decisions

This document records the main implementation choices in the Pets ECommerce API and why they were made.

## ORM and relational model

All application data access is implemented through SQLAlchemy ORM models and repositories. This keeps database reads and writes in Python and defines the schema in one place. On startup, `Base.metadata.create_all(engine)` creates any missing tables from `models.py`.

The model separates users, products, invoices, invoice lines, carts, and cart lines. `CartDetails` is an association table because carts and products have a many-to-many relationship. A unique constraint on `(cart_id, product_id)` prevents duplicate product lines in a cart, and the unique `Cart.user_id` enforces at most one cart per user.

Invoice lines store a snapshot of product name and unit price. This preserves what was purchased if the catalog entry changes later. Products are deactivated instead of physically deleted so the catalog can retain references needed by old invoices.

## Money and checkout

Prices and invoice totals use `Decimal`/SQL `NUMERIC` rather than binary floating-point arithmetic, which avoids common rounding inaccuracies in money calculations. The API converts money to JSON numbers when formatting responses.

Checkout computes the total from the cart on the server; it does not trust a client-provided total. It creates the invoice and invoice lines, decreases stock, clears the cart, and commits these changes together. A failure rolls the database transaction back so the purchase is not partially applied.

Payment is simulated for this assignment: the method is fixed to SINPE and the submitted amount is compared with the server-calculated total. There is no connection to a real payment service, so this status is not proof of an external transfer.

## Product cache

The product catalog is a good cache candidate because many requests read the same product data while writes should be less frequent. Redis caches product lookups by name and ID, plus active-product and full-catalog lists. Separate active and full keys keep user responses from exposing inactive products while allowing admins to inspect them.

Cart responses are not cached because they are user-specific and may change on every cart operation. Invoice responses are also left uncached to avoid stale purchase and return information.

Catalog-changing operations invalidate affected product keys and list keys. Checkout and invoice return also invalidate product cache entries because both change stock. The current implementation does not assign a TTL: explicit invalidation is the chosen freshness mechanism for the current scope. A TTL could be added as a fallback against stale data if invalidation is missed, at the cost of serving stale data until expiry and refreshing entries more often. If added, its duration should be chosen and documented based on the expected catalog update frequency.

## Authorization and invoice history

JWTs carry a user ID and role. Users can manage their own carts and see their own invoices; admins have catalog and administrative invoice access. A user cannot request another user's invoice by changing an ID in the URL.

Invoices are not edited or deleted through the API. The supported return operation marks the invoice as returned and restores its sold quantities to stock. Preventing repeated returns avoids restoring stock more than once and preserves the original purchase record.

## Tests

Route tests use fake repositories and managers so they can check request validation, authorization, response status codes, and returned JSON without requiring a live database or Redis service. These tests complement, but do not replace, integration tests for SQLAlchemy transactions and the full checkout/return workflow.
