"""Minimal stand-in package. Only urllib3.util.retry.Retry is imported
anywhere in zcatalyst-sdk (verified: one import site, _http_client.py's
`from urllib3.util import retry`), and that class is a no-op in this shim
(see urllib3/util/retry.py)."""
