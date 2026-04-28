

from sentence_transformers import CrossEncoder

# Load reranker model
model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


def reranker(query, docs):

    if not docs:
        return docs

    pairs = [[query, doc] for doc in docs]

    scores = model.predict(pairs)

    scored_docs = list(zip(docs, scores))

    ranked = sorted(scored_docs, key=lambda x: x[1], reverse=True)

    return [doc for doc, score in ranked]