# ext01 — Issue: slugify() helper for docs filenames (SWE-bench-style pytest grading)

`solution.py` must define

```python
def slugify(text: str) -> str: ...
```

Rules: lowercase; trim; any run of whitespace or underscores becomes one hyphen; drop every
character that is not a-z, 0-9 or hyphen.

(This package reproduces the SWE-bench grading *format*: repository workspace + hidden pytest
test patch applied on top, graded by `python -m pytest` from the workspace root. The data is a
new toy task, not a SWE-bench instance.)
