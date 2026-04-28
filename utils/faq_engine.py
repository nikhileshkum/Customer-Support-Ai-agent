import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAQ_PATH = os.path.join(BASE_DIR, "data", "faqs.json")

with open(FAQ_PATH, "r", encoding="utf-8") as f:
    faq_data = json.load(f)


def search_faq(query: str):

    results = []

    for item in faq_data:

        if query.lower() in item["question"].lower():

            results.append(item["answer"])

    return results