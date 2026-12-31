from little_generals.messages import LANGUAGES, Message
from little_generals.settings import Settings


def language() -> str:
    chosen = Settings.load().language
    return chosen if chosen in LANGUAGES else "en"


def say(message: Message) -> str:
    return message.say(language())


def title() -> str:
    return say(Message("app.name"))
