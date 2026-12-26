# vendor_shims

A minimal, pure-Python, httpx-backed stand-in for the two third-party
packages the real `zcatalyst-sdk` imports (`requests` and
`urllib3.util.retry`), so the deploy package can vendor the *real* SDK
(for genuine Catalyst Data Store persistence) without also vendoring
`requests`+`urllib3`+`certifi`+`charset_normalizer`+`idna` (~425KB
compressed) -- which would blow the 3.8MB deploy-upload size cap.

Implements only the exact surface `zcatalyst-sdk==1.6.0`'s
`_http_client.py` uses (verified against its installed source, and
exercised end-to-end in `tests/test_catalyst_shim.py` against a real local
HTTP server, through the real SDK's own `HttpClient`/`AuthorizedHttpClient`
classes -- not just assumed to work from reading the source).

Do not use this as a general-purpose `requests` replacement; it is scoped
to this one vendored dependency.

At deploy time, these two top-level packages (`requests/`, `urllib3/`) are
copied into the deploy root alongside the real `zcatalyst_sdk` package, so
`import requests` / `from urllib3.util import retry` resolve to these
instead of (absent) real packages.
