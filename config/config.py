from dataclasses import dataclass, fields
from pathlib import Path
import yaml


@dataclass
class Config:
    rtsp_url: str      = "rtsp://sukesan:kakusan6@192.168.0.3/stream1"
    onvif_host: str    = "192.168.0.3"
    onvif_port: int    = 80
    onvif_user: str    = "sukesan"
    onvif_pass: str    = "kakusan6"
    mjpeg_quality: int = 80
    mqtt_host: str     = "localhost"
    mqtt_port: int     = 1883
    topic_ptz_cmd:    str = "camera/cam1/ptz/command"
    topic_ptz_status: str = "camera/cam1/ptz/status"

    @staticmethod
    def from_yaml(path: str = "config.yaml") -> "Config":
        p = Path(path)
        if not p.exists():
            return Config()
        with open(p) as f:
            data = yaml.safe_load(f) or {}
        valid_keys = {field.name for field in fields(Config)}
        return Config(**{k: v for k, v in data.items() if k in valid_keys})
