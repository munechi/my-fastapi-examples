from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

# ハッシュ化
hashed = password_hash.hash("foobar")
print(f"{hashed=}")

# パスワードの検証
print(password_hash.verify("foobar", hashed))  # True
print(password_hash.verify("hoge", hashed))  # False
