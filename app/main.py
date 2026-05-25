from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import logging

from app.database import init_db
from app.scheduler import start_scheduler, stop_scheduler
from app.routers import flights, watches, prices

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="CheapFlight", lifespan=lifespan)

app.include_router(flights.router)
app.include_router(watches.router)
app.include_router(prices.router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    return FileResponse("static/index.html")
