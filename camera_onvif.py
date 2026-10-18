# camera_onvif.py - ONVIFカメラ制御とRTSPキャプチャ


import logging
import rtsp
from onvif import ONVIFCamera
from config.config import Config

log = logging.getLogger(__name__)


class CameraOnvif:
    def __init__(self, config: Config):
        self.config = config
        self._ptz = None
        self._token = None
        self._client = None
        self._x_max = 1.0
        self._x_min = -1.0
        self._y_max = 1.0
        self._y_min = -1.0

    @property
    def connected(self) -> bool:
        return self._ptz is not None

    def connect(self):
        camera = ONVIFCamera(
            self.config.onvif_host,
            self.config.onvif_port,
            self.config.onvif_user,
            self.config.onvif_pass,
        )
        """
        ・create_media_service 
          ONVIFのMediaサービスを初期化してプロファイルを取得
        ・create_ptz_service
          ONVIFのPTZサービスを初期化してPTZの動作範囲を取得
        ・GetConfigurationOptions
          カメラのPTZ設定オプションを取得して、パン・チルトの最大/最小
        """
        media = camera.create_media_service()
        ptz = camera.create_ptz_service()
        profile = media.GetProfiles()[0]

        # 動作範囲を取得
        req = ptz.create_type("GetConfigurationOptions")
        req.ConfigurationToken = profile.PTZConfiguration.token
        opts = ptz.GetConfigurationOptions(req)
        vs = opts.Spaces.ContinuousPanTiltVelocitySpace[0]
        self._x_max = vs.XRange.Max
        self._x_min = vs.XRange.Min
        self._y_max = vs.YRange.Max
        self._y_min = vs.YRange.Min

        # 全部取得できてから接続済みにする (途中で失敗したら未接続のまま)
        self._token = profile.token
        self._ptz = ptz

        log.info("ONVIF接続成功: token=%s, range=x[%s,%s] y[%s,%s]",
                 self._token, self._x_min, self._x_max, self._y_min, self._y_max)

    def connect_rtsp(self):
        self._client = rtsp.Client(rtsp_server_uri=self.config.rtsp_url, verbose=True)
        log.info("RTSP接続: %s", self.config.rtsp_url)

    def _clamp(self, x: float, y: float) -> tuple[float, float]:
        x = max(self._x_min, min(self._x_max, x))
        y = max(self._y_min, min(self._y_max, y))
        return x, y

    def absolute_move(self, x: float, y: float):
        if not self._ptz:
            log.warning("ONVIF未接続")
            return
        x, y = self._clamp(x, y)
        log.info("absolute_move: x=%.3f, y=%.3f", x, y)
        req = self._ptz.create_type("AbsoluteMove")
        req.ProfileToken = self._token
        req.Position = {"PanTilt": {"x": x, "y": y}}
        self._ptz.AbsoluteMove(req)

    def continuous_move(self, pan: float, tilt: float, zoom: float = 0.0, speed: float = 0.3):
        if not self._ptz:
            return
        req = self._ptz.create_type("ContinuousMove")
        req.ProfileToken = self._token
        req.Velocity = {
            "PanTilt": {"x": pan * speed, "y": tilt * speed},
            "Zoom": {"x": zoom * speed},
        }
        self._ptz.ContinuousMove(req)

    def stop(self):
        if not self._ptz:
            return
        req = self._ptz.create_type("Stop")
        req.ProfileToken = self._token
        req.PanTilt = True
        req.Zoom = True
        self._ptz.Stop(req)

    def home(self):
        self.absolute_move(0, 0)

    def capture(self, save_path: str | None = None):
        if not self._client:
            log.warning("RTSP未接続")
            return None
        frame = self._client.read()
        if frame and save_path:
            frame.save(save_path)
            log.info("キャプチャ保存: %s", save_path)
        return frame
