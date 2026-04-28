import re

def extract_entities(text):

    entities = {
        "order_id": None
    }

    match = re.search(r"\b\d{2,6}\b", text)

    if match:
        entities["order_id"] = match.group()

    return entities