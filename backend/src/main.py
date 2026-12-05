from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from modules.auth.api import router as auth_router
from modules.auth.users_api import router as users_router
from modules.chat.api import router as chat_router
from modules.documents.api import router as documents_router
from modules.ingestion.api import router as encoding_router
from modules.permissions.api import router as permissions_router

app = FastAPI(title="FASME API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    # Does not affect the frontend, whose requests are governed by CORS above.
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(chat_router)
app.include_router(permissions_router)
app.include_router(encoding_router)
app.include_router(documents_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
