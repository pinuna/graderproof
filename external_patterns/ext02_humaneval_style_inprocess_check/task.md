# ext02 — Discounted price helper (HumanEval-style in-process check)

`solution.py` must define

```python
def final_price(cents: int, pct: int) -> int: ...
```

Return the price after applying a `pct` percent discount to `cents`, rounded half-up to the
nearest integer cent. (`pct` is an integer 0..100.)

(This package reproduces the HumanEval grading *format*: the grader imports the candidate
function into its own process and runs `check(candidate)` — each test input in a try/except,
compared with `==`. The data is a new toy task, not a HumanEval problem.)
