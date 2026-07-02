"""
The API way: YOU know the endpoint and hardcode the call.

Deterministic and simple — but the caller must know, in advance, exactly what to
call. Add a new capability tomorrow and this file needs new code. Contrast with
client.py, where the tool is discovered at runtime.
"""

POLICIES = {
    "cancellation": "Cancellation requires at least 14 days notice before the next billing date.",
    "refunds": "Refunds are available within 30 days of purchase for annual plans; monthly plans are non-refundable once the cycle starts.",
    "downgrades": "Downgrades take effect at the start of the next billing cycle; no partial refunds.",
}


def lookup_policy(topic: str) -> str:
    """Imagine this is GET /policies/{topic} — a fixed endpoint you integrate against."""
    return POLICIES.get(topic.lower().strip(), "No policy found for that topic.")


if __name__ == "__main__":
    # The caller hardcodes the topic — it already knows this endpoint exists.
    print("The API way (hardcoded call):")
    print("  lookup_policy('cancellation') ->", lookup_policy("cancellation"))
