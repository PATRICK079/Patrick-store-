import json
import logging
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import HTTPException

logger = logging.getLogger(__name__)


def send_verification_email(recipient: str, code: str, validity_minutes: int) -> None:
    api_key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("VERIFICATION_EMAIL_FROM")
    if not api_key or not sender:
        logger.error("Verification email delivery is not configured.")
        raise HTTPException(503, "Email delivery is temporarily unavailable.")

    payload = {
        "from": sender,
        "to": [recipient],
        "subject": "Verify your Patrick Store email",
        "text": (f"Your Patrick Store verification code is {code}.\n\n"
                 f"It expires in {validity_minutes} minutes. If you did not request this code, you can ignore this email."),
    }
    request = Request("https://api.resend.com/emails", data=json.dumps(payload).encode(), headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "PatrickStore/1.0",
    })
    try:
        with urlopen(request, timeout=8) as response:
            if not 200 <= response.status < 300:
                raise HTTPException(503, "Email delivery is temporarily unavailable.")
    except HTTPError as error:
        logger.warning("Verification email provider returned HTTP %s.", error.code)
        error.close()
        raise HTTPException(503, "Email delivery is temporarily unavailable.") from error
    except (URLError, OSError) as error:
        logger.warning("Verification email provider could not be reached.")
        raise HTTPException(503, "Email delivery is temporarily unavailable.") from error
