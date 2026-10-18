import logging

import uvicorn

from config.config import Config
from camera_onvif import CameraOnvif
from mqtt_bridge import MqttBridge
from ptz_controller import PtzController
from app import create_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger(__name__)


def main():
    config = Config.from_yaml("config.yaml")
    camera = CameraOnvif(config)
    ptz = PtzController(camera)
    bridge = MqttBridge(config, camera, ptz)
    app = create_app(config, camera, bridge, ptz)
    log.info("tapo-bridge 起動")
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    main()
