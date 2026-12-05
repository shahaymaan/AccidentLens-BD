import logging

from fastapi import FastAPI, HTTPException

from backend.schemas import (
    HealthResponse,
    LinkageRequest,
    LinkageResponse
)

from backend.model_service import predict_linkage


logger = logging.getLogger(__name__)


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
@app.get(
    "/health",
    tags=["System"],
    response_model=HealthResponse
)
def health_check():

    return {
        "status": "healthy",
        "service": "AccidentLens BD API",
        "version": "1.0.0"
    }
 
# Record linkage and individual prediction explanation
@app.post(
    "/linkage/predict",
    tags=["Record Linkage"],
    response_model=LinkageResponse
)
def linkage_prediction(request: LinkageRequest):

    try:

        return predict_linkage(request)

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except (FileNotFoundError, RuntimeError):

        logger.exception("Linkage model unavailable")

        raise HTTPException(
            status_code=503,
            detail="Record linkage service is unavailable."
        )

    except Exception:

        logger.exception("Record linkage inference failed")

        raise HTTPException(
            status_code=500,
            detail="Record linkage prediction failed."
        )
   