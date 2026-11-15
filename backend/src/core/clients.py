from authzed.api.v1 import InsecureClient
from chromadb import HttpClient
from langchain_chroma import Chroma

from modules.permissions.access_guard import AccessGuard
from modules.ingestion.query_encoder import QueryEncoder
from modules.ingestion.query_encoder_provider import QueryEncoderProvider
from modules.retrieval.chunk_fetcher import PolicyFilterChunkFetcher
from modules.retrieval.policy_filter import PolicyFilter
from modules.retrieval.vector_search import VectorSearch

from core.config import settings

chroma_client = HttpClient(host=settings.chroma_ip, port=settings.chroma_port)

query_encoder_provider = QueryEncoderProvider.create_provider(settings.embeddings_provider)
query_encoder = QueryEncoder(query_encoder_provider)

vector_store = Chroma(
    collection_name=settings.chroma_collection_name,
    embedding_function=query_encoder._provider,
    client=chroma_client,
)
vector_search = VectorSearch(query_encoder, vector_store=vector_store)

spice_client = InsecureClient(settings.spicedb_address, settings.spicedb_prefix)
access_guard = AccessGuard()

policy_filter = PolicyFilter()
chunk_fetcher = PolicyFilterChunkFetcher(vector_store=vector_store)
