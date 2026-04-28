from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from utils.order_service import get_order_status


llm = ChatOpenAI(
    model="openai/gpt-4o-mini",
    api_key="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",
    base_url="https://openrouter.ai/api/v1",
    temperature=0
)


@tool
def track_order_tool(order_id: str):
    """Track the delivery status of an order using order ID"""
    return get_order_status(order_id)


tools = [track_order_tool]

agent = create_react_agent(llm, tools)


def run_agent(user_message):

    response = agent.invoke(
        {"messages": [("user", user_message)]}
    )

    return response["messages"][-1].content