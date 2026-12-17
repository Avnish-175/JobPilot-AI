from dataclasses import dataclass
from typing import List, Optional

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


async def inspect_application_form(url: str) -> InspectionResult:
    """Open an application URL with Playwright, check for safety gates, and detect form fields.

    Never bypasses CAPTCHA, MFA, or login walls.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:
        return InspectionResult(
            paused=True,
            pause_reason=f"Playwright is not installed: {exc}",
            fields=[],
        )

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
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
