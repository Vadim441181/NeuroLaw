from fastapi import FastAPI

app = FastAPI(
    title = "NeuroLaw",
    version="1.0.0")

@app.get("/health", tags = ["Health"])
async def health_check():
    return {"status": "ok"}