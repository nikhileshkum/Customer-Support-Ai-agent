from utils.langgraph_rag import retrieve_context
from utils.llm import llm


def generate_answer(question: str):
    try:
        # Get context from vector search
        context = retrieve_context(question)

        prompt = f"""
Company Context:
{context}

User Question:
{question}

Answer ONLY using the company context above.
"""

        answer = llm(prompt)

        return answer

    except Exception as e:
        print("RAG ERROR:", e)
        return "Something went wrong. Please try again."