import os
from datetime import datetime

import validators
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from upstash_redis import Redis

from app.services import schemas
from app.services.database import engine, get_db
from app.services.url_redirector import get_url
from app.services.url_shortner import create_short_url

load_dotenv()

schemas.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

redis = Redis.from_env()

SECRET_KEY = os.environ["SECRET_KEY"]


class RequestBody(BaseModel):
    long_url: str
    custom_alias: str | None = None
    expire_at: datetime | None = None


@app.get("/")
async def index():
    return "Welcome to URL Shortener!"


@app.post("/shorten")
async def shorten(body: RequestBody, db: Session = Depends(get_db)):
    isvalid = validators.url(body.long_url)
    if not isvalid:
        raise HTTPException(status_code=422, detail="Not a valid url.")

    return create_short_url(redis, body, SECRET_KEY, db)


@app.get("/{code}")
def redirect(code, db: Session = Depends(get_db)):
    if code == "":
        return None
    longurl = get_url(redis, code, db)
    if longurl == None:
        raise HTTPException(
            status_code=404,
            detail="Code not found no such mapping please create a link first!",
        )
    return RedirectResponse(url=longurl, status_code=302)
