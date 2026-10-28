from typing import List

from langchain_core.embeddings import Embeddings as LangChainEmbeddings


class QueryEncoder:
    def __init__(self, provider: LangChainEmbeddings):
        self._provider = provider

    def embed_query(self, text: str) -> List[float]:
        return self._provider.embed_query(text)

    def embed_chunks(self, texts: List[str]) -> List[List[float]]:
        return self._provider.embed_documents(texts)
