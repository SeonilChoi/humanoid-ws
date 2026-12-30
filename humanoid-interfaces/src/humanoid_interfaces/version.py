"""Message definition version (interfaces.md ch.1).

Minor: only new messages/topics and use of reserved enum values.
Major: any change to an existing message's fields.
"""

from __future__ import annotations

MAJOR = 1
MINOR = 1  # 1: Speech
VERSION = (MAJOR, MINOR)


def is_compatible(remote_major: int) -> bool:
    """Peers connect only when major versions match."""
    return remote_major == MAJOR
