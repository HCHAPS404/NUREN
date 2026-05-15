"""Lazy facade for the edge engine so its heavy deps don't load at import time."""

from __future__ import annotations


def get_edge_engine():  # noqa: D401
    from edge.offline_engine import get_edge_engine as _real  # noqa: PLC0415

    return _real()
