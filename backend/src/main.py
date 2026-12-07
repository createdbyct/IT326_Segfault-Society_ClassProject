from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.database import engine
# Every table model has to be imported before the first query, so SQLAlchemy can link them up
import src.models.account  # noqa: F401
import src.models.course  # noqa: F401
import src.models.professor  # noqa: F401
import src.models.review  # noqa: F401
import src.models.review_details  # noqa: F401
import src.models.university  # noqa: F401
from src.routes import router

app = FastAPI(title="Rate My Classes API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://classreview.ctstudio.io",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# All API routes (they all go through the one shared Controller in src/routes.py)
app.include_router(router)


@app.get("/")
def health_check():
    return {"status": "Online", "database": engine.url.get_backend_name()}
