

orders = {
    "101": {
        "product": "Nike Shoes",
        "status": "Shipped",
        "delivery": "2026-03-15"
    },
    "102": {
        "product": "iPhone 15",
        "status": "Processing",
        "delivery": "2026-03-18"
    },
    "123": {
        "product": "Headphones",
        "status": "Out for Delivery",
        "delivery": "2026-03-12"
    }
}



def track_order(order_id):

    order_id = str(order_id)

    if order_id in orders:

        order = orders[order_id]

        return f"Your order for {order['product']} is currently '{order['status']}'. Expected delivery: {order['delivery']}."

    return "Sorry, I could not find that order ID."


# Refund order
def refund_order(order_id):

    order_id = str(order_id)

    if order_id in orders:

        return f"Your refund request for order {order_id} has been submitted. It will be processed within 5 business days."

    return "Invalid order ID."

# Register complaint
def register_complaint(order_id):

    order_id = str(order_id)

    if order_id in orders:

        return f"Complaint registered for order {order_id}. Our support team will contact you soon."

    return "Invalid order ID."


# Product search
def search_product(product):

    products = [
        "Nike Shoes",
        "Adidas Shoes",
        "iPhone 15",
        "Samsung Galaxy S24",
        "Laptop",
        "Headphones"
    ]

    results = [p for p in products if product.lower() in p.lower()]

    if results:
        return f"Products found: {', '.join(results)}"

    return "No products found."