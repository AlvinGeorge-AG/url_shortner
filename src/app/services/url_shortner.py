import hashlib
import hmac
from datetime import datetime
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
from fastapi import HTTPException

from .schemas import url_mapping

ROUNDS = 5
IST = ZoneInfo("Asia/Kolkata")


def round_function(right_part, round_number, SECRET_KEY) -> int:
    data = right_part.to_bytes(2, "big") + bytes([round_number])

    digest = hmac.new(SECRET_KEY.encode(), data, hashlib.sha256).digest()

    return int.from_bytes(digest[:2], "big")


def feistel_permutation(number: int, SECRET_KEY: str) -> int:
    left = number >> 16
    right = number & 0xFFFF

    for idx in range(ROUNDS):
        new_left = right
        new_right = left ^ (round_function(right, idx, SECRET_KEY))

        left = new_left
        right = new_right

    return (left << 16) | right


def base62_encode(num: int) -> str:
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    if num == 0:
        return alphabet[0]
    result = []
    while num:
        num, remainder = divmod(num, 62)
        result.append(alphabet[remainder])
    return "".join(reversed(result))


def create_short_url(redis, body, SECRET_KEY: str, db):
    if body.custom_alias:
        if not (1 <= len(body.custom_alias) <= 8):
            raise HTTPException(
                status_code=422,
                detail="Custom alias length should be between 1 and 8 inclusive",
            )
        result = redis.get(f"shorturl:{body.custom_alias}")

        if result:
            raise HTTPException(
                status_code=409, detail="Custom alias is taken try another one."
            )
        new_mapping = url_mapping(
            code=body.custom_alias,
            long_url=body.long_url,
            expire_at=body.expire_at or datetime.now(IST) + relativedelta(years=1),
        )
        db.add(new_mapping)
        db.commit()
        db.refresh(new_mapping)
        return body.custom_alias

    # If no alias provided
    url_id = redis.incr("shorturl:counter")

    if not (0 <= url_id <= 2 ** (32)):
        return ValueError(f"{url_id} out of Range!")

    scrambled_number = feistel_permutation(url_id, SECRET_KEY)
    # get the code
    code = base62_encode(scrambled_number).lower()
    # Store the mapping
    # Cache Aside Approach
    new_mapping = url_mapping(
        code=code,
        long_url=body.long_url,
        expire_at=body.expire_at or datetime.now(IST) + relativedelta(years=1),
    )
    db.add(new_mapping)
    db.commit()
    db.refresh(new_mapping)

    print(f"short code created : {code} => {body.long_url}")
    return code
