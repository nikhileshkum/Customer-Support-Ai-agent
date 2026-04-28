from typing import TypedDict, List
from langgraph.graph import StateGraph

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

from utils.llm import llm


# --------------------------------
# Load Company Knowledge
# --------------------------------

loader = TextLoader("data/roots.txt", encoding="utf-8")
documents = loader.load()

splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50
)

docs = splitter.split_documents(documents)

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = FAISS.from_documents(docs, embeddings)

retriever = vectorstore.as_retriever(search_kwargs={"k": 3})


# --------------------------------
# LangGraph State
# --------------------------------

class GraphState(TypedDict):
    question: str
    context: str
    answer: str
    chat_history: List[str]


# --------------------------------
# Retrieve Context
# --------------------------------

def retrieve(state: GraphState):

    question = state["question"]

    docs = retriever.invoke(question)

    context = "\n\n".join([doc.page_content for doc in docs])

    return {
        "context": context
    }


# --------------------------------
# Generate Answer
# --------------------------------

def generate(state: GraphState):

    question = state["question"]
    context = state["context"]
    history = state.get("chat_history", [])

    prompt = f"""
You are the official AI assistant of Roots Infosoft Technology Pvt Ltd located in Madhapur, Hyderabad.

STRICT RULES:
1. Answer ONLY using the provided company context.
2. Do NOT add external knowledge.
3. Do NOT invent services or technologies.
4. If the answer is not in the context say:
"I'm sorry, I can only provide information available about Roots Infosoft Technology Pvt Ltd."

Conversation History:
{history}

Company Context:
{context}

User Question:
{question}

Answer:
"""

    response = llm(prompt)

    history.append(f"User: {question}")
    history.append(f"Assistant: {response}")

    return {
        "answer": response,
        "chat_history": history
    }


# --------------------------------
# Build LangGraph Pipeline
# --------------------------------

builder = StateGraph(GraphState)

builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)

builder.set_entry_point("retrieve")

builder.add_edge("retrieve", "generate")

rag_graph = builder.compile()


# --------------------------------
# Public Function
# --------------------------------

def generate_answer(question: str):

    result = rag_graph.invoke({
        "question": question,
        "chat_history": []
    })

    return result["answer"]