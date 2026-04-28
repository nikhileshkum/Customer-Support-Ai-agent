import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOTS_FILE = os.path.join(BASE_DIR, "roots.txt")   # important


def hybrid_search(query: str):

    docs = []

    if os.path.exists(ROOTS_FILE):

        with open(ROOTS_FILE, "r", encoding="utf-8") as f:

            text = f.read()

            chunks = text.split("\n\n")

            for chunk in chunks:

                docs.append({
                    "content": chunk
                })

    return docs