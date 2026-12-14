import json
from datetime import datetime, timezone

from fastapi import HTTPException

from .schemas import url_mapping


def get_url(redis, code: str, db) -> str | None:

    result = redis.get(f"shorturl:{code}")
    row = db.query(url_mapping).filter(url_mapping.code == code).first()
    if row is None:
        raise HTTPException(
            status_code=404, detail=f"Short code {code} not found in database."
        )
    Now = datetime.now(timezone.utc)
    expire_at = row.expire_at
    if expire_at.tzinfo is None:
        expire_at = expire_at.replace(tzinfo=timezone.utc)

    print(f"now={Now} \n expire_at={expire_at}")
    if Now >= expire_at:
        db.delete(row)
        db.commit()
        if not result:
            redis.delete(f"shorturl:{code}")
        raise HTTPException(status_code=404, detail="The url has expired")

    if result == None:
        if row is None:
            raise HTTPException(
                status_code=404, detail="Short code not found in database."
            )

        # Cache Aside LookUP
        value = json.dumps([row.long_url, row.expire_at.isoformat()])
        redis.set(f"shorturl:{code}", value)
        return row.long_url

    result = json.loads(result)
    return result[0]
