from fastapi import HTTPException
from services.schemas import url_mapping


def get_url(redis, code: str, db) -> str | None:
    result = redis.get(f"shorturl:{code}")

    if result == None:
        long_url = db.query(url_mapping).filter(url_mapping.code == code).first()
        long_url = str(long_url)

        if long_url is None:
            raise HTTPException(
                status_code=404, detail="Short code not found in database."
            )
        # Cache Aside LookUP
        redis.set(f"shorturl:{code}", long_url)
        result = long_url

    return result
