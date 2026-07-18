import re


def collapse_spaced_digits(text):
    """'6 0 0 0 0 1' → '600001'"""
    def collapse_match(m):
        return m.group(0).replace(' ', '')
    return re.sub(r'(?<!\d)(\d[ ]{0,2}){4,}\d(?!\d)', collapse_match, text)


def strip_brackets_from_numbers(text):
    """Remove brackets wrapping digit sequences."""
    text = re.sub(r'[(\[{](\d)', r'\1', text)
    text = re.sub(r'(\d)[)\]}]', r'\1', text)
    return text


def fix_ocr_digits_in_numbers(text):
    """
    Fix letter→digit mistakes ONLY inside numeric tokens (not inside words).
    Safe fixes only: O→0, I→1, l→1
    """
    fixes = {'O': '0', 'o': '0', 'I': '1', 'l': '1', '|': '1'}

    def fix_token(m):
        token = m.group(0)
        return ''.join(fixes.get(ch, ch) for ch in token)

    # Only apply inside tokens that are mostly digits
    return re.sub(r'\b[0-9OoIl|]{4,}\b', fix_token, text)


def extract_name(text):
    # Explicit label
    match = re.search(r'(?:Name|To|Receiver|Recipient)\s*[:\-]?\s*(.+)', text, re.IGNORECASE)
    if match:
        name = re.split(r'[,\n]', match.group(1))[0].strip()
        if len(name) > 2:
            return name

    # First Title Case line with no digits
    ADDRESS_WORDS = {
        'road', 'street', 'nagar', 'lane', 'pin', 'phone', 'mobile',
        'address', 'chennai', 'mumbai', 'delhi', 'mgr', 'hyderabad',
        'bangalore', 'kolkata', 'pune', 'flat', 'house', 'plot', 'mg',
    }

    for line in text.split('\n'):
        line = line.strip()
        line_clean = re.sub(r'[^A-Za-z\s]', '', line).strip()
        words = line_clean.split()
        if (
            2 <= len(words) <= 5
            and not re.search(r'\d', line)
            and all(len(w) > 0 and w[0].isupper() for w in words)
            and not any(w.lower() in ADDRESS_WORDS for w in words)
        ):
            return line_clean

    return "NOT FOUND"


def extract_phone(text):
    text = collapse_spaced_digits(text)
    text = strip_brackets_from_numbers(text)
    text = fix_ocr_digits_in_numbers(text)

    # Indian mobile: starts 6-9, exactly 10 digits
    match = re.search(r'\b[6-9]\d{9}\b', text)
    if match:
        return match.group()

    # Any 10-digit number
    match = re.search(r'\b\d{10}\b', text)
    if match:
        return match.group()

    return "NOT FOUND"


def extract_pincode(text):
    text = collapse_spaced_digits(text)
    text = strip_brackets_from_numbers(text)
    fixed = fix_ocr_digits_in_numbers(text)

    # Explicit label
    match = re.search(r'(?:PIN|Pincode|Zip)\s*[:\-]?\s*(\d{6})', fixed, re.IGNORECASE)
    if match:
        return match.group(1)

    phone_digits = re.findall(r'\b[6-9]\d{9}\b', fixed)
    for m in re.findall(r'\b(\d{6})\b', fixed):
        if not any(phone.startswith(m) or phone.endswith(m) for phone in phone_digits):
            return m

    return "NOT FOUND"


def extract_address(text, name, phone, pincode):
    text = collapse_spaced_digits(text)
    text = strip_brackets_from_numbers(text)
    lines = text.split('\n')
    address_lines = []
    SKIP_KW = ['name', 'phone', 'mobile', 'pin', 'tel', 'to:', 'from:']

    for line in lines:
        line = line.strip()
        if not line:
            continue
        line_lower = line.lower()
        line = re.sub(r'^address\s*[:\-]?\s*', '', line, flags=re.IGNORECASE)

        if (
            (name != 'NOT FOUND' and name.lower() in line_lower) or
            (phone != 'NOT FOUND' and phone in line) or
            (pincode != 'NOT FOUND' and pincode in line) or
            any(kw in line_lower for kw in SKIP_KW) or
            re.fullmatch(r'[\d\s()]+', line) or
            not line.strip()
        ):
            continue

        address_lines.append(line)

    return ', '.join(address_lines) if address_lines else 'NOT FOUND'