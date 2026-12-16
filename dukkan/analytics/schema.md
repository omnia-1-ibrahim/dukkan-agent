# Dukkan store database (SQLite) — what the analytics agent may query

General rules:
- Dates are TEXT in the form YYYY-MM-DD. Compare them with date(), e.g. date(placed_date) >= date('2026-11-01').
- Money is in Egyptian pounds (EGP), stored as whole numbers.
- Order data runs from 2026-09-02 to 2026-11-28. Relative dates such as date('now') may fall after the data ends;
  for "last month" or "November", use explicit dates (e.g. between '2026-11-01' and '2026-11-30') and say which dates you used.
- Use only the tables and columns below.

## orders — one row per order
- `order_id` TEXT: primary key, e.g. DK-10482
- `status` TEXT: one of cancelled, delivered, processing, shipped, out_for_delivery, delayed
- `placed_date` TEXT: date the order was placed (YYYY-MM-DD)
- `expected_delivery` TEXT: promised delivery date (YYYY-MM-DD)
- `last_update` TEXT: date of the last status change (YYYY-MM-DD)
- `total_egp` INTEGER: order total in EGP
- `city` TEXT: delivery city, e.g. Cairo, Mansoura

## order_items — one row per product in an order
- `order_id` TEXT: links to orders.order_id
- `product_id` TEXT: links to products.product_id
- `quantity` INTEGER: units ordered
- `price_egp` INTEGER: price per unit in EGP

## products — one row per product
- `product_id` TEXT: primary key
- `name` TEXT: product name
- `category` TEXT: one of Shoes, Clothing, Bags, Mobiles, Electronics, Home
- `price_egp` INTEGER: list price in EGP

## deliveries — one row per shipped order
- `order_id` TEXT: links to orders.order_id
- `courier` TEXT: one of Sahm Delivery, Bosta-like Co., NileExpress
- `city` TEXT: delivery city
- `shipped_date` TEXT: date handed to the courier (YYYY-MM-DD)
- `delivered_date` TEXT: date delivered (YYYY-MM-DD); may be empty if not delivered yet
- `late` INTEGER: 1 if the delivery was late, 0 if on time

## returns — one row per return request
- `return_id` TEXT: primary key, e.g. R-0001
- `order_id` TEXT: links to orders.order_id
- `reason` TEXT: one of 'not as described', 'damaged on arrival', 'wrong size', 'changed my mind', 'late delivery'
- `status` TEXT: one of rejected, pending_approval, approved
- `created_date` TEXT: date the return was requested (YYYY-MM-DD)