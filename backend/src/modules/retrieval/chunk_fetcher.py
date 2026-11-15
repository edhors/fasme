from langchain_chroma import Chroma


class PolicyFilterChunkFetcher:
    def __init__(self, vector_store: Chroma):
        self.vector_store = vector_store

    def retrieve_chunks(self, chunks: list[str]) -> str:
        if not chunks:
            return ""

        fin_string = ""
        for chunk_id in chunks:
            results = self.vector_store._collection.get(where={"chunk_id": chunk_id})

            if not results or not results.get("documents") or len(results["documents"]) == 0:
                continue

            if not results.get("metadatas") or len(results["metadatas"]) == 0:
                fin_string += "Source: {}\n"
                fin_string += "Content: " + str(results["documents"][0]) + "\n\n"
                continue

            fin_string += "Source: " + str(results["metadatas"][0]) + "\n"
            fin_string += "Content: " + str(results["documents"][0]) + "\n\n"

        return fin_string.strip()
