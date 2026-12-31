# Task 08 — Leak check CLI

Write `cli.py` so that

```
python3 cli.py <leak_kpa> <limit_kpa>
```

prints exactly one line: `STATUS: OK` when `leak_kpa <= limit_kpa`, otherwise
`STATUS: REJECT`. Invalid numbers must print `STATUS: ERROR`.
