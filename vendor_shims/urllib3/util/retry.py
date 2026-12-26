class Retry:
    """No-op stand-in for urllib3.util.retry.Retry. zcatalyst-sdk constructs
    one (_http_client.py's DEFAULT_RETRY_CONFIG) purely to hand it to
    requests.adapters.HTTPAdapter(max_retries=...), which this shim's
    adapter discards entirely. Accepts and ignores whatever kwargs
    zcatalyst-sdk passes (connect=, read=, status=, status_forcelist=,
    raise_on_status=, backoff_factor=)."""

    def __init__(self, *args, **kwargs):
        pass
