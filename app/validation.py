"""A minimal email type, in place of pydantic's EmailStr.

pydantic.EmailStr requires the `email-validator` package, which pulls in
dnspython (DNS-based deliverability checks). That's a reasonable
dependency in general, but it's dead weight here: AppSail deployments
for this project are uploaded through a browser tool with a hard
3.8 MB size cap, and dnspython alone added ~330 KB compressed. A plain
regex is enough for "is this a plausible email address" -- the real
check (does the address work) happens when the user actually receives
mail there, which this app never sends anyway (no password-recovery
emails; see README).
"""
import re

from pydantic import AfterValidator
from typing import Annotated

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    if not _EMAIL_RE.match(value):
        raise ValueError("not a valid email address")
    return value.lower()


Email = Annotated[str, AfterValidator(_validate_email)]
