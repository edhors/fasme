# Source before seeding or serving. Environment variables override .env, so nothing
# here can reach a shared server.
export LOADTEST_DIR="${LOADTEST_DIR:-/tmp/fasme-loadtest}"
mkdir -p "$LOADTEST_DIR"
export CHAT_SPICEDB_ADDRESS=localhost:50061
export CHAT_SPICEDB_TOKEN=test
export CHAT_CHROMA_IP=localhost
export CHAT_CHROMA_PORT=8199
export CHAT_CHROMA_COLLECTION_NAME=loadtest_collection
export CHAT_AUTH_DB_PATH="$LOADTEST_DIR/auth.db"
export CHAT_JWT_SECRET=loadtest-only-secret-0123456789abcdef
export HF_HUB_OFFLINE=1
