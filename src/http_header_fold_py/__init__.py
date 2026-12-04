"""Public API for http-header-fold-py.

Only the names exported here are part of the documented surface.
"""

from .core import fold_headers, parse_headers

__all__ = ["fold_headers", "parse_headers"]
