# Backward-compatibility alias: re-export from backend.core.security
from backend.core.security import hash_password, verify_password

__all__ = ["hash_password", "verify_password"]
