"""Light spintax for A/B body variants (Smartlead-style)."""

from __future__ import annotations

import random
import re
from typing import Optional

_SPINTAX = re.compile(r"\{([^{}]+)\}")


def expand_spintax(text: str, *, seed: Optional[int] = None) -> str:
    rng = random.Random(seed) if seed is not None else random

    def pick(match: re.Match) -> str:
        options = [o.strip() for o in match.group(1).split("|") if o.strip()]
        return rng.choice(options) if options else match.group(0)

    out = text
    for _ in range(10):
        new = _SPINTAX.sub(pick, out)
        if new == out:
            break
        out = new
    return out
