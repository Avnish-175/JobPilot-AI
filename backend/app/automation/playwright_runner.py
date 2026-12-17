from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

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


def _is_safe_http_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


async def inspect_application_form(url: str) -> InspectionResult:
    """Open an application URL with Playwright, check for safety gates, and detect form fields."""
    if not _is_safe_http_url(url):
        return InspectionResult(paused=True, pause_reason="Unsafe or invalid application URL.", fields=[])

    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:
        return InspectionResult(paused=True, pause_reason=f"Playwright is not installed: {exc}", fields=[])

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
        except Exception as exc:
            return InspectionResult(paused=True, pause_reason=f"Form inspection paused: {exc}", fields=[])
        finally:
            await browser.close()


async def fill_application_form(
    url: str,
    field_values: Dict[str, str],
    resume_path: Optional[Path] = None,
    cover_letter_path: Optional[Path] = None,
) -> FillResult:
    """Fill supported form controls and attach documents without clicking final submit."""
    if not _is_safe_http_url(url):
        return FillResult(paused=True, pause_reason="Unsafe or invalid application URL.")

    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:
        return FillResult(paused=True, pause_reason=f"Playwright is not installed: {exc}")

    filled: List[str] = []
    attached: List[str] = []
    warnings: List[str] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            body_text = (await page.inner_text("body")).lower()

            for marker in CAPTCHA_OR_AUTH_MARKERS:
                if marker in body_text:
                    return FillResult(
                        paused=True,
                        pause_reason=f"Detected '{marker}' gate. Manual intervention required.",
                    )

            for field_name, value in field_values.items():
                if not value:
                    continue
                locator = page.locator(f'[name="{field_name}"], [id="{field_name}"]').first
                try:
                    if await locator.count() == 0:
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
                    elif input_type != "file":
                        await locator.fill(value, timeout=3000)
                        filled.append(field_name)
                except Exception:
                    warnings.append(f"Could not auto-fill '{field_name}'; review manually.")

            file_inputs = page.locator('input[type="file"]')
            file_count = await file_inputs.count()
            if resume_path and resume_path.exists():
                if file_count >= 1:
                    await file_inputs.nth(0).set_input_files(str(resume_path))
                    attached.append(f"resume:{resume_path.name}")
                else:
                    warnings.append("No file upload control found for resume.")
            if cover_letter_path and cover_letter_path.exists():
                if file_count >= 2:
                    await file_inputs.nth(1).set_input_files(str(cover_letter_path))
                    attached.append(f"cover_letter:{cover_letter_path.name}")
                else:
                    warnings.append("No secondary file upload control found for cover letter.")

            return FillResult(
                paused=False,
                pause_reason=None,
                filled_fields=filled,
                attached_files=attached,
                warnings=warnings,
            )
        except Exception as exc:
            return FillResult(paused=True, pause_reason=f"Form filling paused: {exc}")
        finally:
            await browser.close()
