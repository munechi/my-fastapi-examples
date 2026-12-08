from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import status
from fastapi.testclient import TestClient

from jwt_basic.main import ALGORITHM, SECRET_KEY, app

client = TestClient(app)


def test_jwt():
    response = client.post(
        "/login",
        data={"username": "user001", "password": "foobar"},
    )
    assert response.status_code == status.HTTP_200_OK

    token = response.json()["access_token"]

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"username": "user001"}


def test_login_invalid_password():
    response = client.post(
        "/login",
        data={"username": "user001", "password": "hoge"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_invalid_username():
    response = client.post(
        "/login",
        data={"username": "user000", "password": "foobar"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_tampered_token():
    # 認証
    response = client.post(
        "/login",
        data={"username": "user001", "password": "foobar"},
    )
    assert response.status_code == status.HTTP_200_OK

    token = response.json()["access_token"]

    header, payload, signature = token.split(".")

    # 署名の先頭1文字を改ざん
    char = "A" if signature[0] != "A" else "B"
    signature = char + signature[1:]

    tampered_token = f"{header}.{payload}.{signature}"

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {tampered_token}"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# 不正なパスワード、不正なユーザ名のテスト
@pytest.mark.parametrize(
    "username, password",
    [
        pytest.param(
            "user001",
            "hoge",
            id="invalid_password",
        ),
        pytest.param(
            "user000",
            "foobar",
            id="invalid_username",
        ),
    ],
)
def test_login_invalid(username: str, password: str):
    response = client.post(
        "/login",
        data={"username": username, "password": password},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# 必須クレーム(sub, exp)テスト、有効期限切れテスト、認証後のユーザ存在確認
@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            {
                "sub": "user001",
                "exp": datetime.now(UTC) - timedelta(minutes=1),
            },
            id="expired_token",
        ),
        pytest.param(
            {
                "sub": "user001",
            },
            id="missing_exp",
        ),
        pytest.param(
            {
                "exp": datetime.now(UTC) + timedelta(minutes=30),
            },
            id="missing_sub",
        ),
        pytest.param(
            {
                "sub": "user000",
                "exp": datetime.now(UTC) + timedelta(minutes=30),
            },
            id="invalid_sub",
        ),
    ],
)
def test_invalid_payload(payload: dict):
    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
