from sentence_transformers import SentenceTransformer, util
import json
import os

# Load model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Correct path to faqs.json
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAQ_PATH = os.path.join(BASE_DIR, "data", "faqs.json")

with open(FAQ_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

questions = [item["question"] for item in data]
answers = [item["answer"] for item in data]

embeddings = model.encode(questions)


def search_vector(query: str):

    query_embedding = model.encode(query)

    scores = util.cos_sim(query_embedding, embeddings)[0]

    results = []

    for i, score in enumerate(scores):

        if score > 0.3:
            results.append(answers[i])

    return results
    return results