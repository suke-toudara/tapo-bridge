"""
MQTT ブリッジ — トピックごとにコールバックを分離してPtzControllerを制御
"""

import json
import logging
import paho.mqtt.client as mqtt
from camera_onvif import CameraOnvif
from config.config import Config
from ptz_controller import PtzController

log = logging.getLogger(__name__)


class MqttBridge:
    ptz_move_topic = "camera/cam1/ptz/move"
    ptz_stop_topic = "camera/cam1/ptz/stop"
    ptz_home_topic = "camera/cam1/ptz/home"
    ptz_status_topic = "camera/cam1/ptz/status"
    zoom_topic = "camera/cam1/ptz/zoom"
    capture_topic = "camera/cam1/capture"
    set_speed_topic = "camera/cam1/ptz/set_speed"

    def __init__(self, config: Config, camera: CameraOnvif, ptz: PtzController):
        self.config = config
        self.camera = camera
        self.ptz = ptz
        self.client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)

    def connect(self):
        """バックグラウンドで接続する。失敗・切断時は paho が再接続し、on_connect で購読し直す"""
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_connect_fail = lambda client, userdata: log.warning(
            "MQTT接続失敗 (%s:%d)。再試行します", self.config.mqtt_host, self.config.mqtt_port)
        self.client.message_callback_add(self.ptz_move_topic, self._on_move)
        self.client.message_callback_add(self.ptz_stop_topic, self._on_stop)
        self.client.message_callback_add(self.ptz_home_topic, self._on_home)
        self.client.message_callback_add(self.zoom_topic, self._on_zoom)
        self.client.message_callback_add(self.set_speed_topic, self._on_set_speed)
        self.client.message_callback_add(self.capture_topic, self._on_capture)
        self.client.reconnect_delay_set(min_delay=1, max_delay=60)
        self.client.connect_async(self.config.mqtt_host, self.config.mqtt_port, keepalive=60)
        self.client.loop_start()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.warning("MQTT接続失敗: %s", reason_code)
            return
        # 再接続のたびに購読し直す (clean session なので購読はブローカーに残らない)
        for topic in (self.ptz_move_topic, self.ptz_stop_topic, self.ptz_home_topic,
                      self.zoom_topic, self.set_speed_topic, self.capture_topic):
            client.subscribe(topic)
        log.info("MQTT接続完了: %s:%d", self.config.mqtt_host, self.config.mqtt_port)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        log.warning("MQTT切断 (%s)。再接続します", reason_code)

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

    def _publish_status(self, action: str, result: str = "ok", **extra):
        payload = {"action": action, "result": result, **extra}
        self.client.publish(self.ptz_status_topic, json.dumps(payload))

    def _safe(self, action: str, func):
        try:
            func()
            self._publish_status(action)
        except Exception as e:
            log.error("PTZエラー [%s]: %s", action, e)
            self._publish_status(action, "error", message=str(e))

    def _on_move(self, client, userdata, msg):
        data = json.loads(msg.payload.decode())
        log.info("[move] %s", data)

        if data.get("absolute"):
            self._safe("absolute_move", lambda: self.ptz.absolute_move(
                x=float(data.get("x", 0)),
                y=float(data.get("y", 0)),
            ))
        else:
            self._safe("move", lambda: self.ptz.move(
                pan=float(data.get("pan", 0)),
                tilt=float(data.get("tilt", 0)),
                zoom=float(data.get("zoom", 0)),
                duration=_duration(data),
            ))

    def _on_stop(self, client, userdata, msg):
        log.info("[stop]")
        self._safe("stop", self.ptz.stop)

    def _on_home(self, client, userdata, msg):
        log.info("[home]")
        self._safe("home", self.ptz.home)

    def _on_zoom(self, client, userdata, msg):
        data = json.loads(msg.payload.decode())
        log.info("[zoom] %s", data)
        self._safe("zoom", lambda: self.ptz.zoom(
            zoom=float(data.get("zoom", 0)),
            duration=_duration(data),
        ))

    def _on_set_speed(self, client, userdata, msg):
        data = json.loads(msg.payload.decode())
        self.ptz.set_speed(float(data.get("speed", 0.3)))
        log.info("[set_speed] %.2f", self.ptz.speed)
        self._publish_status("set_speed")

    def _on_capture(self, client, userdata, msg):
        data = json.loads(msg.payload.decode())
        path = data.get("path")
        log.info("[capture] %s", path)
        self._safe("capture", lambda: self.camera.capture(save_path=path))


def _duration(data: dict) -> float | None:
    d = data.get("duration")
    return float(d) if d else None
