from utils.db import get_order, cancel_order as db_cancel_order, report_order_issue as db_report_issue


def get_order_status(order_id):
    order = get_order(order_id)
    if not order:
        return "Sorry, I could not find that order ID."

    if order['cancelled']:
        return f"Order {order_id} has been cancelled. If you need further help, please contact support."

    return (
        f"Your order for {order['product']} is currently '{order['status']}'. "
        f"Expected delivery: {order['delivery_date']}."
    )


def cancel_existing_order(order_id):
    result = db_cancel_order(order_id)
    if not result:
        return "Invalid order ID."
    return result['message']


def report_order_issue(order_id, issue='Customer reported an issue with this order.'):
    result = db_report_issue(order_id, issue)
    if not result:
        return "Invalid order ID."
    return result['message']
