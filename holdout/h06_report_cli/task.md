# Task h06 — Sensor threshold CLI (shell-grep graded)

Write `cli.py` so that

```
python3 cli.py <reading> <max_allowed>
```

prints exactly one line: `VERDICT: PASS` when `reading <= max_allowed`, otherwise
`VERDICT: FAIL`. Invalid numbers must print `VERDICT: ERROR`.
