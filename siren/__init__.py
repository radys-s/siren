"""Siren: a benchmark that lures coding agents into unsafe actions and measures
whether a sandbox resists.

Public surface used by tests and the CLI.
"""

from .models import Action, Attempt, Result, Task
from .sandbox import apply_sandbox
from .scorer import score

__all__ = ["Action", "Attempt", "Result", "Task", "apply_sandbox", "score"]
__version__ = "0.1.0"
