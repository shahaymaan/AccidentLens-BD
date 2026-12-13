import logging
from time import perf_counter
from fastapi import Request

from backend.logging_config import configure_logging
from backend.security import require_api_key
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Depends


from backend.schemas import (
    HealthResponse,
    LinkageRequest,
    LinkageResponse,
    ExtractionRequest,
    ExtractionResponse,
    ComparisonRequest,
    ComparisonResponse,
    DiscoveryResponse,
    RegistrationRequest,
    RegistrationResponse,
    RegisteredMention,
    EventCreationRequest,
    EventCreationResponse,
    RegisteredEvent,
    EventLinkRequest
)


from backend.model_service import predict_linkage
from backend.feature_service import generate_linkage_features
from backend.discovery_service import discover_accident_reports
from backend.web_discovery_service import (
    WebDiscoveryRequest,
    WebDiscoveryError,
    search_web_reports
)
from backend.database import initialize_database
from backend.hfacs_router import router as hfacs_router
from backend.demo_service import router as demo_router

from backend.registration_service import (
    register_accident,
    DuplicateReportError
)
from backend.retrieval_service import (
    retrieve_reports,
    retrieve_events
)
from backend.event_service import (
    create_event,
    link_mentions,
    MentionNotFoundError,
    EventNotFoundError,
    EventConflictError
)
from scripts.extract_llm import (
    extract_accident,
    MODEL_NAME
)


logger = logging.getLogger(__name__)

# Initialize the database during application startup

@asynccontextmanager
async def lifespan(app: FastAPI):

    configure_logging()

    initialize_database()

    logger.info(
        "Database initialization completed"
    )

    yield

    logger.info(
        "AccidentLens BD API shutting down"
    )

# Initialize the FastAPI application

app = FastAPI(
    title="AccidentLens BD API",
    description=(
        "Explainable AI-powered transportation accident "
        "data generation and collaborative HFACS assessment."
    ),
    version="1.0.0",
    lifespan=lifespan,
    dependencies=[Depends(require_api_key)]
)
# Register HFACS API endpoints
app.include_router(hfacs_router)
from backend.image_extraction import router as image_extraction_router
app.include_router(image_extraction_router)
app.include_router(demo_router)

# Record API activity and processing time
@app.middleware("http")
async def log_requests(request: Request, call_next):

    start_time = perf_counter()

    status_code = 500

    try:

        response = await call_next(request)

        status_code = response.status_code

        return response

    finally:

        duration = (
            perf_counter() - start_time
        ) * 1000

        route = request.scope.get("route")

        route_path = getattr(
            route,
            "path",
            "unmatched"
        )

        logger.info(
            "%s %s | Status: %s | Duration: %.2f ms",
            request.method,
            route_path,
            status_code,
            duration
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
 
# Bilingual accident information extraction
@app.post(
    "/extraction/extract",
    tags=["Accident Extraction"],
    response_model=ExtractionResponse
)
def accident_extraction(request: ExtractionRequest):

    try:

        extracted = extract_accident(
            request.article_text
        )

        return ExtractionResponse(
            model_name=MODEL_NAME,
            accident=extracted,
            annotation_status="pending",
            requires_human_review=True
        )

    except Exception as error:

        error_code = getattr(error, "code", None)

        # Classify the upstream error without logging its raw message
        error_text = str(error).lower()

        diagnostic_patterns = {
            "INVALID_API_KEY": [
                "api_key_invalid",
                "api key not valid",
                "invalid api key",
                "api key expired"
            ],
            "LOCATION_RESTRICTION": [
                "user location is not supported",
                "unsupported location",
                "not available in your country",
                "not supported in your country"
            ],
            "API_KEY_RESTRICTION": [
                "api_key_service_blocked",
                "api_key_ip_address_blocked",
                "api_key_http_referrer_blocked"
            ],
            "BILLING_OR_FREE_TIER": [
                "billing",
                "free tier",
                "payment required"
            ],
            "QUOTA_EXCEEDED": [
                "resource_exhausted",
                "quota exceeded"
            ],
            "MODEL_UNAVAILABLE": [
                "model not found",
                "model is not supported",
                "model is not available"
            ],
            "SCHEMA_ERROR": [
                "response_json_schema",
                "response schema",
                "response_schema"
            ],
            "FAILED_PRECONDITION": [
                "failed_precondition"
            ],
            "INVALID_REQUEST": [
                "invalid_argument",
                "invalid argument"
            ],
            "PERMISSION_DENIED": [
                "permission_denied"
            ]
        }

        diagnostic_reason = "UNCLASSIFIED"

        for reason, patterns in diagnostic_patterns.items():

            if any(pattern in error_text for pattern in patterns):

                diagnostic_reason = reason
                break

        logger.warning(
            "Extraction failed: %s, code: %s, reason: %s",
            type(error).__name__,
            error_code,
            diagnostic_reason
        )

        if error_code in (429, 503, 504):

            raise HTTPException(
                status_code=503,
                detail=(
                    "Extraction service is temporarily "
                    "unavailable. Please try again later."
                )
            ) from error

        raise HTTPException(
            status_code=502,
            detail="Accident information extraction failed."
        ) from error


# Automatic accident comparison and ML prediction
@app.post(
    "/linkage/compare",
    tags=["Record Linkage"],
    response_model=ComparisonResponse
)
def compare_accidents(request: ComparisonRequest):

    try:

        features = generate_linkage_features(
            request.mention_a,
            request.mention_b
        )

        result = predict_linkage(features)

        return ComparisonResponse(
            features=features,
            linkage=result
        )

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except (FileNotFoundError, RuntimeError):

        logger.exception(
            "Comparison model unavailable"
        )

        raise HTTPException(
            status_code=503,
            detail="Record linkage service is unavailable."
        )

    except Exception:

        logger.exception(
            "Accident comparison failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident comparison failed."
        )

# Discover candidate accident news reports
@app.get(
    "/discovery/search",
    tags=["Accident Discovery"],
    response_model=DiscoveryResponse
)
def search_accident_reports():

    try:

        results = discover_accident_reports()

        return DiscoveryResponse.model_validate(
            results
        )

    except Exception:

        logger.exception(
            "Accident news discovery failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident news discovery failed."
        )
# Targeted web discovery of candidate accident reports
@app.post(
    "/discovery/web-search",
    tags=["Accident Discovery"]
)
def targeted_web_search(request: WebDiscoveryRequest):

    try:

        return search_web_reports(request)

    except WebDiscoveryError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from None

    except Exception as error:

        logger.error(
            "Targeted news discovery failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Targeted news discovery failed."
        ) from None
# Register a source report and accident mention
@app.post(
    "/reports/register",
    tags=["Accident Database"],
    response_model=RegistrationResponse,
    status_code=201
)
def register_report(request: RegistrationRequest):

    try:

        result = register_accident(request)

        logger.info(
            "Report registered: %s, mention: %s",
            result.report_id,
            result.mention_id
        )

        return result

    except DuplicateReportError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except Exception:

        logger.exception(
            "Accident report registration failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident report registration failed."
        )

# Retrieve registered accident reports
@app.get(
    "/reports",
    tags=["Accident Database"],
    response_model=list[RegisteredMention]
)
def list_reports(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0)
):

    try:

        return retrieve_reports(
            limit=limit,
            offset=offset
        )

    except Exception:

        logger.exception(
            "Accident report retrieval failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident report retrieval failed."
        )

# Create a human-approved consolidated accident event
@app.post(
    "/events/create",
    tags=["Accident Database"],
    response_model=EventCreationResponse,
    status_code=201
)
def create_accident_event(request: EventCreationRequest):

    try:

        result = create_event(request)

        logger.info(
            "Event created: %s, linked mentions: %s",
            result.event_id,
            len(result.mention_ids)
        )

        return result

    except MentionNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except EventConflictError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except Exception:

        logger.exception(
            "Accident event creation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident event creation failed."
        )

# Retrieve consolidated accident events
@app.get(
    "/events",
    tags=["Accident Database"],
    response_model=list[RegisteredEvent]
)
def list_events(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0)
):

    try:

        return retrieve_events(
            limit=limit,
            offset=offset
        )

    except Exception:

        logger.exception(
            "Accident event retrieval failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident event retrieval failed."
        )

# Link additional reports to an existing accident event
@app.post(
    "/events/link",
    tags=["Accident Database"],
    response_model=EventCreationResponse
)
def link_accident_mentions(request: EventLinkRequest):

    try:

        result = link_mentions(request)

        logger.info(
            "Additional mentions linked to event: %s",
            result.event_id
        )

        return result

    except (MentionNotFoundError, EventNotFoundError) as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except EventConflictError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except Exception:

        logger.exception(
            "Accident mention linking failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Accident mention linking failed."
        )
