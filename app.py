"""
FastAPI アプリケーション定義
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from config.config import Config
from camera_onvif import CameraOnvif
from camera_server import MjpegStreamer
from mqtt_bridge import MqttBridge

log = logging.getLogger(__name__)


def create_app(config: Config, camera: CameraOnvif, bridge: MqttBridge) -> FastAPI:
    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    streamer = MjpegStreamer(config)

    @app.get("/stream/cam1")
    async def stream():
        return StreamingResponse(
            streamer.frames(),
            media_type="multipart/x-mixed-replace; boundary=frame",
        )

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.on_event("startup")
    async def startup():
        try:
            camera.connect()
        except Exception as e:
            log.warning("ONVIF接続失敗（PTZ無効）: %s", e)

        try:
            bridge.connect()
        except Exception as e:
            log.warning("MQTT接続失敗: %s", e)

    return app
