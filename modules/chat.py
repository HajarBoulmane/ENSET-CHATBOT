from modules.metrics import generate_response


def chat_with_model(model, messages, options):
    return generate_response(
        model=model,
        messages=messages,
        options=options
    )
