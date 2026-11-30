"""
Turn a pasted WhatsApp-style order message into a structured draft.

This is deliberately rule-based (regex + heuristics), not an LLM call, so the
MVP runs offline with zero API cost. It handles the messy, real way Indian
social-commerce sellers get orders in DMs, e.g.:

    "Order for Priya Sharma 9876543210
     2 cotton kurtis, COD 1400
     deliver to Flat 3B, Sunshine Apt, Andheri West 400058"

Returns a dict with best-effort fields; anything it can't find is left blank
for the seller to fill on the order form.
"""

import re

PHONE_RE = re.compile(r'(?<!\d)(?:\+?91[\-\s]?)?([6-9]\d{9})(?!\d)')
PINCODE_RE = re.compile(r'(?<!\d)(\d{6})(?!\d)')
COD_RE = re.compile(
    r'(?:cod|cash|pay|amount|rs\.?|₹|inr)\s*[:\-]?\s*₹?\s*(\d[\d,]*)',
    re.IGNORECASE,
)
PREPAID_RE = re.compile(r'\b(prepaid|paid|advance|upi paid|already paid)\b', re.IGNORECASE)
# explicit "this is the customer" triggers -- deliberately excludes "deliver to"
NAME_RE = re.compile(
    r'(?:order for|customer|name)\s*[:\-]?\s*'
    r'([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?)',
    re.IGNORECASE,
)
# a capitalised word (or two) sitting right before a phone number is usually the name
NAME_BEFORE_PHONE_RE = re.compile(
    r'([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?)\s*,?\s*(?:\+?91[\-\s]?)?[6-9]\d{9}'
)


def _clean_amount(raw: str) -> float:
    return float(raw.replace(",", "")) if raw else 0.0


def parse_order(text: str) -> dict:
    text = (text or "").strip()
    result = {
        "customer_name": "",
        "customer_phone": "",
        "cod_amount": 0.0,
        "prepaid": False,
        "drop_pincode": "",
        "item_desc": "",
        "drop_address": "",
        "raw": text,
    }
    if not text:
        return result

    # phone
    m = PHONE_RE.search(text)
    if m:
        result["customer_phone"] = m.group(1)

    # pincode (last 6-digit group that isn't the phone)
    pincodes = [p for p in PINCODE_RE.findall(text)]
    if pincodes:
        result["drop_pincode"] = pincodes[-1]

    # payment
    if PREPAID_RE.search(text):
        result["prepaid"] = True
    else:
        cod = COD_RE.search(text)
        if cod:
            result["cod_amount"] = _clean_amount(cod.group(1))

    # name: explicit trigger first, then "capitalised word before phone",
    # then the first capitalised token as a last resort
    nm = NAME_RE.search(text)
    if nm:
        result["customer_name"] = nm.group(1).strip().title()
    else:
        nm2 = NAME_BEFORE_PHONE_RE.search(text)
        if nm2 and nm2.group(1).lower() not in ("order for", "deliver to"):
            result["customer_name"] = nm2.group(1).strip().title()

    # item description: first line-ish chunk that mentions a qty or common item
    item_line = _guess_items(text)
    if item_line:
        result["item_desc"] = item_line

    # drop address: prefer a line containing "deliver"/"address"/pincode
    result["drop_address"] = _guess_address(text, result["drop_pincode"])

    return result


ITEM_HINTS = (
    "kurti", "kurtis", "saree", "sarees", "dress", "top", "tops", "jeans",
    "shirt", "tshirt", "t-shirt", "pcs", "piece", "pieces", "set", "sets",
    "box", "boxes", "jar", "candle", "candles", "mug", "plant", "earring",
    "earrings", "necklace", "cake", "hamper", "kg", "pack", "packs",
)


def _guess_items(text: str) -> str:
    # break into small segments (lines AND comma-separated chunks) so a
    # single-line message yields "4 silk sarees" not the whole message
    segments = []
    for line in text.splitlines():
        segments.extend(part.strip() for part in line.split(","))
    for seg in segments:
        low = seg.lower()
        if "deliver" in low or "address" in low:
            continue  # that's the address chunk, not items
        if any(h in low for h in ITEM_HINTS) or re.search(r'\b\d+\s*x\b', low):
            cleaned = COD_RE.sub("", seg)
            cleaned = PHONE_RE.sub("", cleaned)
            cleaned = re.sub(r'^(order for|for)\s+[A-Z][a-zA-Z]+(\s[A-Z][a-zA-Z]+)?',
                             "", cleaned, flags=re.IGNORECASE).strip(" ,.-")
            if cleaned:
                return cleaned[:120]
    return ""


ADDR_KEYS = ("deliver to", "ship to", "address", "addr", "pata", "deliver")


def _guess_address(text: str, pincode: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines:
        low = line.lower()
        # strip everything BEFORE an address keyword, even mid-line, so a
        # single-line message yields "Flat 3B ... 400058" not the whole message
        for k in ADDR_KEYS:
            idx = low.find(k)
            if idx != -1:
                return line[idx + len(k):].lstrip(" :-,").strip()[:200]
        # no keyword but the pincode is on this line -> take a trailing window
        if pincode and pincode in line:
            end = line.find(pincode) + len(pincode)
            start = max(0, end - 80)
            return line[start:end].strip(" ,.-")[:200]
    # fallback: the longest line is usually the address
    if lines:
        return max(lines, key=len)[:200]
    return ""
