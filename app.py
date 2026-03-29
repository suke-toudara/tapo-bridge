"""
FastAPI アプリケーション定義
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse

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

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tapo Camera</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0a0c10; color: #e2e8f0; font-family: sans-serif; min-height: 100vh; display: flex; flex-direction: column; align-items: center; }
  header { width: 100%; padding: 12px 24px; background: #12161e; border-bottom: 1px solid #1e2535; font-size: 14px; font-weight: 600; letter-spacing: 0.1em; color: #3b82f6; }
  .container { max-width: 960px; width: 100%; padding: 24px; }
  .cam-card { background: #12161e; border: 1px solid #1e2535; border-radius: 8px; overflow: hidden; }
  .cam-card:hover { border-color: #3b82f6; }
  .video-wrap { position: relative; width: 100%; background: #000; }
  .video-wrap img { width: 100%; display: block; }
  .cam-bar { display: flex; align-items: center; gap: 12px; padding: 10px 16px; font-size: 13px; }
  .cam-name { font-weight: 600; }
  .status { color: #22c55e; font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; }
  .controls { display: flex; gap: 8px; margin-left: auto; }
  .btn { background: none; border: 1px solid #1e2535; color: #94a3b8; cursor: pointer; padding: 6px 14px; font-size: 12px; border-radius: 4px; transition: all 0.15s; }
  .btn:hover { border-color: #3b82f6; color: #3b82f6; }
  .btn:active { background: rgba(59,130,246,0.15); }
  .ptz-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; width: 140px; margin: 12px auto; }
  .ptz-grid .btn { padding: 8px; text-align: center; }
  .ptz-grid .blank { visibility: hidden; }
</style>
</head>
<body>
<header>TAPO BRIDGE</header>
<div class="container">
  <div class="cam-card">
    <div class="video-wrap">
      <img id="mjpeg" src="/stream/cam1" alt="cam1">
    </div>
    <div class="cam-bar">
      <span class="cam-name">cam1</span>
      <span class="status">LIVE</span>
      <div class="controls">
        <button class="btn" onclick="ptz('home')">Home</button>
        <button class="btn" onclick="ptz('stop')">Stop</button>
      </div>
    </div>
    <div class="ptz-grid">
      <div class="blank"></div>
      <button class="btn" onmousedown="move(0,1)" onmouseup="ptz('stop')">Up</button>
      <div class="blank"></div>
      <button class="btn" onmousedown="move(-1,0)" onmouseup="ptz('stop')">Right</button>
      <button class="btn" onclick="ptz('home')">H</button>
      <button class="btn" onmousedown="move(1,0)" onmouseup="ptz('stop')">Left</button>
      <div class="blank"></div>
      <button class="btn" onmousedown="move(0,-1)" onmouseup="ptz('stop')">Down</button>
      <div class="blank"></div>
    </div>
  </div>
</div>
<script>
const MQTT_TOPICS = {
  move: 'camera/cam1/ptz/move',
  stop: 'camera/cam1/ptz/stop',
  home: 'camera/cam1/ptz/home',
};
async function ptz(action) {
  await fetch('/ptz/' + action, { method: 'POST' });
}
async function move(pan, tilt) {
  await fetch('/ptz/move', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pan, tilt })
  });
}
</script>
</body>
</html>"""

    @app.post("/ptz/{action}")
    async def ptz_action(action: str, body: dict = {}):
        if action == "move":
            pan = float(body.get("pan", 0))
            tilt = float(body.get("tilt", 0))
            camera.continuous_move(pan=pan, tilt=tilt, speed=0.5)
        elif action == "stop":
            camera.stop()
        elif action == "home":
            camera.home()
        return {"result": "ok"}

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
