"""
PTZ 操作の共通層 — MQTT と REST の両方からここを呼ぶ
"""

import logging
import threading

from camera_onvif import CameraOnvif

log = logging.getLogger(__name__)


class PtzUnavailable(Exception):
    """ONVIF 未接続で PTZ を操作できない"""


class PtzController:
    def __init__(self, camera: CameraOnvif, speed: float = 0.5):
        self.camera = camera
        self.speed = speed
        self._lock = threading.Lock()
        self._stop_timer: threading.Timer | None = None

    def _require(self):
        if not self.camera.connected:
            raise PtzUnavailable("ONVIF未接続のためPTZを操作できません")

    def _cancel_timer(self):
        with self._lock:
            if self._stop_timer:
                self._stop_timer.cancel()
                self._stop_timer = None

    def _schedule_stop(self, duration: float | None):
        """duration 秒後に自動停止する。新しい操作が来たら前の予約は取り消す"""
        if not duration:
            return
        timer = threading.Timer(duration, self._auto_stop)
        timer.daemon = True
        with self._lock:
            self._stop_timer = timer
        timer.start()

    def _auto_stop(self):
        log.info("[auto_stop]")
        try:
            self.camera.stop()
        except Exception as e:
            log.error("自動停止に失敗: %s", e)

    def move(self, pan: float = 0.0, tilt: float = 0.0, zoom: float = 0.0, duration: float | None = None):
        self._require()
        self._cancel_timer()
        self.camera.continuous_move(pan=pan, tilt=tilt, zoom=zoom, speed=self.speed)
        self._schedule_stop(duration)

    def zoom(self, zoom: float, duration: float | None = None):
        self.move(zoom=zoom, duration=duration)

    def absolute_move(self, x: float, y: float):
        self._require()
        self._cancel_timer()
        self.camera.absolute_move(x=x, y=y)

    def stop(self):
        self._require()
        self._cancel_timer()
        self.camera.stop()

    def home(self):
        self._require()
        self._cancel_timer()
        self.camera.home()

    def set_speed(self, speed: float):
        self.speed = speed
