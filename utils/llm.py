import requests

from config import get_settings

settings = get_settings()

URL = f"{settings.OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"


SYSTEM_PROMPT = """
You are the official AI assistant of Roots Infosoft Technology Pvt Ltd located in Madhapur, Hyderabad.

Your job is to answer questions ONLY using the provided company context.

STRICT RULES:
1. Use ONLY the information provided in the context.
2. Do NOT add new services, technologies, or information that is not in the context.
3. If the answer is not found in the context, respond with:
   "I'm sorry, I can only provide information available about Roots Infosoft Technology Pvt Ltd."
4. Do not guess or generate extra information.
5. Be professional and concise.

Important:
Never mention services that are not listed in the company knowledge.
"""

def llm(prompt):
    if not settings.OPENROUTER_API_KEY:
        return "The AI knowledge service is not configured yet."

    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2
    }

    response = requests.post(URL, headers=headers, json=payload)

    data = response.json()

    print("LLM RESPONSE:", data)

    if "choices" in data:
        return data["choices"][0]["message"]["content"]

    return "Sorry, I couldn't generate a response."
