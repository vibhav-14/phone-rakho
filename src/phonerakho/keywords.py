"""Offline baseline: phrase matching. Kept so we can show what Prism adds."""

import re

PATTERNS = {
    "authority": r"\b(police|cbi|customs|telecom regulatory|bijli vibhag|head office|thane se)\b"
                 r"|सीबीआई|पुलिस|थाने|போலீஸ்|வங்கியின்",
    "accusation": r"\b(drugs|money laundering|laundering|illegal|case darj|fir against)\b"
                  r"|मनी लॉन्ड्रिंग|சட்டவிரோத|வழக்கு",
    "threat": r"\b(arrest|warrant|disconnected|block ho|kaat di)\b|गिरफ्तार|வாரண்ட்|கைது|முடக்க",
    "channel": r"\b(video call|connecting you|transfer you)\b|वीडियो कॉल|வீடியோ காலை",
    "isolation": r"\b(kisi ko mat bata|do not tell anyone|confidential)|किसी को मत बता|யாரிடமும் சொல்லக்",
    "custody": r"\b(digital arrest|do not disconnect|call mat kaat)|डिजिटल अरेस्ट|டிஜிட்டல் கைது",
    "money": r"\b(safe account|account mein transfer|transfer your savings)\b"
             r"|खाते में ट्रांसफर|கணக்கிற்கு மாற்று",
    "secrets": r"\b(otp bata|anydesk|teamviewer|screen share)\b|ओटीपी बता|ஓடிபி சொல்",
    "safe_route": r"\b(visit your branch|any branch|branch aa ja|thane aa ja)|थाने आ जा",
}
COMPILED = {k: re.compile(v, re.IGNORECASE) for k, v in PATTERNS.items()}


class KeywordSource:
    name = "keywords"

    async def read(self, lines: list[str]) -> dict[str, float]:
        text = " ".join(lines)
        return {k: 0.95 if p.search(text) else 0.0 for k, p in COMPILED.items()}
