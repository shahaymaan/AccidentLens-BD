import os
import secrets

from fastapi import Request, Security, HTTPException
from fastapi.security import APIKeyHeader


# Define API key authentication header
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


# Validate incoming API requests
def require_api_key(
    request: Request,
    api_key: str | None = Security(api_key_header)
):

    # Keep health checks publicly accessible
    if request.url.path == "/health":
        return

    # Public access is limited to fixed read-only synthetic examples.
    if request.method == "GET" and request.url.path == "/demo/case":
        return

    expected_key = os.getenv(
        "ACCIDENTLENS_API_KEY"
    )

    # Deny protected access if authentication is not configured
    if not expected_key or len(expected_key) < 32:

        raise HTTPException(
            status_code=503,
            detail="API authentication is not configured."
        )

    # Securely compare the provided and expected keys
    if not api_key or not secrets.compare_digest(
        api_key.encode("utf-8"),
        expected_key.encode("utf-8")
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "APIKey"}
        )