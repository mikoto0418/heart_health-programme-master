from flask_jwt_extended import get_jwt_identity


def get_current_user_id() -> int:
    """Return the numeric user id stored in JWT tokens."""
    identity = get_jwt_identity()
    if isinstance(identity, int):
        return identity
    return int(identity)
