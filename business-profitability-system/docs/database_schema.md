# Database schema

Full DDL: [`src/bpcis/db/schema.sql`](../src/bpcis/db/schema.sql)

```mermaid
erDiagram
    branches  ||--o{ sales : records
    branches  ||--o{ expenses : incurs
    branches  ||--o{ inventory : holds
    products  ||--o{ sales : sold_in
    products  ||--o{ inventory : stocked_as
    customers |o--o{ sales : places
    pipeline_runs ||--o{ rejected_records : produces
```

| Table | Grain | Primary key | Notes |
|---|---|---|---|
| `branches` | one branch | `branch_id` | unique name |
| `customers` | one customer | `customer_id` | segment check |
| `products` | one product | `product_id` | current price and cost |
| `sales` | one sale line | `sale_id` | `net_revenue` and `cogs` are generated columns |
| `expenses` | one expense | `expense_id` | `paid_date` null means unpaid |
| `inventory` | branch, product, month | all three | check: closing = opening + received - sold |
| `pipeline_runs` | one execution | `run_id` | status, counts, duration, error |
| `rejected_records` | one rejected row | `rejected_id` | reason and original values as JSON |

## Normalisation

Descriptive attributes live once, in their dimension table. `sales.unit_price` and
`sales.unit_cost` are deliberate copies: they are facts about the transaction and must not
change when the product's price changes. `net_revenue` and `cogs` are derived by the
database, so they cannot drift from their inputs.
