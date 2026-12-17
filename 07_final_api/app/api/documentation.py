from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.staticfiles import StaticFiles


def version_docs(app: FastAPI, version: str):
    prefix = f"/api/{version}"
    router = APIRouter(prefix=prefix, include_in_schema=False)

    @router.get("/openapi.json")
    def schema():
        spec = app.openapi()
        paths = {
            p: v
            for p, v in spec["paths"].items()
            if p.startswith(prefix + "/") or p == "/health/live"
        }
        return {**spec, "info": {**spec["info"], "version": version}, "paths": paths}

    @router.get("/docs")
    def docs():
        return swagger(prefix + "/openapi.json")

    @router.get("/redoc")
    def redoc():
        return reference(prefix + "/openapi.json")

    return router


def swagger(url):
    return get_swagger_ui_html(
        openapi_url=url,
        title="АРМ · Swagger",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="data:,",
    )


def reference(url):
    return get_redoc_html(
        openapi_url=url,
        title="АРМ · ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
        with_google_fonts=False,
        redoc_favicon_url="data:,",
    )


def install_docs(app: FastAPI):
    app.mount(
        "/static",
        StaticFiles(directory=Path(__file__).resolve().parents[1] / "static"),
        name="static",
    )
    for version in ("v1", "v2"):
        app.include_router(version_docs(app, version))

    @app.get("/docs", include_in_schema=False)
    def docs():
        return swagger("/openapi.json")

    @app.get("/redoc", include_in_schema=False)
    def redoc():
        return reference("/openapi.json")
