import struct
from functools import cached_property

import numpy as np
from PIL import Image

WIDTH = 720
HEIGHT = 1280
WIDER = 1.01


class Frame:
    def __init__(self, image: Image.Image) -> None:
        self.screen = image.size
        played = round(image.height * WIDTH / HEIGHT)
        self.left = (image.width - played) // 2 if image.width > played * WIDER else 0
        self.image = image.crop((self.left, 0, self.left + played, image.height)) if self.left else image
        self.scale = self.image.width / WIDTH
        self.height = round(self.image.height / self.scale)

    @classmethod
    def from_screencap(cls, data: bytes) -> "Frame":
        if len(data) < 12:
            raise ValueError("empty screenshot")
        width, height = struct.unpack_from("<II", data)
        size = width * height * 4
        header = len(data) - size
        if header not in (12, 16) or not size:
            raise ValueError("incomplete screenshot")
        return cls(Image.frombuffer("RGBX", (width, height), memoryview(data)[header:], "raw", "RGBX", 0, 1))

    @classmethod
    def from_lower_rows(cls, data: bytes, size: tuple[int, int], top: int) -> "Frame":
        width, height = size
        if len(data) != (height - top) * width * 4:
            raise ValueError("incomplete screenshot")
        pixels = np.zeros((height, width, 4), np.uint8)
        pixels[top:] = np.frombuffer(data, np.uint8).reshape(-1, width, 4)
        return cls(Image.frombuffer("RGBX", size, pixels.data, "raw", "RGBX", 0, 1))

    def _resized(self, width: int) -> np.ndarray:
        if self.image.width % width == 0 and self.image.height % (self.image.width // width) == 0:
            return np.asarray(self.image.reduce(self.image.width // width))[:, :, :3]
        height = round(self.image.height * width / self.image.width)
        resized = self.image.resize((width, height), Image.Resampling.BOX)
        return np.asarray(resized)[:, :, :3]

    @cached_property
    def large(self) -> np.ndarray:
        return self._resized(WIDTH)

    @cached_property
    def small(self) -> np.ndarray:
        return self._resized(WIDTH // 2).astype(np.float32)
