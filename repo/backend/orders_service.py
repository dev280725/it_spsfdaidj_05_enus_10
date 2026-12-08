import db_client

ORDERS = {"ORD-1001": "demo_customer_1", "ORD-1002": "demo_customer_2"}


def order_owner(order_id):
    db_client.connect()  # a real service would query the orders table here
    return ORDERS.get(order_id)
