from fastapi import FastAPI

app = FastAPI(
    title="LN Web Solutions Dropshipping Factory",
    version="0.1.0"
)

@app.get("/")
def home():
    return {
        "business": "LN Web Solutions",
        "message": "Dropshipping Factory is running!"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "version": "0.1.0"
    }
