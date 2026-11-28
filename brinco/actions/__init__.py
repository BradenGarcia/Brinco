"""Acciones del sistema que Brinco puede ejecutar."""
from brinco.actions.catalog import ACTIONS, CLOSABLE, OPENABLE, SEARCH_SITES
from brinco.actions.runner import close, run

__all__ = ["ACTIONS", "OPENABLE", "SEARCH_SITES", "CLOSABLE", "run", "close"]
