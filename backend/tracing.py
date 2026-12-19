import os

try:
    from langfuse import observe as _observe
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False


def traced(name: str):
    """Trace a LangGraph node with Langfuse when it is configured.

    Local/demo runs have no Langfuse account, so this stays a no-op unless
    LANGFUSE_PUBLIC_KEY is set - the nodes are instrumented either way,
    tracing just activates when the env vars are provided (e.g. in a
    deployed environment). This lets node-level latency and token usage
    be inspected per run instead of only guessed at from print() logs.
    """
    if LANGFUSE_AVAILABLE and os.getenv("LANGFUSE_PUBLIC_KEY"):
        return _observe(name=name)

    def noop_decorator(func):
        return func

    return noop_decorator
