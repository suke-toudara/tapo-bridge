import os
from dataclasses import dataclass, fields
from pathlib import Path
import yaml


@dataclass
class Config:
    rtsp_url: str      = "rtsp://name:pass@192.168.0.3/stream1"
    onvif_host: str    = "192.168.0.3"
    onvif_port: int    = 80
    onvif_user: str    = "name"
    onvif_pass: str    = "pass"
    mjpeg_quality: int = 80
    mqtt_host: str     = "localhost"
    mqtt_port: int     = 1883
    topic_ptz_cmd:    str = "camera/cam1/ptz/command"
    topic_ptz_status: str = "camera/cam1/ptz/status"

    @staticmethod
    def from_yaml(path: str = "config.yaml") -> "Config":
        """config.yaml を読み込み、環境変数 (RTSP_URL, ONVIF_HOST など項目名の大文字) で上書きする"""
        data = {}
        p = Path(path)
        if p.is_file():
            with open(p) as f:
                data = yaml.safe_load(f) or {}

        values = {}
        for field in fields(Config):
            env = os.environ.get(field.name.upper())
            if env is not None:
                values[field.name] = field.type(env)
            elif field.name in data:
                values[field.name] = data[field.name]
        return Config(**values)
