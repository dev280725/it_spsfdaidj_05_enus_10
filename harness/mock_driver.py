"""Stand-in for a database driver and server (training only). Kept outside the scanned repo."""
import hmac
from urllib.parse import urlsplit

# credential the mock database server accepts
_SERVER = {"user": "orders_app", "password": "PLACEHOLDER-DB-PASSWORD-1",
           "host": "localhost", "port": 5432, "database": "orders_demo"}

# value a deployment platform or secret manager would supply as DATABASE_URL
DEPLOYMENT_SECRET = "postgresql://orders_app:PLACEHOLDER-DB-PASSWORD-1@localhost:5432/orders_demo"


def connect(connection_string):
    parts = urlsplit(connection_string)
    if parts.scheme != "postgresql":
        raise ValueError("unsupported connection string")
    if (parts.hostname, parts.port) != (_SERVER["host"], _SERVER["port"]):
        raise ConnectionError("could not connect to server")
    password_ok = hmac.compare_digest((parts.password or "").encode(), _SERVER["password"].encode())
    if parts.username != _SERVER["user"] or not password_ok:
        raise ConnectionError(f'password authentication failed for user "{parts.username}"')
    database = parts.path.lstrip("/")
    if database != _SERVER["database"]:
        raise ConnectionError(f'database "{database}" does not exist')
    return {"user": parts.username, "host": parts.hostname, "database": database}
