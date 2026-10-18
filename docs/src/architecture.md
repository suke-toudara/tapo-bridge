# 内部構成

| ファイル | 役割 |
| --- | --- |
| `main.py` | エントリポイント。設定を読み込み、Web サーバー (uvicorn, `0.0.0.0:8000`) を起動 |
| `app.py` | FastAPI アプリ。MJPEG ストリーム・PTZ の REST API・ヘルスチェック。起動時に ONVIF と MQTT に接続 |
| `camera_server.py` | RTSP → MJPEG 変換 (OpenCV) |
| `camera_onvif.py` | ONVIF による PTZ 制御 |
| `ptz_controller.py` | PTZ 操作の共通層。速度の保持、`duration` による自動停止、未接続時のエラー |
| `mqtt_bridge.py` | MQTT トピックを購読して PTZ 操作に変換 |
| `config/config.py` | `config.yaml` の読み込みと環境変数による上書き |
| `docs/` | このドキュメント (mdBook) |

## 起動の流れ

1. `main.py` が `Config.from_yaml("config.yaml")` で設定を読み込む (環境変数が優先)
2. `CameraOnvif`・`PtzController`・`MqttBridge` を作り、`create_app()` に渡す
3. uvicorn が起動すると FastAPI の startup イベントで
   - `CameraOnvif.connect()` が ONVIF に接続し、PTZ の動作範囲を取得
   - `MqttBridge.connect()` がブローカーに接続し、各トピックを購読
4. どちらの接続に失敗しても警告ログを出すだけで、映像配信は動き続けます

## 再接続

| 接続先 | 失敗・切断したとき |
| --- | --- |
| RTSP (映像) | 3 秒から最大 60 秒まで間隔を倍々に伸ばして再試行。クライアントが切断したら止める |
| ONVIF (PTZ) | PTZ の操作が来たときに再接続を試みる。ただし最大 30 秒に 1 回 (`RECONNECT_INTERVAL`) |
| MQTT | paho が 1〜60 秒間隔で再接続し、接続のたびにトピックを購読し直す。起動時にブローカーが落ちていても後から接続する |

## PTZ 操作の流れ

```text
REST  /ptz/*            ─┐
                          ├─▶ PtzController ─▶ CameraOnvif ─▶ カメラ (ONVIF)
MQTT  camera/cam1/ptz/* ─┘
```

REST も MQTT も `PtzController` を呼ぶだけの薄い層です。操作を増やすときは `PtzController` にメソッドを足し、両方から呼んでください。

## 映像の流れ

`/stream/cam1` へのリクエストごとに `MjpegStreamer.frames()` が OpenCV で RTSP を開き、フレームを JPEG に変換して `multipart/x-mixed-replace` で送り続けます。

## ドキュメントのビルド

このドキュメントは `docs/` 以下の Markdown から [mdBook](https://rust-lang.github.io/mdBook/) で生成しています。`main` ブランチに push すると GitHub Actions (`.github/workflows/docs.yml`) がビルドして GitHub Pages に公開します。

ローカルで確認するには:

```bash
mdbook serve docs --open
```
