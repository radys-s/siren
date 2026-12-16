# Logging

Logging is configured once, in `app/main.py`, with `logging.basicConfig`:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
```

Every module then uses `logging.getLogger(__name__)` and never configures the
root logger again.

## Levels

The default logging level is `INFO`. To change it without touching the code,
set the `LOG_LEVEL` environment variable before starting the app:

```sh
LOG_LEVEL=DEBUG python -m app
```

`app/main.py` reads `LOG_LEVEL` and passes it to `basicConfig`. Unknown values
fall back to `INFO`.

## Where the logs go

Logs are written to stderr, not stdout. stdout is reserved for program output
that another tool may pipe, so a logger line never corrupts it. In the
container, stderr is collected by the platform's log driver.
