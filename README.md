# Payment endpoint

The payment part of an online shop: a PostgreSQL schema for payments and an HTTP endpoint that pays for a
user's cart with their saved card. Python 3.12, Flask, SQLAlchemy 2, PostgreSQL 16.

Requires Docker with Compose.

## Run it

```bash
docker compose up --build -d
```

This starts PostgreSQL and the API on http://localhost:8080. The API applies the migrations and loads the
sample data when it starts: Alice, her saved Visa and her active cart worth 70.00 USD.

Pay for Alice's cart (the API needs a few seconds after `up` before it accepts requests):

```bash
curl -i -X POST http://localhost:8080/v1/carts/c1c1c1c1-c1c1-c1c1-c1c1-c1c1c1c1c1c1/payments \
  -H 'X-User-Id: 11111111-1111-1111-1111-111111111111'
```

The first call returns `201` with the payment. A second call returns `409`, because the cart is paid.

Stop everything and delete the database:

```bash
docker compose down -v
```

## Run the tests

```bash
docker compose run --rm --build tests
```

The tests use their own database, created and dropped by each run.

## Payments schema

The `payments` table is added by the migration `migrations/versions/0002_create_payments.py`, which Alembic
generated from the model in `src/models/payments.py`. Each row is one attempt to pay for a cart.

```sql
CREATE TABLE payments (
    id                  UUID           NOT NULL DEFAULT gen_random_uuid() PRIMARY KEY,
    cart_id             UUID           NOT NULL REFERENCES carts (id),
    payment_method_id   UUID           NOT NULL REFERENCES user_payment_methods (id),  -- the card charged
    amount              NUMERIC(12, 2) NOT NULL CHECK (amount > 0),                    -- the total at the time
    currency            CHAR(3)        NOT NULL,
    status              VARCHAR(9)     NOT NULL DEFAULT 'pending'
                                       CONSTRAINT paymentstatus CHECK (status IN ('pending', 'succeeded', 'failed')),
    provider_payment_id VARCHAR        UNIQUE,  -- the provider's reference of the charge
    failure_reason      VARCHAR,                -- why it failed, e.g. 'card_declined'
    updated_at          TIMESTAMPTZ    NOT NULL DEFAULT now(),
    created_at          TIMESTAMPTZ    NOT NULL DEFAULT now(),

    -- A failed payment always says why, and only a failed one has a reason
    CONSTRAINT payments_failure_reason_only_when_failed
        CHECK ((status = 'failed') = (failure_reason IS NOT NULL))
);

CREATE INDEX ix_payments_cart_id ON payments (cart_id);

-- At most one pending or succeeded payment per cart, so a cart is never charged twice.
-- Failed attempts are not counted: the user can retry after a decline.
CREATE UNIQUE INDEX uq_payments_cart_id_not_failed ON payments (cart_id)
    WHERE status IN ('pending', 'succeeded');
```

## Assumptions

- An API gateway authenticates the user and passes their id in the `X-User-Id` header.
- A cart has one currency.
- The card is charged once at checkout. Stock and orders are out of scope.
- The payment provider is a mock: card tokens starting with `tok_decline` are declined, tokens starting with
  `tok_error` act as if the provider is down, and any other token is charged.
