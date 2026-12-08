import os
import requests


API_BASE_URL = os.getenv(
    "ACCIDENTLENS_API_URL",
    "http://localhost:8000"
).rstrip("/")


class APIError(Exception):

    def __init__(self, message, status_code=None):

        super().__init__(message)

        self.status_code = status_code


# Reusable communication with FastAPI
def api_request(
    method,
    path,
    api_key=None,
    payload=None,
    params=None
):

    headers = {
        "Accept": "application/json"
    }

    if api_key:

        headers["X-API-Key"] = api_key

    try:

        response = requests.request(
            method=method,
            url=API_BASE_URL + path,
            headers=headers,
            json=payload,
            params=params,
            timeout=(5, 90),
            allow_redirects=False
        )

    except requests.exceptions.Timeout:

        raise APIError(
            "The backend request timed out."
        )

    except requests.exceptions.RequestException:

        raise APIError(
            "Unable to connect to the backend."
        )

    if not 200 <= response.status_code < 300:

        messages = {
            401: "Invalid or missing API key.",
            404: "The requested record was not found.",
            409: "Duplicate record or conflicting assignment.",
            422: "The submitted information is invalid.",
            500: "An internal backend error occurred.",
            502: "An external service returned an error.",
            503: "The requested service is unavailable."
        }

        raise APIError(
            messages.get(
                response.status_code,
                "The backend request failed."
            ),
            status_code=response.status_code
        )

    try:

        return response.json()

    except ValueError:

        raise APIError(
            "The backend returned an invalid response."
        )