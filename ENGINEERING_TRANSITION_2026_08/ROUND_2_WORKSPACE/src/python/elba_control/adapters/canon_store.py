from .json_projection import JsonProjectionAdapter


class CanonStoreReadAdapter(JsonProjectionAdapter):
    """Read-only projection; Canon status still requires exact admission binding."""
