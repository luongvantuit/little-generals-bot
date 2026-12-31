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

server = MCPServer(
    "little-generals-bot",
    version=VERSION,
    instructions="Controls and inspects the bot that climbs Tu Hai Phuc Ma in an Android emulator on this computer.",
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
    scheduled: bool


class Screen(BaseModel):
    screen: str = Field(description="The page the bot recognises, or an empty text when it knows none.")
    serial: str = Field(description="The adb address the picture came from.")
    width: int
    height: int
    bytes: int
    scale: float = Field(description="Pixels of the picture for one pixel of the emulator.")


def done() -> Done:
    return Done(control.running(), control.scheduled())


@server.tool(title="Bot status", annotations=READ)
def get_status() -> Status:
    """Returns whether the bot runs, its schedule, next openings, settings, learned buttons and data folder."""
    return control.status()


@server.tool(title="Bot log", annotations=READ)
def read_log(
    lines: Annotated[
        int, Field(ge=1, le=LOG_LINES, description=f"How many of the last lines to return, 1 to {LOG_LINES}.")
    ] = 60,
) -> Log:
    """Returns the last lines of the bot's log, oldest first, each with its local time."""
    return Log(control.log(lines))


@server.tool(title="Find emulators", annotations=SEE)
def find_emulators() -> Emulators:
    """Looks for running emulators on this computer and returns each one's adb serial, name and has_game."""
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
    task: Annotated[
        Literal["learn", "run"],
        Field(description="learn: log in, walk to the stage page and stop there. run: log in and fight."),
    ],
    fights: Annotated[
        int,
        Field(
            ge=0,
            le=MOST_FIGHTS,
            description=f"For run: how many fights, 0 to {MOST_FIGHTS}; 0 is no limit.",
        ),
    ] = 0,
) -> Done:
    """Starts the bot in the background, which logs the account in here, and returns running and scheduled."""
    try:
        control.start(task, fights)
    except ControlError as error:
        raise ToolError(f"{error}. Nothing was started. Call get_status, or stop_bot first.") from error
    return done()


@server.tool(title="Stop the bot", annotations=SET)
def stop_bot() -> Done:
    """Stops the running bot, leaves the emulator open and returns running and scheduled."""
    try:
        control.stop()
    except ControlError as error:
        raise ToolError(f"{error}. Call read_log to see what it is doing, then stop_bot again.") from error
    return done()


@server.tool(title="Set the schedule", annotations=SET)
def set_schedule(
    enabled: Annotated[bool, Field(description="true: run by itself on opening days. false: never run by itself.")],
) -> Done:
    """Turns the daily job on or off and returns running and scheduled; turning it on can take four minutes."""
    try:
        control.set_schedule(enabled)
    except HostError as error:
        raise ToolError(f"{error}. The schedule is off. Call get_status to check it.") from error
    return done()


def serve() -> None:
    server.run("stdio")
