from langchain.agents import create_agent

from modules.chat.fallback import LoggedModelFallback
from modules.chat.sanitize import strip_links


def _content_to_str(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and "text" in block:
                parts.append(block["text"])
            else:
                parts.append(str(block))
        return " ".join(parts).strip() if parts else ""
    return str(content)


NO_ANSWER = "I don't have the answer to that question."


def is_no_answer(answer: str) -> bool:
    """True if the whole reply is the refusal the system prompt asks for."""
    def plain(text: str) -> str:
        return text.replace("\u2019", "'").strip().strip('".').lower()

    return plain(answer) == plain(NO_ANSWER)


def _has_evidence(messages) -> bool:
    return any(
        getattr(m, "type", None) == "tool"
        and getattr(m, "status", "success") != "error"
        and _content_to_str(m.content).strip()
        for m in messages
    )


class Orchestrator:
    def __init__(self, provider, tools, system_prompt: str, fallback=None,
                 require_evidence=False, fallback_prompt: str | None = None):
        # require_evidence: with nothing retrieved, never pass on what the model made up.
        self._require_evidence = require_evidence
        middleware = [LoggedModelFallback(fallback, fallback_prompt)] if fallback is not None else []
        self._agent = create_agent(
            provider, tools, system_prompt=system_prompt, middleware=middleware
        )

    def run(self, message: str) -> list:
        """Every message of one exchange: question, tool calls, tool results, reply."""
        return self._agent.invoke({"messages": [("user", message)]})["messages"]

    def answer(self, messages: list) -> str:
        if self._require_evidence and not _has_evidence(messages):
            return NO_ANSWER
        last_message = messages[-1]
        content = getattr(last_message, "content", None) or getattr(last_message, "text", None)
        return strip_links(_content_to_str(content)) if content is not None else ""

    def ask(self, message: str) -> str:
        return self.answer(self.run(message))
