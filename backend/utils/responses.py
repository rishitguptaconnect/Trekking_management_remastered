from flask import jsonify

STATUS_TITLES = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    409: "Conflict",
    500: "Internal Server Error",
}


def json_error(
    message: str,
    status: int = 400,
    field_errors: dict[str, str] | None = None,
):
    payload = {
        "error": STATUS_TITLES.get(status, "Error"),
        "message": message,
        "errors": list(field_errors.values()) if field_errors else [message],
    }
    if field_errors:
        payload["field_errors"] = field_errors
    return jsonify(payload), status
