
import json
from urllib.request import urlopen
from urllib.error import HTTPError, URLError


API_URL = "http://127.0.0.1:8000"


def get_order(order_id: int) -> dict:
    """
    دریافت اطلاعات سفارش از طریق FastAPI.
    """
    if type(order_id) is not int:
        return {"error": "Order ID must be an integer"}

    if order_id <= 0:
        return {"error": "Order ID must be positive"}

    try:
        with urlopen(
            f"{API_URL}/orders/{order_id}",
            timeout=10
        ) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as e:
        if e.code == 404:
            return {"error": "Order not found"}
        return {"error": f"API Error: HTTP {e.code}"}

    except (URLError, TimeoutError):
        return {"error": "Cannot connect to Order API"}


GET_ORDER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_order",
        "description": "Get order information using the order ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The customer's order ID."
                }
            },
            "required": ["order_id"]
        }
    }
}
