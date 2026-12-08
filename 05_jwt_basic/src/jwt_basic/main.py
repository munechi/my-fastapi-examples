from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel

app = FastAPI()

# cspell:disable-next-line
SECRET_KEY = "ozhe7cgo8yDrPYcpafa4eJW3EC8x4RBhC"  # テスト用シークレットキー(32文字以上)
ALGORITHM = "HS256"


password_hash = PasswordHash.recommended()

# 学習用のユーザ情報データベース
fake_user_db = {
    "user001": {
        "hashed_password": password_hash.hash("foobar"),
    },
}

DUMMY_HASH = password_hash.hash("dummy-password")


class Token(BaseModel):
    access_token: str
    token_type: str


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def authenticate_user(
    fake_user_db: dict[str, dict[str, str]],
    username: str,
    password: str,
) -> bool:
    # データベースからユーザ情報を取得
    user = fake_user_db.get(username)

    if user is None:
        # タイミングアタック対策としてユーザが存在しなくても検証処理を実行する
        password_hash.verify(password, DUMMY_HASH)
        return False

    # パスワードの検証結果を返す
    return password_hash.verify(
        password,
        user["hashed_password"],
    )


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> str:

    credential_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # JWT の認証情報を検証
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        username = payload["sub"]
    except jwt.InvalidTokenError:
        raise credential_exception

    # 再度ユーザデータベースに確認
    user = fake_user_db.get(username)

    if user is None:
        raise credential_exception

    return username


CurrentUser = Annotated[str, Depends(get_current_user)]


@app.post("/login")
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    username = form_data.username
    password = form_data.password

    # 認証処理
    if not authenticate_user(fake_user_db, username, password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username and password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # JWT のペイロードを作る
    now = datetime.now(UTC)
    payload = {
        "sub": username,
        "exp": now + timedelta(minutes=30),
    }

    # JWT を生成する
    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    return Token(
        access_token=token,
        token_type="Bearer",
    )


@app.get("/users/me")
def get_me(username: CurrentUser) -> dict[str, str]:
    return {"username": username}
