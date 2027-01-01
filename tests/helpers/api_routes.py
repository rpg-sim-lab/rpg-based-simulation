"""Walk every route a FastAPI app serves, including the ones `include_router` registers.

`app.routes` holds one router node per `include_router` call, not the flattened routes, and a node has no `path`.
`fastapi.routing.iter_route_contexts` is the public way to the effective routes: it yields one `RouteContext` per
leaf route, with the prefix and the router-level dependencies already applied. One walker, so a route test never
silently sees only part of the app; tests/api/test_all_routes_require_auth.py fails on a route the walk misses.
"""
from __future__ import annotations

from typing import Any, Iterator

from fastapi.routing import RouteContext, iter_route_contexts
from starlette.routing import WebSocketRoute


def walk_routes(app: Any) -> Iterator[RouteContext]:
    """Every effective route of the app, in registration order (leaf routes only, no router nodes)."""
    yield from iter_route_contexts(app.routes)


def route_path(route: RouteContext) -> str:
    """The route's URL path, router prefixes included."""
    return route.path or ""


def is_websocket_route(route: RouteContext) -> bool:
    """Whether the route serves WebSocket connections, FastAPI's own or plain starlette ones."""
    return isinstance(route.original_route, WebSocketRoute)


def route_dependant(route: RouteContext) -> Any:
    """The route's FastAPI `Dependant` (its resolved dependency tree), or None for a plain starlette route."""
    return getattr(route, "dependant", None)
