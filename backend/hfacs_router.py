from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from backend.hfacs_schemas import (
    HFACSReviewRequest,
    HFACSReviewRecord,
    HFACSSuggestionRequest,
    HFACSSuggestionResponse
)

from backend.hfacs_service import (
    load_taxonomy,
    suggest_hfacs_categories,
    save_hfacs_review,
    retrieve_hfacs_reviews,
    HFACSEventNotFoundError,
    HFACSValidationError,
    DuplicateHFACSReviewError
)


# HFACS API router
router = APIRouter(
    prefix="/hfacs",
    tags=["HFACS"]
)


# Retrieve the HFACS reference framework
@router.get("/taxonomy")
def get_hfacs_taxonomy():

    return load_taxonomy()


# Retrieve potentially relevant HFACS categories
@router.post(
    "/suggest",
    response_model=HFACSSuggestionResponse
)
def suggest_categories(
    request: HFACSSuggestionRequest
):

    try:

        return suggest_hfacs_categories(request)

    except HFACSEventNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except HFACSValidationError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error


# Store a human-confirmed assessment
@router.post(
    "/reviews",
    response_model=HFACSReviewRecord,
    status_code=201
)
def create_hfacs_review(
    request: HFACSReviewRequest
):

    try:

        return save_hfacs_review(request)

    except HFACSEventNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except HFACSValidationError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except DuplicateHFACSReviewError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error


# Retrieve stored researcher and expert assessments
@router.get(
    "/reviews",
    response_model=list[HFACSReviewRecord]
)
def list_hfacs_reviews(

    event_id: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    ),

    limit: int = Query(
        default=100,
        ge=1,
        le=500
    ),

    offset: int = Query(
        default=0,
        ge=0
    )
):

    try:

        return retrieve_hfacs_reviews(
            event_id=event_id,
            limit=limit,
            offset=offset
        )

    except HFACSEventNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    except HFACSValidationError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error