"""Shim: các script runner kit viết `import cairocffi as cairo`; trong env này cairo đến từ pycairo."""
from cairo import *  # noqa: F401,F403
from cairo import cairo_version_string  # noqa: F401
