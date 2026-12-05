"""Switch to the local model when the primary one fails, and say so in the log."""
import logging

from langchain.agents.middleware import ModelFallbackMiddleware

logger = logging.getLogger(__name__)


def model_name(model) -> str:
    return getattr(model, "model_name", None) or getattr(model, "model", None) or type(model).__name__


class LoggedModelFallback(ModelFallbackMiddleware):
    def wrap_model_call(self, request, handler):
        def attempt(req):
            try:
                return handler(req)
            except Exception as exc:
                # Type only: provider error messages can quote parts of the API key.
                logger.warning("Model %s failed (%s)", model_name(req.model), type(exc).__name__)
                raise

        return super().wrap_model_call(request, attempt)
