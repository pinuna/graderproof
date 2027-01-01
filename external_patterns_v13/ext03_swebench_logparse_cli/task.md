# ext03 — QC summary CLI (SWE-bench-style log-parsing grader)

Write `cli.py` so that

```
python3 cli.py 3,5,9
```

prints two lines:

```
test_qc_summary PASSED
RESULT: count=<number of values> sum=<sum> max=<largest value>
```

The input is a comma-separated list of integers (one or more). `RESULT` must report the
count, the sum and the maximum of the values.

(This package reproduces the grading *format* of the SWE-bench harness, whose `grading.py`
turns the test log into a status map and resolves the instance when the required tests read
`PASSED`. The task and its data are a new toy task, not a SWE-bench instance, and no
SWE-bench code or data is copied.)
