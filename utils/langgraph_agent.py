from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from config import get_settings
from utils.order_service import get_order_status

settings = get_settings()


def get_agent():
    if not settings.OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not configured.")

    llm = ChatOpenAI(
        model="openai/gpt-4o-mini",
        api_key=settings.OPENROUTER_API_KEY,
        base_url=settings.OPENROUTER_BASE_URL,
        temperature=0
    )

    return create_react_agent(llm, tools)


@tool
def track_order_tool(order_id: str):
    """Track the delivery status of an order using order ID"""
    return get_order_status(order_id)


tools = [track_order_tool]


def run_agent(user_message):
    agent = get_agent()

    response = agent.invoke(
        {"messages": [("user", user_message)]}
    )

    return response["messages"][-1].content
