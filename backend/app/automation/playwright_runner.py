from dataclasses import dataclass, field
import ipaddress
import socket
from pathlib import Path
from typing import Dict, List, Optional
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


@dataclass
class FillResult:
    paused: bool
    pause_reason: Optional[str]
    filled_fields: List[str] = field(default_factory=list)
    attached_files: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def _is_public_http_url(url: str) -> bool:
    """Reject non-web schemes, credentials, unusual ports, and non-public destinations."""
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        if parsed.username or parsed.password or parsed.port not in (None, 80, 443):
            return False
        host = parsed.hostname.rstrip(".").lower()
        if host == "localhost" or host.endswith(".localhost") or host == "metadata.google.internal":
            return False
        try:
            addresses = {ipaddress.ip_address(host)}
        except ValueError:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(
                    host,
                    parsed.port or (443 if parsed.scheme == "https" else 80),
                    type=socket.SOCK_STREAM,
                )
            }
        return bool(addresses) and all(address.is_global for address in addresses)
    except (ValueError, OSError):
        return False


async def _guard_browser_requests(page) -> None:
    async def guard_request(route):
        request_url = route.request.url
        if request_url.startswith(("data:", "blob:", "about:")):
            await route.continue_()
        elif _is_public_http_url(request_url):
            await route.continue_()
        else:
            await route.abort()

    await page.route("**/*", guard_request)


async def _open_safe_page(browser, url: str):
    if not _is_public_http_url(url):
        raise ValueError("Application URL is not a permitted public HTTP(S) destination.")
    page = await browser.new_page()
    await _guard_browser_requests(page)
    await page.goto(url, wait_until="domcontentloaded", timeout=15000)
    if not _is_public_http_url(page.url):
        raise ValueError("Navigation reached a non-public destination.")
    return page


async def _has_auth_or_captcha_gate(page) -> Optional[str]:
    body_text = (await page.inner_text("body")).lower()
    for marker in CAPTCHA_OR_AUTH_MARKERS:
        if marker in body_text:
            return f"Detected '{marker}' gate. Manual intervention required."
    return None


async def inspect_application_form(url: str) -> InspectionResult:
    """Inspect a public application page without filling or submitting its form."""
    if not _is_public_http_url(url):
        return InspectionResult(
            paused=True,
            pause_reason="Application URL is not a permitted public HTTP(S) destination.",
            fields=[],
        )

    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return InspectionResult(
            paused=True,
            pause_reason="Playwright is not installed. Manual application is required.",
            fields=[],
        )

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await _open_safe_page(browser, url)
                gate = await _has_auth_or_captcha_gate(page)
                if gate:
                    return InspectionResult(paused=True, pause_reason=gate, fields=[])

                raw_fields = await page.evaluate(
                    """() => {
                        const els = Array.from(document.querySelectorAll('input, textarea, select'));
                        return els.slice(0, 40).map((el, idx) => ({
                            name: el.getAttribute('name') || el.getAttribute('id') || ('field_' + idx),
                            label: el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || ('Field ' + (idx + 1)),
                            type: el.tagName.toLowerCase() === 'select' ? 'select' : (el.tagName.toLowerCase() === 'textarea' ? 'textarea' : (el.getAttribute('type') || 'text')),
                            required: el.hasAttribute('required')
                        })).filter(f => f.type !== 'hidden' && f.type !== 'submit' && f.type !== 'button');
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
            finally:
                await browser.close()
    except Exception as exc:
        return InspectionResult(paused=True, pause_reason=f"Browser inspection paused safely: {exc}", fields=[])


async def fill_application_form(
    url: str,
    field_values: Dict[str, str],
    resume_path: Optional[Path] = None,
    cover_letter_path: Optional[Path] = None,
) -> FillResult:
    """Fill supported controls and attach approved documents; never click final submit."""
    if not _is_public_http_url(url):
        return FillResult(paused=True, pause_reason="Application URL is not a permitted public HTTP(S) destination.")

    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return FillResult(paused=True, pause_reason="Playwright is not installed. Manual application is required.")

    filled: List[str] = []
    attached: List[str] = []
    warnings: List[str] = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await _open_safe_page(browser, url)
                gate = await _has_auth_or_captcha_gate(page)
                if gate:
                    return FillResult(paused=True, pause_reason=gate)

                for field_name, value in field_values.items():
                    if not value:
                        continue
                    # JSON string quoting safely escapes quotes and CSS selector metacharacters.
                    import json
                    quoted_name = json.dumps(field_name)
                    locator = page.locator(f'[name={quoted_name}], [id={quoted_name}]').first
                    try:
                        if await locator.count() == 0:
                            warnings.append(f"Field '{field_name}' was not found; review manually.")
                            continue
                        tag = await locator.evaluate("el => el.tagName.toLowerCase()")
                        input_type = (await locator.get_attribute("type") or "text").lower()
                        if tag == "select":
                            await locator.select_option(label=value, timeout=3000)
                            filled.append(field_name)
                        elif input_type in ("checkbox", "radio"):
                            if value.lower() in ("true", "yes", "1", "checked"):
                                await locator.check(timeout=3000)
                                filled.append(field_name)
                            else:
                                warnings.append(f"Choice for '{field_name}' needs manual review.")
                        elif input_type not in ("file", "submit", "button", "hidden", "password"):
                            await locator.fill(value, timeout=3000)
                            filled.append(field_name)
                        else:
                            warnings.append(f"Unsupported control '{field_name}' was left untouched.")
                    except Exception:
                        warnings.append(f"Could not auto-fill '{field_name}'; review manually.")

                file_inputs = page.locator('input[type="file"]')
                file_count = await file_inputs.count()
                if resume_path:
                    if resume_path.is_file() and file_count >= 1:
                        await file_inputs.nth(0).set_input_files(str(resume_path), timeout=5000)
                        attached.append("tailored_resume")
                    else:
                        warnings.append("Resume file or compatible upload control was unavailable.")
                if cover_letter_path:
                    if cover_letter_path.is_file() and file_count >= 2:
                        await file_inputs.nth(1).set_input_files(str(cover_letter_path), timeout=5000)
                        attached.append("cover_letter")
                    else:
                        warnings.append("Cover-letter file or a second upload control was unavailable.")

                return FillResult(
                    paused=False,
                    pause_reason=None,
                    filled_fields=filled,
                    attached_files=attached,
                    warnings=warnings,
                )
            finally:
                await browser.close()
    except Exception as exc:
        return FillResult(paused=True, pause_reason=f"Form filling paused safely: {exc}")
