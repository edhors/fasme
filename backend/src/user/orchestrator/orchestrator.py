from langchain.agents import create_agent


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


class Orchestrator:
    def __init__(self, provider, tools, system_prompt: str):
        self._agent = create_agent(provider, tools, system_prompt=system_prompt)

    def ask(self, message: str) -> str:
        result = self._agent.invoke({"messages": [("user", message)]})
        last_message = result["messages"][-1]
        content = getattr(last_message, "content", None) or getattr(last_message, "text", None)
        return _content_to_str(content) if content is not None else ""
