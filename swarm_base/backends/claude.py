"""Claude backend for the coder swarm.

Needs `pip install anthropic` and credentials (ANTHROPIC_API_KEY, or a
profile from `ant auth login`). Every call is billed to your API account.
"""

MODEL = "claude-opus-5-5"


def make_generator(model: str = MODEL, effort: str = "high", max_tokens: int = 64000):
    """Return generate(prompt) -> str backed by Claude.

    Uses streaming (long code outputs), adaptive thinking, and server-side
    refusal fallbacks so a declined request is retried on another model.
    """
    import anthropic

    client = anthropic.Anthropic()

    def generate(prompt: str) -> str:
        with client.beta.messages.stream(
            model=model,
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            output_config={"effort": effort},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            message = stream.get_final_message()
        if message.stop_reason == "refusal":
            raise RuntimeError("model declined the request")
        return "".join(b.text for b in message.content if b.type == "text")

    return generate
