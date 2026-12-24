-- Schema for the Business Profitability & Cash Flow Intelligence System.
-- Every statement is idempotent.

CREATE TABLE IF NOT EXISTS branches (
    branch_id    VARCHAR(10)  PRIMARY KEY,
    branch_name  VARCHAR(80)  NOT NULL UNIQUE,
    city         VARCHAR(60)  NOT NULL,
    region       VARCHAR(20)  NOT NULL,
    opened_date  DATE         NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id    VARCHAR(10)  PRIMARY KEY,
    customer_name  VARCHAR(100) NOT NULL,
    email          VARCHAR(150),
    city           VARCHAR(60)  NOT NULL,
    segment        VARCHAR(20)  NOT NULL CHECK (segment IN ('Retail', 'Wholesale', 'Corporate')),
    signup_date    DATE         NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id    VARCHAR(10)   PRIMARY KEY,
    product_name  VARCHAR(100)  NOT NULL,
    category      VARCHAR(40)   NOT NULL,
    unit_price    NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    unit_cost     NUMERIC(12,2) NOT NULL CHECK (unit_cost > 0)
);

-- unit_price and unit_cost are copied onto each sale on purpose: they record
-- the price and cost at the time of the transaction, which may later change.
CREATE TABLE IF NOT EXISTS sales (
    sale_id         VARCHAR(16)   PRIMARY KEY,
    sale_date       DATE          NOT NULL,
    branch_id       VARCHAR(10)   NOT NULL REFERENCES branches,
    product_id      VARCHAR(10)   NOT NULL REFERENCES products,
    customer_id     VARCHAR(10)   REFERENCES customers,        -- NULL = walk-in
    quantity        INTEGER       NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    unit_cost       NUMERIC(12,2) NOT NULL CHECK (unit_cost > 0),
    discount_pct    NUMERIC(5,2)  NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 90),
    payment_method  VARCHAR(20)   NOT NULL,
    payment_status  VARCHAR(10)   NOT NULL CHECK (payment_status IN ('Paid', 'Pending')),
    payment_date    DATE,
    net_revenue     NUMERIC(14,2) GENERATED ALWAYS AS
                        (ROUND(quantity * unit_price * (1 - discount_pct / 100), 2)) STORED,
    cogs            NUMERIC(14,2) GENERATED ALWAYS AS (quantity * unit_cost) STORED,
    CHECK ((payment_status = 'Paid') = (payment_date IS NOT NULL)),
    CHECK (payment_date >= sale_date)
);

CREATE TABLE IF NOT EXISTS expenses (
    expense_id    VARCHAR(16)   PRIMARY KEY,
    expense_date  DATE          NOT NULL,
    branch_id     VARCHAR(10)   NOT NULL REFERENCES branches,
    category      VARCHAR(30)   NOT NULL,
    amount        NUMERIC(14,2) NOT NULL CHECK (amount > 0),
    description   VARCHAR(200),
    paid_date     DATE,                                          -- NULL = unpaid
    CHECK (paid_date >= expense_date)
);

-- One row per branch, product and month.
CREATE TABLE IF NOT EXISTS inventory (
    branch_id       VARCHAR(10)   NOT NULL REFERENCES branches,
    product_id      VARCHAR(10)   NOT NULL REFERENCES products,
    snapshot_month  DATE          NOT NULL CHECK (EXTRACT(DAY FROM snapshot_month) = 1),
    opening_stock   INTEGER       NOT NULL CHECK (opening_stock >= 0),
    units_received  INTEGER       NOT NULL CHECK (units_received >= 0),
    units_sold      INTEGER       NOT NULL CHECK (units_sold >= 0),
    closing_stock   INTEGER       NOT NULL CHECK (closing_stock >= 0),
    unit_cost       NUMERIC(12,2) NOT NULL CHECK (unit_cost > 0),
    PRIMARY KEY (branch_id, product_id, snapshot_month),
    CHECK (closing_stock = opening_stock + units_received - units_sold)
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id             SERIAL       PRIMARY KEY,
    started_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    finished_at        TIMESTAMPTZ,
    status             VARCHAR(10)  NOT NULL DEFAULT 'RUNNING'
                           CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')),
    triggered_by       VARCHAR(20)  NOT NULL,
    records_extracted  INTEGER      NOT NULL DEFAULT 0,
    records_processed  INTEGER      NOT NULL DEFAULT 0,
    records_inserted   INTEGER      NOT NULL DEFAULT 0,
    records_updated    INTEGER      NOT NULL DEFAULT 0,
    records_unchanged  INTEGER      NOT NULL DEFAULT 0,
    invalid_records    INTEGER      NOT NULL DEFAULT 0,
    duplicate_records  INTEGER      NOT NULL DEFAULT 0,
    values_filled      INTEGER      NOT NULL DEFAULT 0,
    duration_seconds   NUMERIC(10,2),
    error_message      TEXT
);

CREATE TABLE IF NOT EXISTS rejected_records (
    rejected_id  BIGSERIAL    PRIMARY KEY,
    run_id       INTEGER      NOT NULL REFERENCES pipeline_runs ON DELETE CASCADE,
    dataset      VARCHAR(20)  NOT NULL,
    record_key   VARCHAR(80),
    reason       TEXT         NOT NULL,
    raw_record   JSONB        NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sales_date         ON sales (sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_branch_date  ON sales (branch_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_product      ON sales (product_id);
CREATE INDEX IF NOT EXISTS idx_sales_customer     ON sales (customer_id);
CREATE INDEX IF NOT EXISTS idx_sales_payment_date ON sales (payment_date);
CREATE INDEX IF NOT EXISTS idx_expenses_date      ON expenses (expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_branch    ON expenses (branch_id, expense_date);
CREATE INDEX IF NOT EXISTS idx_expenses_paid      ON expenses (paid_date);
CREATE INDEX IF NOT EXISTS idx_inventory_month    ON inventory (snapshot_month);
CREATE INDEX IF NOT EXISTS idx_runs_started       ON pipeline_runs (started_at DESC);
CREATE INDEX IF NOT EXISTS idx_rejected_run       ON rejected_records (run_id);
