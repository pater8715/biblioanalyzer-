"""
Cliente HTTP centralizado — BiblioAnalyzer.

Todas las llamadas al backend pasan por aquí.
No importa Streamlit — es independiente de la capa de presentación.
"""
import requests as _requests

API_URL = "http://127.0.0.1:8001"
_TIMEOUT = 30


class APIError(Exception):
    """Error de comunicación con el backend."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"[{status_code}] {detail}")


def get(endpoint: str, params: dict = None) -> dict:
    """
    GET {API_URL}/{endpoint}.

    Returns:
        Respuesta JSON como dict.

    Raises:
        APIError: si el servidor responde con error o no está disponible.
    """
    url = f"{API_URL}/{endpoint}"
    try:
        response = _requests.get(url, params=params, timeout=_TIMEOUT)
    except (_requests.ConnectionError, _requests.Timeout) as exc:
        raise APIError(status_code=0, detail=f"Servidor no disponible: {exc}") from exc

    if response.status_code >= 400:
        raise APIError(status_code=response.status_code, detail=response.text)

    return response.json()


def delete(endpoint: str, params: dict = None) -> dict:
    """
    DELETE {API_URL}/{endpoint}.

    Raises:
        APIError: si el servidor responde con error o no está disponible.
    """
    url = f"{API_URL}/{endpoint}"
    try:
        response = _requests.delete(url, params=params, timeout=_TIMEOUT)
    except (_requests.ConnectionError, _requests.Timeout) as exc:
        raise APIError(status_code=0, detail=f"Servidor no disponible: {exc}") from exc

    if response.status_code >= 400:
        raise APIError(status_code=response.status_code, detail=response.text)

    return response.json()


def post_form(endpoint: str, data: dict = None, files: dict = None) -> dict:
    """
    POST {API_URL}/{endpoint} con form-data.

    Args:
        data: campos del formulario.
        files: archivos a subir (formato requests: {field: (name, bytes, mime)}).

    Returns:
        Respuesta JSON como dict.

    Raises:
        APIError: si el servidor responde con error o no está disponible.
    """
    url = f"{API_URL}/{endpoint}"
    try:
        response = _requests.post(url, data=data, files=files, timeout=_TIMEOUT)
    except (_requests.ConnectionError, _requests.Timeout) as exc:
        raise APIError(status_code=0, detail=f"Servidor no disponible: {exc}") from exc

    if response.status_code >= 400:
        raise APIError(status_code=response.status_code, detail=response.text)

    return response.json()
