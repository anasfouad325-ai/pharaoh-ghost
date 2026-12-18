import secrets
from getpass import getpass
from werkzeug.security import generate_password_hash
from pathlib import Path

password = getpass("Choose admin password: ")
confirm = getpass("Confirm password: ")

if len(password) < 12:
    raise SystemExit("Password must be at least 12 characters.")

if password != confirm:
    raise SystemExit("Passwords do not match.")

secret = secrets.token_hex(32)
password_hash = generate_password_hash(password)

env_file = Path(".env")

if env_file.exists():
    raise SystemExit(".env already exists. Stop to avoid overwriting it.")

env_file.write_text(
    f'SECRET_KEY="{secret}"\n'
    f'ADMIN_PASSWORD_HASH="{password_hash}"\n',
    encoding="utf-8"
)

env_file.chmod(0o600)

print("Admin security configuration created.")
