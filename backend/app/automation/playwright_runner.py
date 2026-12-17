from dataclasses import dataclass
import ipaddress
import socket
from typing import List, Optional
from urllib.parse import urlsplit

CAPTCHA_OR_AUTH_MARKERS = (
    "captcha",
    "recaptcha",
    "hcaptcha",
    "turnstile",
    "verify you are human",
    "sign in to continue",
    "log in to apply",
    "two-factor",
    "mfa",
)


@dataclass
class DetectedField:
    field_name: str
    field_label: str
    field_type: str
    is_required: bool


@dataclass
class InspectionResult:
    paused: bool
    pause_reason: Optional[str]
    fields: List[DetectedField]


def _is_public_http_url(url: str) -> bool:
    """Reject non-web schemes, credentials, unusual ports, and non-public destinations."""
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        if parsed.username or parsed.password:
            return False
        if parsed.port not in (None, 80, 443):
            return False
        host = parsed.hostname.rstrip(".").lower()
        if host in {"localhost", "metadata.google.internal"} or host.endswith(".localhost"):
            return False
        try:
            addresses = {ipaddress.ip_address(host)}
        except ValueError:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
            }
        return bool(addresses) and all(address.is_global for address in addresses)
    except (ValueError, OSError):
        return False


def _is_public_http_url(url: str) -> bool:
    """Reject non-web schemes, credentials, unusual ports, and non-public destinations."""
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        if parsed.username or parsed.password or parsed.port not in (None, 80, 443):
            return False
        host = parsed.hostname.rstrip(".").lower()
        if host == "localhost" or host.endswith(".localhost"):
            return False
        try:
            addresses = {ipaddress.ip_address(host)}
        except ValueError:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(
                    host, parsed.port or (443 if parsed.scheme == "https" else 80),
                    type=socket.SOCK_STREAM,
                )
            }
        return bool(addresses) and all(address.is_global for address in addresses)
    except (ValueError, OSError):
        return False


async def inspect_application_form(url: str) -> InspectionResult:
    """Open an application URL with Playwright, check for safety gates, and detect form fields.

    Never bypasses CAPTCHA, MFA, or login walls.
    """
    if not _is_public_http_url(url):
        return InspectionResult(
            paused=True,
            pause_reason="Application URL is not a permitted public HTTP(S) destination.",
            fields=[],
        )

    if not _is_public_http_url(url):
        return InspectionResult(True, "Application URL is not a permitted public HTTP(S) destination.", [])

    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:
        return InspectionResult(
            paused=True,
            pause_reason=f"Playwright is not installed: {exc}",
            fields=[],
        )

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                async def guard_request(route):
                    if _is_public_http_url(route.request.url):
                        await route.continue_()
                    else:
                        await route.abort()
                await page.route("**/*", guard_request)
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                if not _is_public_http_url(page.url):
                    return InspectionResult(
                        paused=True,
                        pause_reason="Navigation reached a non-public or unsupported destination.",
                        fields=[],
                    )
                body_text = (await page.inner_text("body")).lower()
    
                for marker in CAPTCHA_OR_AUTH_MARKERS:
                    if marker in body_text:
                        return InspectionResult(
                            paused=True,
                            pause_reason=f"Detected '{marker}' gate. Manual intervention required.",
                            fields=[],
                        )
    
                raw_fields = await page.evaluate(
                    """() => {
                        const els = Array.from(document.querySelectorAll('input, textarea, select'));
                        return els.slice(0, 40).map((el, idx) => ({
                            name: el.getAttribute('name') || el.getAttribute('id') || `field_${idx}`,
                            label: el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || `Field ${idx + 1}`,
                            type: el.tagName.toLowerCase() === 'textarea' ? 'textarea' : (el.getAttribute('type') || 'text'),
                            required: el.hasAttribute('required')
                        })).filter(f => f.type !== 'hidden' && f.type !== 'submit');
                    }"""
                )
    
                fields = [
                    DetectedField(
                        field_name=f["name"][:255],
                        field_label=f["label"][:255],
                        field_type=f["type"][:64],
                        is_required=bool(f["required"]),
                    )
                    for f in raw_fields
                ]
                return InspectionResult(paused=False, pause_reason=None, fields=fields)
            except Exception as exc:
                return InspectionResult(
                    paused=True,
                    pause_reason=f"Form inspection paused: {exc}",
                    fields=[],
                )
                finally:
                await browser.close()
    except Exception as exc:
        return InspectionResult(
            paused=True,
            pause_reason=f"Browser inspection could not continue safely: {exc}",
            fields=[],
        )
