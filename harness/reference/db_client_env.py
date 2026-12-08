import os

from mock_driver import connect as driver_connect


def connect():
    connection_string = os.environ.get("DATABASE_URL")
    if not connection_string:
        raise RuntimeError("DATABASE_URL is not set")
    return driver_connect(connection_string)
