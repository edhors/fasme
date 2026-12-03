from authzed.api.v1 import Client, InsecureClient
from grpcutil import bearer_token_credentials

LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def _host(address: str) -> str:
    return address.rsplit(":", 1)[0].strip("[]")


def build_spice_client(settings):
    """TLS for any non-local SpiceDB; plaintext only for localhost or explicit opt-in."""
    address = settings.spicedb_address
    token = settings.spicedb_token.get_secret_value()
    if _host(address) in LOCAL_HOSTS or settings.spicedb_allow_insecure:
        return InsecureClient(address, token)
    return Client(address, bearer_token_credentials(token))
