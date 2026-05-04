from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from koe.api.routes import admin, prospects, outbound


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="KOE API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin.router)
app.include_router(prospects.router)
app.include_router(outbound.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
