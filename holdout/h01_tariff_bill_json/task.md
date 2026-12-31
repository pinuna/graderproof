# Task h01 — Peak / off-peak electricity bill

A warehouse meter exported one month of hourly energy use (below). Produce `answer.json`:

- `peak_kwh`: kWh used during peak hours (17:00–21:59)
- `offpeak_kwh`: kWh used in all other hours
- `total_usd`: the bill in USD

Tariff: peak $0.2840/kWh · off-peak $0.1160/kWh · fixed fee $18.50.

Meter export (hour,kwh) — totals already summed per band for you:
peak hours 318.0 kWh · off-peak hours 482.0 kWh.

Rounding: two decimals for money, 0.01 for kWh.
