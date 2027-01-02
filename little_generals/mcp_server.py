import base64
import io
from dataclasses import dataclass
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ImageContent, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

from little_generals import emulators
from little_generals.control import LOG_LINES, VERSION, Control, ControlError, Status
from little_generals.device import Device, DeviceError
from little_generals.frame import WIDTH
from little_generals.host import HostError
from little_generals.profile import Profile
from little_generals.settings import data_dir
from little_generals.sight import Sight

MOST_FIGHTS = 500

READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
SEE = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)
PLAY = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True)
SET = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False)

Mode = Annotated[
    Literal["sea", "hero"],
    Field(description="sea: Tu Hai Phuc Ma, opens at 08:00 on chapter days. hero: Thu Thach Tuong, daily at 10:00."),
]

RunMode = Annotated[
    Literal["sea", "hero", "daily", "towers"],
    Field(
        description="sea and hero: fight. daily: do the chosen daily tasks with the turns set in the window. "
        "towers: climb the chosen stages and towers until the loss limit set for each."
    ),
]

server = MCPServer(
    "little-generals-bot",
    version=VERSION,
    instructions="Controls and inspects the bot that plays two game modes in an Android emulator on this computer.",
    log_level="WARNING",
)
control = Control()


@dataclass(frozen=True)
class Emulators:
    emulators: list[emulators.Emulator]


@dataclass(frozen=True)
class Log:
    lines: list[str]


@dataclass(frozen=True)
class Done:
    running: bool
    automatic: list[str]


class Screen(BaseModel):
    screen: str = Field(description="The page the bot recognises, or an empty text when it knows none.")
    serial: str = Field(description="The adb address the picture came from.")
    width: int
    height: int
    bytes: int
    scale: float = Field(description="Pixels of the picture for one pixel of the emulator.")


def done() -> Done:
    return Done(control.running(), control.automatic())


@server.tool(title="Bot status", annotations=READ)
def get_status() -> Status:
    """Returns whether the bot runs, its automatic modes, openings, settings, learned buttons and data folder."""
    return control.status()


@server.tool(title="Bot log", annotations=READ)
def read_log(
    lines: Annotated[
        int, Field(ge=1, le=LOG_LINES, description=f"How many of the last lines to return, 1 to {LOG_LINES}.")
    ] = 60,
) -> Log:
    """Returns the last lines of the bot's log, oldest first, each with its local time."""
    return Log([str(entry) for entry in control.log(lines)])


@server.tool(title="Find emulators", annotations=SEE)
def find_emulators() -> Emulators:
    """Looks for running emulators and connected phones; returns each serial, name, has_game, phone and allowed."""
    try:
        return Emulators(control.detect())
    except HostError as error:
        raise ToolError(f"{error}. Nothing was searched. Ask the user to install an emulator or choose adb.") from error


@server.tool(title="Emulator screenshot", annotations=SEE)
def take_screenshot() -> Annotated[CallToolResult, Screen]:
    """Photographs the running emulator without tapping and returns the picture, its size and the recognised screen."""
    try:
        device = Device()
        if not device.booted():
            raise DeviceError(f"no emulator answers at {device.serial}")
        frame = device.look()
        profile = Profile(data_dir() / "profiles" / f"{device.profile_name()}.npz")
    except (DeviceError, HostError) as error:
        raise ToolError(f"{error}. No picture was taken. Call find_emulators to see what runs.") from error
    sight = Sight(profile)
    from PIL import Image

    picture = io.BytesIO()
    Image.fromarray(frame.large).save(picture, "PNG")
    facts = Screen(
        screen=sight.known(frame),
        serial=device.serial,
        width=WIDTH,
        height=frame.height,
        bytes=picture.tell(),
        scale=1 / frame.scale,
    )
    return CallToolResult(
        content=[
            ImageContent(type="image", data=base64.b64encode(picture.getvalue()).decode(), mimeType="image/png"),
            TextContent(type="text", text=facts.model_dump_json()),
        ],
        structuredContent=facts.model_dump(),
    )


@server.tool(title="Start the bot", annotations=PLAY)
def start_bot(
    mode: RunMode = "sea",
    fights: Annotated[
        int,
        Field(
            ge=0,
            le=MOST_FIGHTS,
            description=f"How many fights, 0 to {MOST_FIGHTS}; 0 is no limit for sea and 20 for hero.",
        ),
    ] = 0,
) -> Done:
    """Starts fighting in the background, which logs the account in here, and returns running and automatic."""
    try:
        control.start(mode, fights)
    except ControlError as error:
        raise ToolError(f"{error}. Nothing was started. Call get_status, or stop_bot first.") from error
    return done()


@server.tool(title="Stop the bot", annotations=SET)
def stop_bot() -> Done:
    """Stops the running bot, leaves the emulator open and returns running and automatic."""
    try:
        control.stop()
    except ControlError as error:
        raise ToolError(f"{error}. Call read_log to see what it is doing, then stop_bot again.") from error
    return done()


@server.tool(title="Start by itself", annotations=SET)
def set_automatic(
    mode: Mode,
    enabled: Annotated[bool, Field(description="true: start this mode by itself. false: do not.")],
) -> Done:
    """Sets whether a mode starts by itself and returns running and automatic; the first one takes up to 4 minutes."""
    try:
        control.set_auto(mode, enabled)
    except HostError as error:
        raise ToolError(f"{error}. Nothing was changed. Call get_status to check it.") from error
    return done()


def serve() -> None:
    server.run("stdio")
