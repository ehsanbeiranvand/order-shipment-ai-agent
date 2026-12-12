
import json
from urllib.request import urlopen
from urllib.error import HTTPError, URLError


API_URL = "http://127.0.0.1:8000"


def track_shipment(tracking_code: str) -> dict:
    """
    دریافت وضعیت مرسوله از طریق FastAPI.
    """

    if not isinstance(tracking_code, str):
        return {"error": "Tracking code must be a string"}

    tracking_code = tracking_code.strip()

    if not tracking_code:
        return {"error": "Tracking code cannot be empty"}

    try:
        with urlopen(
            f"{API_URL}/shipments/{tracking_code}",
            timeout=10
        ) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as e:
        if e.code == 404:
            return {"error": "Shipment not found"}
        return {"error": f"API Error: HTTP {e.code}"}

    except (URLError, TimeoutError):
        return {"error": "Cannot connect to Shipment API"}


TRACK_SHIPMENT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "track_shipment",
        "description": "Track a shipment using its tracking code.",
        "parameters": {
            "type": "object",
            "properties": {
                "tracking_code": {
                    "type": "string",
                    "description": "The shipment tracking code."
                }
            },
            "required": ["tracking_code"]
        }
    }
}
