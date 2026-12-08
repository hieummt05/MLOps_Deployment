"""Model-service transport, shared by single, CSV, crawler and worker paths."""

from clients import http


def predict(url, review, project_id, *, timeout=10, headers=None):
    options = {
        "params": {"review": review, "project_id": project_id},
        "timeout": timeout,
    }
    if headers is not None:
        options["headers"] = headers
    return http.post(f"{url}/predict", **options).json()


def predict_checked(url, review, project_id, *, timeout=10):
    response = http.post(
        f"{url}/predict",
        params={"review": review, "project_id": project_id},
        timeout=timeout,
    )

    response.raise_for_status()
    return response.json()
