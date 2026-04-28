from utils.order_service import get_order_status
from utils.langgraph_rag import generate_answer


def track_order_tool(order_id: str):

    return get_order_status(order_id)


def refund_tool(order_id: str):

    return f"Refund request for order {order_id} has been initiated. Processing will take 3-5 business days."


def complaint_tool(order_id: str):

    return f"We are sorry your product from order {order_id} was damaged. Please upload a picture of the damaged product so we can process replacement or refund."


def product_search_tool(query: str):

    return f"Here are some products related to '{query}'. Please visit our catalog to view available products."


def rag_tool(query: str):

    return generate_answer(query)