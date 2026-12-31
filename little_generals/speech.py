from little_generals.settings import Settings

TITLES = {"en": "Little Generals Bot", "vi": "Bot Đội Tướng Nhí Nhố"}
RESULTS = {
    "en": "{ended}: {fights} fights, {losses} losses, {seconds:.0f} seconds",
    "vi": "{ended}: {fights} trận, thua {losses}, {seconds:.0f} giây",
}
PROBLEMS = {"en": "{problem}", "vi": "Bot đã dừng vì lỗi. Mở app để xem nhật ký."}
ENDINGS = {
    "finished": "Xong",
    "locked": "Ải sau chưa mở",
    "ready": "Sẵn sàng",
    "limit": "Đủ số trận",
    "time is up": "Hết giờ",
    "lost": "Bị lạc trang",
}


def language() -> str:
    chosen = Settings.load().language
    return chosen if chosen in TITLES else "en"


def title() -> str:
    return TITLES[language()]


def result(ended: str, fights: int, losses: int, seconds: float, spoken: str) -> str:
    said = ENDINGS.get(ended, ended) if spoken == "vi" else ended
    return RESULTS[spoken].format(ended=said, fights=fights, losses=losses, seconds=seconds)


def problem(error: Exception) -> str:
    return PROBLEMS[language()].format(problem=str(error)[:120])
