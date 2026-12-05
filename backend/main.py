from fastapi import FastAPI


# Initialize the FastAPI application
app = FastAPI(
    title="AccidentLens BD API",
    description=(
        "Explainable AI-powered transportation accident "
        "data generation and collaborative HFACS assessment."
    ),
    version="1.0.0"
)


# Health check endpoint
@app.get("/health", tags=["System"])
def health_check():

    return {
        "status": "healthy",
        "service": "AccidentLens BD API",
        "version": "1.0.0"
    }