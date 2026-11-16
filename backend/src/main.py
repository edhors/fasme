from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from modules.documents.api import router as documents_router
from modules.ingestion.api import router as encoding_router

app = FastAPI(title="FASME API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(encoding_router)
app.include_router(documents_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
