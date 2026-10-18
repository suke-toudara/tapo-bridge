"""
MJPEG ストリーマー (OpenCV)
"""

import asyncio
import logging

import cv2

from config.config import Config

log = logging.getLogger(__name__)


RETRY_MIN = 3   # 秒。失敗が続くと倍々に伸ばし、カメラのロックを避ける
RETRY_MAX = 60


class MjpegStreamer:
    def __init__(self, config: Config):
        self.config = config

    def _open(self) -> cv2.VideoCapture:
        log.info("RTSPに接続: %s", self.config.rtsp_url)
        cap = cv2.VideoCapture(self.config.rtsp_url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    async def _wait(self, delay: float, is_disconnected) -> bool:
        """delay 秒待つ。途中でクライアントが切断したら True を返す"""
        for _ in range(int(delay)):
            if await is_disconnected():
                return True
            await asyncio.sleep(1)
        return await is_disconnected()

    async def frames(self, is_disconnected):
        try:
            async for chunk in self._frames(is_disconnected):
                yield chunk
        finally:
            log.info("ストリーム終了 (クライアント切断)")

    async def _frames(self, is_disconnected):
        loop = asyncio.get_event_loop()
        delay = RETRY_MIN

        while True:
            if await is_disconnected():
                return

            cap = await loop.run_in_executor(None, self._open)

            if not cap.isOpened():
                cap.release()
                log.warning("接続失敗。%d秒後に再試行...", delay)
                if await self._wait(delay, is_disconnected):
                    return
                delay = min(delay * 2, RETRY_MAX)
                continue

            log.info("RTSP接続成功")
            delay = RETRY_MIN

            # クライアント切断で yield 中に止められても RTSP を閉じる
            try:
                while True:
                    ret, frame = await loop.run_in_executor(None, cap.read)

                    if not ret:
                        log.warning("フレーム取得失敗。再接続します...")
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
            finally:
                cap.release()
