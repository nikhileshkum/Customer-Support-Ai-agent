from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

from config import get_settings
from utils.db import (
    create_support_request,
    get_help_center_overview,
    get_orders_by_email,
    get_support_request_by_request_id,
    save_conversation,
    save_help_topic_feedback,
    save_subscriber_email,
)
from utils.order_service import (
    cancel_existing_order,
    get_order_status,
    report_order_issue,
)
from utils.botpress_tables import capture_track_order_email

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / 'frontend'
settings = get_settings()

app = FastAPI(title='Nufoods Chatbot')
app.mount('/static', StaticFiles(directory=str(FRONTEND_DIR)), name='static')

CHAT_SESSIONS: Dict[str, Dict[str, str]] = {}


# -----------------------------
# Request Models
# -----------------------------
class ChatRequest(BaseModel):
    message: str
    user_id: str


class SubscribeRequest(BaseModel):
    email: EmailStr


class OrderRequest(BaseModel):
    order_id: str


class OrderReportRequest(BaseModel):
    order_id: str
    issue: str = 'Customer reported an issue with this order.'


class SupportRequestPayload(BaseModel):
    category: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    order_id: Optional[str] = None
    message: str = Field(..., min_length=5, max_length=2000)


class HelpFeedbackPayload(BaseModel):
    topic: str = Field(..., min_length=1, max_length=100)
    helpful: bool
    session_id: Optional[str] = None


class SupportStatusLookupPayload(BaseModel):
    request_id: str = Field(..., min_length=4, max_length=32)


def build_action(
    label: str,
    kind: str,
    value: Optional[str] = None,
    url: Optional[str] = None,
    message: Optional[str] = None,
) -> Dict[str, str]:
    action = {
        'label': label,
        'kind': kind,
    }

    if value is not None:
        action['value'] = value
    if url is not None:
        action['url'] = url
    if message is not None:
        action['message'] = message

    return action


def build_chat_response(
    message: str,
    user_id: str,
    intent: str = 'unknown',
    actions: Optional[List[Dict[str, str]]] = None,
    workflow: Optional[str] = None,
) -> Dict[str, object]:
    response: Dict[str, object] = {
        'response': message,
        'user_id': user_id,
        'intent': intent,
    }

    if actions:
        response['actions'] = actions
    if workflow:
        response['workflow'] = workflow

    return response


def common_help_actions() -> List[Dict[str, str]]:
    return [
        build_action('Track by email', 'order_flow', value='track'),
        build_action('Track by order ID', 'message', message='track my order'),
        build_action('Refund help', 'message', message='refund help'),
        build_action('Check ticket status', 'message', message='check ticket status'),
        build_action('Talk to support', 'message', message='support'),
    ]


def store_response(user_message: str, response: Dict[str, object]) -> Dict[str, object]:
    save_conversation(user_message, str(response['response']))
    return response


def format_support_request_status(request_id: str) -> Optional[str]:
    request = get_support_request_by_request_id(request_id)
    if not request:
        return None

    order_details = (
        f" Linked order: {request['order_id']}."
        if request['order_id']
        else ''
    )
    return (
        f"Ticket {request['request_id']} is currently '{request['status']}'. "
        f"Category: {request['category']}. Submitted on {request['created_at'][:10]}.{order_details}"
    )


def get_status_color(status: str) -> str:
    if status == 'Delivered':
        return '#16a34a'
    if status == 'Out for Delivery':
        return '#ca8a04'
    if status == 'Cancelled':
        return '#dc2626'
    return '#2563eb'


def render_order_page(
    title: str,
    heading: str,
    email: str,
    order_cards: str,
    extra_script: str = '',
) -> HTMLResponse:
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <link rel="stylesheet" href="/static/style.css">
    </head>
    <body>
        <header class="navbar">
            <div class="logo">Nufoods</div>
            <nav>
                <a href="/">Home</a>
                <a href="/help" class="active">Help Center</a>
                <a href="mailto:support@nufoods.com">Contact</a>
            </nav>
        </header>

        <section class="help-hero">
            <div class="help-hero-card">
                <h1>{heading}</h1>
                <p>Orders for: <strong>{email}</strong></p>
                {order_cards}
                <div class="help-hero-actions" style="margin-top: 20px;">
                    <button class="help-hero-btn" onclick="window.history.back()">Back to Help</button>
                    <a class="help-hero-link" href="mailto:support@nufoods.com">Need More Help?</a>
                </div>
            </div>
        </section>

        <footer class="help-footer">
            <p>Need more help? Chat with our assistant or email support@nufoods.com for direct assistance.</p>
        </footer>

        {extra_script}
        <script src="/static/script.js"></script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


# -----------------------------
# Chat Endpoint
# -----------------------------
@app.post('/chat')
async def chat(req: ChatRequest):
    raw_message = req.message.strip()
    message = raw_message.lower()
    session = CHAT_SESSIONS.setdefault(req.user_id, {})
    support_ticket_token = next(
        (token.upper() for token in raw_message.split() if token.upper().startswith('HC-')),
        None,
    )
    workflow_override = any(
        keyword in message
        for keyword in [
            'cancel',
            'track',
            'status',
            'where is my order',
            'payment',
            'card',
            'upi',
            'wallet',
            'refund',
            'money back',
            'return',
            'promo',
            'offer',
            'ticket',
            'request status',
            'skip delivery',
            'reschedule',
            'late',
            'delivery issue',
        ]
    )

    if message in {'menu', 'start over', 'reset', 'main menu'}:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'You can choose a workflow below or type a question about orders, refunds, payments, or delivery help.',
                req.user_id,
                intent='menu',
                actions=common_help_actions(),
            ),
        )

    if session.get('state') == 'awaiting_order_id' and not (workflow_override or message.isdigit()):
        return store_response(
            raw_message,
            build_chat_response(
                'Please enter a numeric order ID, such as 123. If you prefer, you can use the guided options below.',
                req.user_id,
                intent='order_status',
                actions=[
                    build_action('Track by email', 'order_flow', value='track'),
                    build_action('Cancel an order', 'order_flow', value='cancel'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='track',
            ),
        )

    if session.get('state') == 'awaiting_support_message' and not (workflow_override or message.isdigit()):
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                f'Thanks for sharing the issue: "{raw_message}". For the fastest follow-up, please use one of the support options below.',
                req.user_id,
                intent='support',
                actions=[
                    build_action('Report an order issue', 'order_flow', value='issue'),
                    build_action('Email support', 'link', url='mailto:support@nufoods.com'),
                    build_action('Call support', 'link', url='tel:+919999999999'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='support',
            ),
        )

    if message.isdigit():
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                f"Order ID {message}\n{get_order_status(message)}",
                req.user_id,
                intent='order_status',
                actions=[
                    build_action('Track another order', 'message', message='track my order'),
                    build_action('Cancel an order', 'order_flow', value='cancel'),
                    build_action('Report an issue', 'order_flow', value='issue'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='track',
            ),
        )

    if 'cancel' in message:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'I can help you cancel an eligible order. Open the guided cancellation flow below to view your orders by email.',
                req.user_id,
                intent='cancel_order',
                actions=[
                    build_action('Cancel an order', 'order_flow', value='cancel'),
                    build_action('Track my orders', 'order_flow', value='track'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='cancel',
            ),
        )

    if 'track' in message or 'status' in message or 'where is my order' in message:
        session['state'] = 'awaiting_order_id'
        return store_response(
            raw_message,
            build_chat_response(
                'I can help with order updates. Type your order ID here, or choose one of the guided order workflows below.',
                req.user_id,
                intent='order_status',
                actions=[
                    build_action('Track by email', 'order_flow', value='track'),
                    build_action('Cancel an order', 'order_flow', value='cancel'),
                    build_action('Report an issue', 'order_flow', value='issue'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='track',
            ),
        )

    if 'payment' in message or 'card' in message or 'upi' in message or 'wallet' in message:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'You can update cards, UPI, or wallet details from account settings. If a payment failed, try another payment method or contact support.',
                req.user_id,
                intent='payment',
                actions=[
                    build_action('Open payment help', 'help_topic', value='payment'),
                    build_action('Email support', 'link', url='mailto:support@nufoods.com'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='payment',
            ),
        )

    if 'promo' in message or 'offer' in message or 'discount' in message:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'Current offers include Weekend Feast at 25% off, a Chef Special dessert bundle, and Midnight Munch late-night rewards.',
                req.user_id,
                intent='offers',
                actions=[
                    build_action('Open promo help', 'help_topic', value='promo'),
                    build_action('Track my orders', 'order_flow', value='track'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='offers',
            ),
        )

    if 'refund' in message or 'money back' in message or 'return' in message:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'Refunds are reviewed after we verify the order details. Approved refunds are usually processed within 2-3 business days.',
                req.user_id,
                intent='refund',
                actions=[
                    build_action('Report an order issue', 'order_flow', value='issue'),
                    build_action('Track my orders', 'order_flow', value='track'),
                    build_action('Email support', 'link', url='mailto:support@nufoods.com'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='refund',
            ),
        )

    if support_ticket_token and ('ticket' in message or 'request status' in message or 'status' in message):
        session.clear()
        status_message = format_support_request_status(support_ticket_token)
        if not status_message:
            status_message = (
                f'I could not find ticket {support_ticket_token}. '
                'Please check the ID and try again, or submit a new support request.'
            )

        return store_response(
            raw_message,
            build_chat_response(
                status_message,
                req.user_id,
                intent='support_status',
                actions=[
                    build_action('Submit support request', 'link', url='/help?topic=support-status'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='support_status',
            ),
        )

    if 'ticket status' in message or 'check ticket status' in message or 'request status' in message:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'Send your support ticket ID in the format HC-1234ABCD and I will check its current status.',
                req.user_id,
                intent='support_status',
                actions=[
                    build_action('Open help center', 'link', url='/help?topic=support-status'),
                    build_action('Submit support request', 'message', message='support'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='support_status',
            ),
        )

    if 'skip delivery' in message or 'reschedule' in message or 'late' in message or 'delivery issue' in message:
        session.clear()
        return store_response(
            raw_message,
            build_chat_response(
                'For skipping, rescheduling, or late-delivery questions, contact support quickly so the team can check restaurant and driver status in time.',
                req.user_id,
                intent='delivery_support',
                actions=[
                    build_action('Track my orders', 'order_flow', value='track'),
                    build_action('Email support', 'link', url='mailto:support@nufoods.com'),
                    build_action('Call support', 'link', url='tel:+919999999999'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='delivery_support',
            ),
        )

    if 'support' in message or 'help' in message or 'issue' in message or 'problem' in message:
        session['state'] = 'awaiting_support_message'
        return store_response(
            raw_message,
            build_chat_response(
                'Tell me briefly what went wrong, or choose one of the support actions below.',
                req.user_id,
                intent='support',
                actions=[
                    build_action('Report an order issue', 'order_flow', value='issue'),
                    build_action('Email support', 'link', url='mailto:support@nufoods.com'),
                    build_action('Call support', 'link', url='tel:+919999999999'),
                    build_action('Main menu', 'menu'),
                ],
                workflow='support',
            ),
        )

    session.clear()
    return store_response(
        raw_message,
        build_chat_response(
            'I can help with order tracking, payments, refunds, delivery support, and general help.',
            req.user_id,
            intent='help',
            actions=common_help_actions(),
        ),
    )


# -----------------------------
# Order APIs
# -----------------------------
@app.post('/api/order/track')
async def api_order_track(payload: OrderRequest):
    return {'message': get_order_status(payload.order_id)}


@app.post('/api/order/cancel')
async def api_order_cancel(payload: OrderRequest):
    return {'message': cancel_existing_order(payload.order_id)}


@app.post('/api/order/report')
async def api_order_report(payload: OrderReportRequest):
    return {'message': report_order_issue(payload.order_id, payload.issue)}


# -----------------------------
# Subscribe Endpoint
# -----------------------------
@app.post('/subscribe')
async def subscribe(payload: SubscribeRequest):
    created = save_subscriber_email(payload.email)
    if created:
        return {'message': f'{payload.email} has been subscribed successfully.'}
    return {'message': f'{payload.email} is already subscribed to Nufoods updates.'}


@app.get('/api/help/overview')
def api_help_overview():
    return get_help_center_overview()


@app.post('/api/help/feedback')
async def api_help_feedback(payload: HelpFeedbackPayload):
    save_help_topic_feedback(payload.topic, payload.helpful, payload.session_id)
    return {'message': 'Feedback saved successfully.'}


@app.post('/api/support/request')
async def api_support_request(payload: SupportRequestPayload):
    support_request = create_support_request(
        category=payload.category.strip(),
        email=payload.email,
        message=payload.message.strip(),
        order_id=payload.order_id.strip() if payload.order_id else None,
    )
    return {
        'message': 'Your request has been submitted successfully.',
        'request_id': support_request['request_id'],
        'status': support_request['status'],
    }


@app.post('/api/support/status')
async def api_support_status(payload: SupportStatusLookupPayload):
    support_request = get_support_request_by_request_id(payload.request_id.strip())
    if not support_request:
        raise HTTPException(status_code=404, detail='Support request not found')

    return {
        'request_id': support_request['request_id'],
        'status': support_request['status'],
        'category': support_request['category'],
        'order_id': support_request['order_id'],
        'created_at': support_request['created_at'],
        'message': support_request['message'],
    }


# -----------------------------
# Static Frontend Routes
# -----------------------------
@app.get('/')
def home():
    index_file = FRONTEND_DIR / 'index.html'
    if not index_file.exists():
        raise HTTPException(status_code=404, detail='Homepage not found')
    return FileResponse(index_file)


@app.get('/help')
def help_page():
    help_file = FRONTEND_DIR / 'help.html'
    if not help_file.exists():
        raise HTTPException(status_code=404, detail='Help page not found')
    return FileResponse(help_file)


@app.get('/track-orders')
def track_orders_page(request: Request, email: str = Query(...)):
    del request
    capture_track_order_email(email)
    orders = get_orders_by_email(email)
    order_cards = ''

    if orders:
        for order in orders:
            issue_html = ''
            if order['reported_issue']:
                issue_html = f"<p><strong>Issue Reported:</strong> {order['reported_issue']}</p>"

            order_cards += f"""
            <div class="order-card" style="border: 1px solid #e5e7eb; border-radius: 12px; padding: 20px; margin: 10px 0; background: white;">
                <h3>Order #{order['order_id']} - {order['product']}</h3>
                <p><strong>Status:</strong> <span style="color: {get_status_color(order['status'])};">{order['status']}</span></p>
                <p><strong>Delivery Date:</strong> {order['delivery_date']}</p>
                <p><strong>Ordered on:</strong> {order['created_at'][:10]}</p>
                {issue_html}
            </div>
            """
    else:
        order_cards = '<p>No orders found for this email address.</p>'

    return render_order_page('Track Orders - Nufoods', 'Track Your Orders', email, order_cards)


@app.get('/cancel-orders')
def cancel_orders_page(request: Request, email: str = Query(...)):
    del request
    orders = get_orders_by_email(email)
    order_cards = ''

    if orders:
        for order in orders:
            if order['status'] not in ['Delivered', 'Cancelled']:
                cancel_button = (
                    f"<button onclick=\"cancelOrder('{order['order_id']}')\" "
                    "style=\"background: #dc2626; color: white; border: none; padding: 8px 16px; "
                    "border-radius: 6px; cursor: pointer; margin-top: 10px;\">Cancel This Order</button>"
                )
            else:
                cancel_button = '<p style="color: #6b7280; font-style: italic;">This order cannot be cancelled.</p>'

            order_cards += f"""
            <div class="order-card" style="border: 1px solid #e5e7eb; border-radius: 12px; padding: 20px; margin: 10px 0; background: white;">
                <h3>Order #{order['order_id']} - {order['product']}</h3>
                <p><strong>Status:</strong> <span style="color: {get_status_color(order['status'])};">{order['status']}</span></p>
                <p><strong>Delivery Date:</strong> {order['delivery_date']}</p>
                <p><strong>Ordered on:</strong> {order['created_at'][:10]}</p>
                {cancel_button}
            </div>
            """
    else:
        order_cards = '<p>No orders found for this email address.</p>'

    extra_script = """
    <script>
        function cancelOrder(orderId) {
            if (confirm('Are you sure you want to cancel order #' + orderId + '?')) {
                fetch('/api/order/cancel', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({order_id: orderId})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message);
                    location.reload();
                })
                .catch(() => {
                    alert('Error cancelling order. Please try again.');
                });
            }
        }
    </script>
    """
    return render_order_page('Cancel Orders - Nufoods', 'Cancel Your Orders', email, order_cards, extra_script)


@app.get('/report-orders')
def report_orders_page(request: Request, email: str = Query(...)):
    del request
    orders = get_orders_by_email(email)
    order_cards = ''

    if orders:
        for order in orders:
            issue_html = ''
            if order['reported_issue']:
                issue_html = f"<p><strong>Previous Issue:</strong> {order['reported_issue']}</p>"

            order_cards += f"""
            <div class="order-card" style="border: 1px solid #e5e7eb; border-radius: 12px; padding: 20px; margin: 10px 0; background: white;">
                <h3>Order #{order['order_id']} - {order['product']}</h3>
                <p><strong>Status:</strong> <span style="color: {get_status_color(order['status'])};">{order['status']}</span></p>
                <p><strong>Delivery Date:</strong> {order['delivery_date']}</p>
                <p><strong>Ordered on:</strong> {order['created_at'][:10]}</p>
                {issue_html}
                <div style="margin-top: 15px;">
                    <textarea id="issue-{order['order_id']}" placeholder="Describe the issue with this order..." rows="3" style="width: 100%; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; margin-bottom: 10px;"></textarea>
                    <button onclick="reportIssue('{order['order_id']}')" style="background: #dc2626; color: white; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer;">Report Issue</button>
                </div>
            </div>
            """
    else:
        order_cards = '<p>No orders found for this email address.</p>'

    extra_script = """
    <script>
        function reportIssue(orderId) {
            const issueText = document.getElementById('issue-' + orderId).value.trim();
            if (!issueText) {
                alert('Please describe the issue before reporting.');
                return;
            }

            fetch('/api/order/report', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({order_id: orderId, issue: issueText})
            })
            .then(response => response.json())
            .then(data => {
                alert(data.message);
                location.reload();
            })
            .catch(() => {
                alert('Error reporting issue. Please try again.');
            });
        }
    </script>
    """
    return render_order_page('Report Issues - Nufoods', 'Report Order Issues', email, order_cards, extra_script)


@app.get('/api/help')
def api_help():
    return {'message': 'Use the /chat endpoint to interact with the chatbot.'}


@app.get('/health')
def healthcheck():
    return {'status': 'ok'}


if __name__ == '__main__':
    import uvicorn

    uvicorn.run('main:app', host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
