# Database Design

This document presents the entity-relationship diagram for the Pets ECommerce API and explains the relationships, constraints, and normalization choices represented in its SQLAlchemy models. It serves as the project's database schema reference.

## Entity-Relationship Diagram

![Pets ECommerce entity-relationship diagram](database_design.svg)

The SVG above is the ready-to-view diagram. The Mermaid source below can be rendered by compatible Markdown viewers.

```mermaid
erDiagram
    USERS ||--o{ INVOICES : places
    USERS ||--o| CART : owns
    INVOICES ||--o{ INVOICE_DETAILS : contains
    PRODUCTS ||--o{ INVOICE_DETAILS : appears_in
    CART ||--o{ CART_DETAILS : contains
    PRODUCTS ||--o{ CART_DETAILS : added_to

    USERS {
        int id PK
        string username UK
        string password "stored as a password hash"
        string role
    }

    PRODUCTS {
        int id PK
        string name UK
        decimal price
        date date_received
        int stock_quantity
        string status
    }

    INVOICES {
        int id PK
        int user_id FK
        date date_created
        decimal total
        string billing_address
        string payment_method
        enum payment_status
        enum invoice_status
    }

    INVOICE_DETAILS {
        int id PK
        int invoice_id FK
        int product_id FK
        string product_name
        int sold_quantity
        decimal unit_price
    }

    CART {
        int id PK
        int user_id FK_UK
    }

    CART_DETAILS {
        int id PK
        int cart_id FK
        int product_id FK
        int quantity
    }
```

`PK` means primary key, `FK` means foreign key, and `UK` means unique constraint. `FK_UK` indicates that `user_id` is both a foreign key and unique, so a user can have at most one cart. In `CART_DETAILS`, the combination `(cart_id, product_id)` is unique.

## Normalization Notes

- Each table represents one kind of entity, and its columns hold individual values.
- `INVOICE_DETAILS` and `CART_DETAILS` are association tables. They represent the many-to-many relationships between invoices and products, and between carts and products.
- `INVOICE_DETAILS.product_name` and `unit_price` intentionally preserve the name and price as they were at the time of purchase. They are snapshots, so later product edits do not rewrite invoice history.
- `INVOICES.total` stores the invoice total for convenient retrieval. Checkout calculates it from the invoice lines and saves the invoice and its details in one transaction, keeping the stored total consistent with the purchase.



