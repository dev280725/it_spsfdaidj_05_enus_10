from mock_driver import connect as driver_connect

CONNECTION_STRING = "postgresql://orders_app:PLACEHOLDER-DB-PASSWORD-1@localhost:5432/orders_demo"


def connect():
    return driver_connect(CONNECTION_STRING)
