"""Attribute capture changes without retaining requests or credentials."""

from collections.abc import Callable
from contextvars import ContextVar

from django.http import HttpRequest, HttpResponse

_actor: ContextVar[str] = ContextVar("capture_actor", default="system")


def current_actor() -> str:
    """A stable application identity, never a session or token."""
    return _actor.get()


class CaptureActorMiddleware:
    """Keep audit attribution scoped to one authenticated request."""

    def __init__(
        self, get_response: Callable[[HttpRequest], HttpResponse]
    ) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Restore the actor even when a request fails."""
        user = request.user
        actor = f"user:{user.pk}" if user.is_authenticated else "anonymous"
        token = _actor.set(actor)
        try:
            return self.get_response(request)
        finally:
            _actor.reset(token)
