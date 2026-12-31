# Task h02 — Warehouse inventory valuation

From the stock list below, write `answer.json`:

```json
{"lines": [{"sku": "...", "qty": 0, "value_usd": 0.0}, ...], "total_usd": 0.0}
```

Stock list (sku, qty, unit price USD):
- TX-100 · 24 · 13.00
- TX-220 · 8 · 15.50
- RB-045 · 15 · 3.05

`value_usd` = qty × unit price; `total_usd` is the sum of line values.
