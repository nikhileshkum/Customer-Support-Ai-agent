def predict_intent(text):

    text = text.lower()

    if "track" in text:
        return "order_status"

    elif "refund" in text:
        return "refund_request"

    elif "cancel" in text:
        return "cancellation"

    elif "hello" in text or "hi" in text:
        return "greeting"

    else:
        return "unknown"