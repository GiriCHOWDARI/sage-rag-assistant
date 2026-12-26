"""Minimal requests-API-compatible shim backed by httpx, so the real
zcatalyst-sdk package can run without vendoring requests+urllib3+certifi+
charset_normalizer+idna (~425KB), which would blow the deploy's 3.8MB cap.

Implements only the surface zcatalyst-sdk's _http_client.py actually uses
(verified against the installed zcatalyst-sdk==1.6.0 source): session(),
session().mount(prefix, adapter) (no-op), session().request(method, url,
**kwargs) -> an httpx.Response, and session().close(). httpx.Response
already exposes .status_code/.headers/.json()/.content with the same
semantics zcatalyst-sdk's DefaultHttpResponse wrapper relies on, so no
response-wrapper class is needed. NOT a general-purpose requests
replacement -- do not use this for anything outside the vendored SDK.
"""
import httpx

from .adapters import HTTPAdapter  # noqa: F401  (re-exported: requests.adapters.HTTPAdapter)


class RequestException(Exception):
    """Stand-in for requests.exceptions.RequestException. zcatalyst-sdk never
    catches this type in the code paths this shim serves (verified), so its
    only job is to exist as an importable, raisable name."""


class _Session:
    def __init__(self):
        self._client = httpx.Client()

    def mount(self, prefix, adapter):
        # The real HTTPAdapter configures connection-pool retry behavior via
        # a urllib3.util.retry.Retry object. httpx has its own pooling, and
        # zcatalyst-sdk only ever constructs that Retry object and hands it
        # here -- never introspects or reuses it elsewhere. Safe to discard.
        pass

    def request(self, method, url, **kwargs):
        timeout = kwargs.pop("timeout", None)
        if isinstance(timeout, tuple):
            connect, read = timeout
            kwargs["timeout"] = httpx.Timeout(read, connect=connect)
        elif timeout is not None:
            kwargs["timeout"] = timeout
        try:
            return self._client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise RequestException(str(exc)) from exc

    def close(self):
        self._client.close()


def session():
    return _Session()


# requests.Response is used only as a type hint in zcatalyst-sdk
# (DefaultHttpResponse.__init__), never isinstance-checked -- this alias
# is enough, and httpx.Response already has the attributes that code reads.
Response = httpx.Response
