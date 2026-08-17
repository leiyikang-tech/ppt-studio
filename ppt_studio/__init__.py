"""ppt-studio — deterministic MCP tooling layer for CyberPPT.

Not a runtime application; this package is a thin metadata/CLI carrier.
The actual MCP servers live in ``scripts/`` as flat, stdlib-only modules
that are invoked via ``python scripts/mcp_<domain>.py`` (or loaded with
``importlib`` by the co-located tests). The project README documents this
contract. Run ``ppt-studio`` for a health-check of every server module.
"""

from __future__ import annotations

__version__ = "1.0.0"
__all__ = ["__version__"]