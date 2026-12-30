"""The single emotion list (architecture 3.3). System prompt and MCP tool definitions use this list.

Until the expression policy exists this module is the source of truth.
"""

from __future__ import annotations

from enum import Enum


class Emotion(str, Enum):
    JOY = "joy"
    SADNESS = "sadness"
    CURIOSITY = "curiosity"
    HESITATION = "hesitation"
    NEUTRAL = "neutral"


EMOTIONS: tuple[str, ...] = tuple(e.value for e in Emotion)
