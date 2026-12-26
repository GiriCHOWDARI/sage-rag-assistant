class HTTPAdapter:
    """No-op stand-in for requests.adapters.HTTPAdapter. zcatalyst-sdk only
    ever constructs this (with max_retries=<a urllib3 Retry object>) and
    passes it to session.mount(), which itself no-ops in this shim -- see
    requests/__init__.py's _Session.mount. Never used for anything else."""

    def __init__(self, *args, **kwargs):
        pass
