from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
import time

app = FastAPI(
    title="DevOps TP API",
    description="API de démonstration pour le TP DevOps complet",
    version="1.0.0",
)

# ─── Métriques Prometheus ───────────────────────────────────────────────────
REQUEST_COUNT = Counter(
    "app_requests_total",
    "Nombre total de requêtes",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "app_request_duration_seconds",
    "Durée des requêtes en secondes",
    ["endpoint"],
)

# ─── Modèles Pydantic ────────────────────────────────────────────────────────
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    in_stock: bool = True

class ItemResponse(Item):
    id: int

# ─── Base de données simulée ─────────────────────────────────────────────────
fake_db: dict[int, Item] = {
    1: Item(name="Laptop", description="PC portable", price=999.99),
    2: Item(name="Souris", description="Souris sans fil", price=29.99),
}
next_id = 3

# ─── Routes ──────────────────────────────────────────────────────────────────
@app.get("/", tags=["Santé"])
def root():
    REQUEST_COUNT.labels(method="GET", endpoint="/", status="200").inc()
    return {"status": "ok", "message": "DevOps TP API opérationnelle 🚀"}

@app.get("/health", tags=["Santé"])
def health_check():
    """Endpoint de santé pour les probes Kubernetes."""
    REQUEST_COUNT.labels(method="GET", endpoint="/health", status="200").inc()
    return {"status": "healthy"}

@app.get("/metrics", tags=["Observabilité"])
def metrics():
    """Endpoint Prometheus pour le scraping des métriques."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/items", response_model=list[ItemResponse], tags=["Items"])
def list_items():
    start = time.time()
    REQUEST_COUNT.labels(method="GET", endpoint="/items", status="200").inc()
    REQUEST_LATENCY.labels(endpoint="/items").observe(time.time() - start)
    return [ItemResponse(id=k, **v.model_dump()) for k, v in fake_db.items()]

@app.get("/items/{item_id}", response_model=ItemResponse, tags=["Items"])
def get_item(item_id: int):
    start = time.time()
    if item_id not in fake_db:
        REQUEST_COUNT.labels(method="GET", endpoint="/items/{id}", status="404").inc()
        raise HTTPException(status_code=404, detail="Item non trouvé")
    REQUEST_COUNT.labels(method="GET", endpoint="/items/{id}", status="200").inc()
    REQUEST_LATENCY.labels(endpoint="/items/{id}").observe(time.time() - start)
    return ItemResponse(id=item_id, **fake_db[item_id].model_dump())

@app.post("/items", response_model=ItemResponse, status_code=201, tags=["Items"])
def create_item(item: Item):
    global next_id
    fake_db[next_id] = item
    response = ItemResponse(id=next_id, **item.model_dump())
    next_id += 1
    REQUEST_COUNT.labels(method="POST", endpoint="/items", status="201").inc()
    return response

@app.delete("/items/{item_id}", tags=["Items"])
def delete_item(item_id: int):
    if item_id not in fake_db:
        raise HTTPException(status_code=404, detail="Item non trouvé")
    del fake_db[item_id]
    REQUEST_COUNT.labels(method="DELETE", endpoint="/items/{id}", status="200").inc()
    return {"message": f"Item {item_id} supprimé"}
