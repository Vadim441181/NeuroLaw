from fastapi import FastAPI
from app.api.documents import router as documents_router


app = FastAPI(title="NeuroLaw", version="1.0.0")
app.include_router(documents_router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
