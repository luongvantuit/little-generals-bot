import logging

import numpy as np

from little_generals.layout import Word

OPTIONS = {
    "Global.log_level": "error",
    "Global.use_cls": False,
    "EngineConfig.onnxruntime.intra_op_num_threads": 2,
}


class Reader:
    def __init__(self) -> None:
        self._engine = None

    def read(self, pixels: np.ndarray, top: int = 0) -> list[Word]:
        if self._engine is None:
            from rapidocr import RapidOCR

            self._engine = RapidOCR(params=OPTIONS)
            logging.getLogger("RapidOCR").setLevel(logging.ERROR)
        found = self._engine(pixels[top:, :, ::-1])
        if found.boxes is None:
            return []
        words = []
        for corners, text in zip(found.boxes, found.txts, strict=True):
            (left, upper), (right, lower) = corners.min(0).astype(int), corners.max(0).astype(int)
            words.append(Word(text, (int(left), int(upper) + top, int(right), int(lower) + top)))
        return words
