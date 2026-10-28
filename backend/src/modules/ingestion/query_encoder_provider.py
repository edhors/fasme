from langchain_core.embeddings import Embeddings as LangChainEmbeddings


class QueryEncoderProvider:
    @staticmethod
    def create_provider(provider_type: str, **config) -> LangChainEmbeddings:
        t = provider_type.lower()
        if t == "huggingface":
            from langchain_huggingface import HuggingFaceEmbeddings

            return HuggingFaceEmbeddings(
                model_name=config.get(
                    "model_name", "sentence-transformers/all-mpnet-base-v2"
                )
            )
        if t == "google":
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            return GoogleGenerativeAIEmbeddings(
                model=config.get("model", "models/embedding-001"),
                google_api_key=config["google_api_key"],
            )
        if t == "openai":
            from langchain_openai import OpenAIEmbeddings

            return OpenAIEmbeddings(
                model=config.get("model", "text-embedding-ada-002"),
                openai_api_key=config["openai_api_key"],
            )