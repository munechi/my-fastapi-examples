from datetime import UTC, datetime, timedelta

import jwt

# cspell:disable-next-line
SECRET_KEY = "kuNB7boaAErxMepXFaz9vJ4Cnrws2YZs"  # 32 バイト以上推奨
ALGORITHM = "HS256"

# 現在時刻の取得
now = datetime.now(UTC)

# JWTの発行
payload = {
    "sub": "user001",
    "iat": now,
    "exp": now + timedelta(minutes=30),
}

token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
print(f"{token=}")

# JWTの検証・デコード
decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
print(f"{decoded=}")
