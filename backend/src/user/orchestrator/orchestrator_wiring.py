from authzed.api.v1 import InsecureClient
from chromadb import HttpClient
from langchain_chroma import Chroma

from shared.access_guard.access_guard import AccessGuard
from shared.ingestion.query_encoder import QueryEncoder
from shared.ingestion.query_encoder_provider import QueryEncoderProvider
from user.policy_filter.chunk_fetcher import PolicyFilterChunkFetcher
from user.policy_filter.policy_filter import PolicyFilter
from user.vector_search.vector_search import VectorSearch

from .orchestrator_settings import settings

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
