"""
FastAPI アプリケーション定義 — MJPEG 配信と PTZ の REST API
"""

import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from config.config import Config
from camera_onvif import CameraOnvif
from camera_server import MjpegStreamer
from mqtt_bridge import MqttBridge
from ptz_controller import PtzController, PtzUnavailable

log = logging.getLogger(__name__)

Axis = Field(0.0, ge=-1.0, le=1.0)
Duration = Field(None, gt=0, le=60, description="指定すると この秒数後に自動停止")


class MoveRequest(BaseModel):
    pan: float = Axis
    tilt: float = Axis
    zoom: float = Axis
    duration: float | None = Duration


class AbsoluteMoveRequest(BaseModel):
    x: float = Axis
    y: float = Axis


class ZoomRequest(BaseModel):
    zoom: float = Axis
    duration: float | None = Duration


class SpeedRequest(BaseModel):
    speed: float = Field(gt=0, le=1.0)


def create_app(config: Config, camera: CameraOnvif, bridge: MqttBridge, ptz: PtzController) -> FastAPI:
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

    def run(action: str, func) -> dict:
        try:
            func()
        except PtzUnavailable as e:
            raise HTTPException(503, str(e))
        except Exception as e:
            log.error("PTZエラー [%s]: %s", action, e)
            raise HTTPException(502, f"カメラの操作に失敗しました: {e}")
        return {"action": action, "result": "ok"}

    # ONVIF の呼び出しはブロッキングなので def にしてスレッドプールで動かす
    @app.post("/ptz/move")
    def ptz_move(req: MoveRequest):
        return run("move", lambda: ptz.move(req.pan, req.tilt, req.zoom, req.duration))

    @app.post("/ptz/absolute")
    def ptz_absolute(req: AbsoluteMoveRequest):
        return run("absolute_move", lambda: ptz.absolute_move(req.x, req.y))

    @app.post("/ptz/stop")
    def ptz_stop():
        return run("stop", ptz.stop)

    @app.post("/ptz/home")
    def ptz_home():
        return run("home", ptz.home)

    @app.post("/ptz/zoom")
    def ptz_zoom(req: ZoomRequest):
        return run("zoom", lambda: ptz.zoom(req.zoom, req.duration))

    @app.get("/ptz/speed")
    def ptz_get_speed():
        return {"speed": ptz.speed}

    @app.put("/ptz/speed")
    def ptz_set_speed(req: SpeedRequest):
        ptz.set_speed(req.speed)
        return {"speed": ptz.speed}

    @app.get("/health")
    async def health():
        return {"status": "ok", "ptz": camera.connected}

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
