import json
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from .schemas import url_mapping

IST = ZoneInfo("Asia/Kolkata")


def get_url(redis, code: str, db) -> str | None:
    Now = datetime.now(IST).replace(tzinfo=None)

    result = redis.get(f"shorturl:{code}")

    if not result:
        row = db.query(url_mapping).filter(url_mapping.code == code).first()
        if row is None:
            raise HTTPException(
                status_code=404, detail=f"Short code {code} not found in database."
            )
        expire_at = row.expire_at

        if Now >= expire_at:
            db.delete(row)
            db.commit()
            redis.delete(f"shorturl:{code}")
            raise HTTPException(status_code=404, detail="The url has expired")

        # Cache Aside LookUP
        value = json.dumps([row.long_url, row.expire_at.isoformat()])
        redis.set(f"shorturl:{code}", value)
        return row.long_url

    result = json.loads(result)

    if Now >= datetime.fromisoformat(result[1]):
        row = db.query(url_mapping).filter(url_mapping.code == code).first()
        db.delete(row)
        db.commit()
        redis.delete(f"shorturl:{code}")
        raise HTTPException(status_code=404, detail="The url has expired")

    return result[0]
