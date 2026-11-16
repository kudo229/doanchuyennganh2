# Backward-compatibility alias: re-export from backend.models
from backend.models import User, Meeting, TranscriptSegment, ActionItem

__all__ = ["User", "Meeting", "TranscriptSegment", "ActionItem"]
