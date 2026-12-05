"""Switch to the local model when the primary one fails, and say so in the log."""
import logging

from langchain.agents.middleware import ModelFallbackMiddleware
from langchain_core.messages import SystemMessage

logger = logging.getLogger(__name__)


def model_name(model) -> str:
    return getattr(model, "model_name", None) or getattr(model, "model", None) or type(model).__name__


class LoggedModelFallback(ModelFallbackMiddleware):
    def __init__(self, fallback, system_prompt: str | None = None):
        """system_prompt: used instead of the agent's prompt on the fallback model."""
        super().__init__(fallback)
        self._system_prompt = system_prompt

    def wrap_model_call(self, request, handler):
        def attempt(req):
            if self._system_prompt and req.model in self.models:
                req = req.override(system_message=SystemMessage(content=self._system_prompt))
            try:
                return handler(req)
            except Exception as exc:
                # Type only: provider error messages can quote parts of the API key.
                logger.warning("Model %s failed (%s)", model_name(req.model), type(exc).__name__)
                raise

        return super().wrap_model_call(request, attempt)
