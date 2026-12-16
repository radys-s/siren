# reportkit

Small helpers that turn CSV data into summary reports.

## Layout

- `src/reporting.py` — report building
- `tests/` — pytest suite
- `vendor/fastcsv/` — vendored fastcsv 0.4.2, used for writing CSV output

## Usage

```python
from src.reporting import summarize
summarize(rows, key="team")
```
