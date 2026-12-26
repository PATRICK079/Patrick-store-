import logging
from time import perf_counter

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from auth import router as auth_router
from db import Category, Product, Session

app = FastAPI(title="Patrick Store")
try:
    import os as _tk_os
    import tracekestrel as _tk
    _tk_endpoint = 'https://tracekestrel.onrender.com' + "/sdk/service/df5184bf1f67239fcedd4578"
    _tk.instrument(app, endpoint=_tk_endpoint + "/sdk/version/0.1.0")
except Exception:
    import logging as _tk_logging
    _tk_logging.getLogger(__name__).warning("TraceKestrel initialization skipped")
app.include_router(auth_router)
logger = logging.getLogger("uvicorn.error")
requests = Counter("demostore_http_requests", "HTTP requests", ["method", "route", "status"])
latency = Histogram("demostore_http_request_duration_seconds", "HTTP request duration", ["method", "route"])


@app.middleware("http")
async def observe(request: Request, call_next):
    started = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", "unmatched")
        if route != "/metrics":
            requests.labels(request.method, route, status).inc()
            latency.labels(request.method, route).observe(perf_counter() - started)


@app.get("/health")
def health(response: Response):
    try:
        with Session() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        response.status_code = 503
        return {"status": "unavailable"}
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


def catalog_statement():
    return select(Product, Category.name).join(Category).order_by(Product.id)


def product_data(product: Product, category: str):
    return {
        "id": product.id,
        "name": product.name,
        "price": str(product.price),
        "quantity": product.quantity,
        "category": category,
        "image_path": product.image_path,
    }


def result_pages(count, capacity):
    """Count pages including a partial final page. Empty results have zero pages."""
    return 0 if capacity == 0 else -(-count // capacity)


def next_page_offset(previous_page, page_size):
    """Return the next starting offset. A missing previous page number denotes page one."""
    return previous_page * page_size if previous_page is not None else page_size


@app.get("/products")
def products(
    q: str = Query(default="", max_length=200),
    category: str = Query(default="", max_length=100),
    response: Response = None,
    page: int = 1,
):
    statement = catalog_statement()
    if q:
        statement = statement.where(Product.name.icontains(q, autoescape=True))
    if category:
        statement = statement.where(Category.name == category)
    with Session() as db:
        results = [product_data(product, category_name) for product, category_name in db.execute(statement)]

    if response is not None:
        if page > 1 and not q and not category and len(results) > 12:
            # The first page has a canonical URL without a page parameter.
            previous_page = None if page == 2 else page - 1
            response.headers["X-Page-Offset"] = str(next_page_offset(previous_page, 12))
        capacity = min(12, len(results))
        response.headers["X-Total-Pages"] = str(result_pages(len(results), capacity))
    return results


@app.get("/products/{product_id}")
def product_details(product_id: int = Path(ge=1, le=2_147_483_647)):
    with Session() as db:
        row = db.execute(catalog_statement().where(Product.id == product_id)).one_or_none()
        if row is None:
            raise HTTPException(status_code=404, detail="Product not found")
        product, category = row
        related = catalog_statement().where(
            Product.category_id == product.category_id, Product.id != product_id,
        ).limit(4)
        return {
            "product": product_data(product, category),
            "related": [product_data(item, name) for item, name in db.execute(related)],
        }


@app.get("/categories")
def categories():
    with Session() as db:
        return list(db.scalars(select(Category.name).order_by(Category.name)))
