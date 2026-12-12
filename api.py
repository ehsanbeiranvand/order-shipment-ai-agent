
from fastapi import FastAPI, HTTPException
from database import get_connection, initialize_database

app = FastAPI(title="Order & Shipment API")


@app.on_event("startup")
def startup():
    initialize_database()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id,)
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return dict(row)


@app.get("/shipments/{tracking_code}")
def get_shipment(tracking_code: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM shipments WHERE tracking_code = ?",
            (tracking_code,)
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return dict(row)
