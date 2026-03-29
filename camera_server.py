"""
MJPEG ストリーマー (OpenCV)
"""

import asyncio
import logging

import cv2

from config.config import Config

log = logging.getLogger(__name__)


class MjpegStreamer:
    def __init__(self, config: Config):
        self.config = config

    def _open(self) -> cv2.VideoCapture:
        log.info("RTSPに接続: %s", self.config.rtsp_url)
        cap = cv2.VideoCapture(self.config.rtsp_url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    async def frames(self):
        loop = asyncio.get_event_loop()

        while True:
            cap = await loop.run_in_executor(None, self._open)

            if not cap.isOpened():
                log.warning("接続失敗。3秒後に再試行...")
                await asyncio.sleep(3)
                continue

            log.info("RTSP接続成功")

            while True:
                ret, frame = await loop.run_in_executor(None, cap.read)

                if not ret:
                    log.warning("フレーム取得失敗。再接続します...")
                    cap.release()
                    break

                _, buf = cv2.imencode(
                    ".jpg", frame,
                    [cv2.IMWRITE_JPEG_QUALITY, self.config.mjpeg_quality]
                )

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + buf.tobytes()
                    + b"\r\n"
                )
