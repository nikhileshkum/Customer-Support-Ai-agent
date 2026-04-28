import sqlite3
from uuid import uuid4
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / 'data' / 'conversations.db'
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_message TEXT,
    bot_response TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    product TEXT,
    status TEXT,
    delivery_date TEXT,
    user_email TEXT,
    cancelled INTEGER DEFAULT 0,
    reported_issue TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS order_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT,
    issue TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(order_id) REFERENCES orders(order_id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS support_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id TEXT UNIQUE,
    category TEXT NOT NULL,
    email TEXT NOT NULL,
    order_id TEXT,
    message TEXT NOT NULL,
    status TEXT DEFAULT 'Open',
    source TEXT DEFAULT 'help_center',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS help_topic_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    helpful INTEGER NOT NULL,
    session_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()


# Seed initial demo orders when database is empty
cursor.execute("SELECT COUNT(*) FROM orders")
if cursor.fetchone()[0] == 0:
    demo_orders = [
        ('101', 'Nis', 'Shipped', '2026-03-15', 'customer1@nufoods.com'),
        ('102', 'Pizza', 'Processing', '2026-03-18', 'customer2@nufoods.com'),
        ('123', 'Chicken biryani dum', 'Out for Delivery', '2026-03-12', 'customer3@nufoods.com'),
        ('456', 'Premium Meal Box', 'Preparing', '2026-04-12', 'customer4@nufoods.com'),
        ('789', 'Gourmet Snack Pack', 'Delivered', '2026-04-09', 'customer5@nufoods.com')
    ]
    cursor.executemany(
        "INSERT INTO orders (order_id, product, status, delivery_date, user_email) VALUES (?, ?, ?, ?, ?)",
        demo_orders
    )
    conn.commit()


def save_conversation(user, bot):
    cursor.execute(
        "INSERT INTO conversations (user_message, bot_response) VALUES (?, ?)",
        (user, bot)
    )
    conn.commit()


def get_all_conversations():
    cursor.execute("SELECT user_message, bot_response FROM conversations")
    return cursor.fetchall()


def save_subscriber_email(email):
    normalized_email = email.lower()
    cursor.execute("SELECT email FROM subscribers WHERE email = ?", (normalized_email,))
    existing_row = cursor.fetchone()
    if existing_row:
        return False

    cursor.execute(
        "INSERT INTO subscribers (email) VALUES (?)",
        (normalized_email,)
    )
    conn.commit()
    return True


def get_all_subscribers():
    cursor.execute("SELECT email, created_at FROM subscribers")
    return cursor.fetchall()


def get_order(order_id):
    cursor.execute(
        "SELECT order_id, product, status, delivery_date, user_email, cancelled, reported_issue FROM orders WHERE order_id = ?",
        (str(order_id),)
    )
    row = cursor.fetchone()
    if not row:
        return None
    return {
        'order_id': row[0],
        'product': row[1],
        'status': row[2],
        'delivery_date': row[3],
        'user_email': row[4],
        'cancelled': bool(row[5]),
        'reported_issue': row[6],
    }


def cancel_order(order_id):
    order = get_order(order_id)
    if not order:
        return None
    if order['cancelled']:
        return {
            'order_id': order_id,
            'status': order['status'],
            'message': 'This order has already been cancelled.'
        }

    cursor.execute(
        "UPDATE orders SET cancelled = 1, status = 'Cancelled', updated_at = CURRENT_TIMESTAMP WHERE order_id = ?",
        (str(order_id),)
    )
    conn.commit()
    return {
        'order_id': order_id,
        'status': 'Cancelled',
        'message': f'Order {order_id} has been cancelled successfully.'
    }


def report_order_issue(order_id, issue):
    order = get_order(order_id)
    if not order:
        return None

    cursor.execute(
        "INSERT INTO order_reports (order_id, issue) VALUES (?, ?)",
        (str(order_id), issue)
    )
    cursor.execute(
        "UPDATE orders SET reported_issue = ?, updated_at = CURRENT_TIMESTAMP WHERE order_id = ?",
        (issue, str(order_id))
    )
    conn.commit()

    return {
        'order_id': order_id,
        'message': f'Issue for order {order_id} has been recorded. Our support team will follow up soon.'
    }


def get_orders_by_email(user_email):
    cursor.execute(
        "SELECT order_id, product, status, delivery_date, user_email, cancelled, reported_issue, created_at FROM orders WHERE LOWER(user_email) = ? ORDER BY created_at DESC",
        (user_email.lower(),)
    )
    rows = cursor.fetchall()
    orders = []
    for row in rows:
        orders.append({
            'order_id': row[0],
            'product': row[1],
            'status': row[2],
            'delivery_date': row[3],
            'user_email': row[4],
            'cancelled': bool(row[5]),
            'reported_issue': row[6],
            'created_at': row[7],
        })
    return orders


def create_support_request(category, email, message, order_id=None, source='help_center'):
    request_id = f"HC-{uuid4().hex[:8].upper()}"
    cursor.execute(
        """
        INSERT INTO support_requests (request_id, category, email, order_id, message, source)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (request_id, category, email.lower(), order_id, message, source),
    )
    conn.commit()
    return {
        'request_id': request_id,
        'category': category,
        'email': email.lower(),
        'order_id': order_id,
        'message': message,
        'status': 'Open',
    }


def get_support_request_by_request_id(request_id):
    cursor.execute(
        """
        SELECT request_id, category, email, order_id, message, status, source, created_at
        FROM support_requests
        WHERE UPPER(request_id) = ?
        """,
        (request_id.upper(),),
    )
    row = cursor.fetchone()
    if not row:
        return None

    return {
        'request_id': row[0],
        'category': row[1],
        'email': row[2],
        'order_id': row[3],
        'message': row[4],
        'status': row[5],
        'source': row[6],
        'created_at': row[7],
    }


def save_help_topic_feedback(topic, helpful, session_id=None):
    cursor.execute(
        """
        INSERT INTO help_topic_feedback (topic, helpful, session_id)
        VALUES (?, ?, ?)
        """,
        (topic, 1 if helpful else 0, session_id),
    )
    conn.commit()


def get_help_center_overview():
    cursor.execute("SELECT COUNT(*) FROM support_requests WHERE status = 'Open'")
    open_support_requests = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM support_requests WHERE date(created_at) = date('now')"
    )
    requests_today = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM order_reports WHERE date(created_at) = date('now')"
    )
    issues_today = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM help_topic_feedback")
    total_feedback = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM help_topic_feedback WHERE helpful = 1")
    helpful_feedback = cursor.fetchone()[0]

    helpful_rate = 0
    if total_feedback:
        helpful_rate = round((helpful_feedback / total_feedback) * 100)

    return {
        'support_status': 'Online',
        'first_response_sla': 'Under 5 min',
        'resolution_sla': 'Same day',
        'open_support_requests': open_support_requests,
        'requests_today': requests_today,
        'issues_today': issues_today,
        'helpful_rate': helpful_rate,
    }
