import re

KEYWORD_PATTERNS = {
    "Kremenchuk": re.compile(r"\b(кремен(?!ець)\w*|кремін(?!ець)\w*)\b", re.IGNORECASE),
    "Poltava": re.compile(r"\b(полтав(?!щ|ськ)\w*|полтавський)\b", re.IGNORECASE),
    "Test": re.compile(r"\b(полтав(?!щ|ськ)\w*|полтавський|кремен(?!ець)\w*|кремін(?!ець)\w*)\b", re.IGNORECASE)
}
BANWORD_PATTERN = re.compile(
    r"(\b(http\w*|адрес\w*|вул\w*|запрошуємо|вакансі\w*|резюме|співбесід\w*|знижк\w*|акці\w*|промокод\w*|грн\w*|замовля\w*|доставк\w*|instagram\w*|цін\w*|телефон\w*|вартість\w*)\b|(?<!\d)(?:\+?38)?[\s\-]*\(?0[\s\-]?\d{2}\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}(?!\d))",
    re.IGNORECASE)
PPO_POLTAVA_PATTERN = re.compile(r"\W*ппо\s+полтава\W*$", re.IGNORECASE)
KREMENCHUK_NIKOLAI_PATTERN = re.compile(r"(\b(к нам\w*|на нас\w*|центр\w*|раковка\w*|мост\w*|молод\w*))", re.IGNORECASE)


def passes_checks(text: str, pattern: re.Pattern[str]) -> bool:
    if not pattern.search(text):
        return False
    if BANWORD_PATTERN.search(text):
        return False
    return True
