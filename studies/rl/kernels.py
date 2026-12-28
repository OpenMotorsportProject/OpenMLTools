"""Integer illustrations in catalog order. Nonterminal targets use gamma = 1."""


def evaluate(x):
    a, b, c, d = x
    if any(not -128 <= v <= 127 for v in x):
        raise ValueError("expected signed bytes")
    ratio = abs(a)
    clipped = min(12, max(8, ratio))
    return (
        a + c + b,
        c + max(b, d),
        min(ratio * b, clipped * b),
        d * (c + b - a),
        c + min(b, d) - a,
        c + min(b, d),
    )
