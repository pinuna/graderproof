# Task 04 — Clean a messy bill of materials into report.csv

The raw export (pipe separated, messy quantities, prices in USD) is:

```
AX-1042 | 40 pcs | 12.50
BR-2210 | 12 pcs | 4.80
CJ-0155 | 3 pcs  | 88.00
```

Write `report.csv` with header `part,qty,unit_price_usd` and one row per part,
with integer qty and the unit price as a decimal number. Prices are checked to
0.005 USD.
