# tapo-bridge

Tapo などの ONVIF 対応ネットワークカメラを、ブラウザと MQTT から操作するためのブリッジです。

- RTSP 映像を MJPEG に変換してブラウザで配信
- ONVIF 経由でパン・チルト・ズーム (PTZ) を操作
- MQTT のトピックで PTZ 操作を受け付け、結果をステータストピックに返す

## 構成

| ファイル | 役割 |
| --- | --- |
| `main.py` | エントリポイント。設定を読み込み、Web サーバー (uvicorn, 8000番) を起動 |
| `app.py` | FastAPI アプリ。配信画面・PTZ API・ストリームのエンドポイント |
| `camera_server.py` | RTSP → MJPEG 変換 (OpenCV) |
| `camera_onvif.py` | ONVIF による PTZ 制御 |
| `mqtt_bridge.py` | MQTT トピックを購読して PTZ 操作に変換 |
| `config/config.py` | `config.yaml` の読み込み |

## 設定

`.env.example` をコピーして `.env` を作り、カメラの情報を書き換えます。

```bash
cp .env.example .env
```

| 環境変数 | 説明 | 既定値 |
| --- | --- | --- |
| `RTSP_URL` | カメラの RTSP URL | `rtsp://name:pass@192.168.0.3/stream1` |
| `ONVIF_HOST` | カメラの IP アドレス | `192.168.0.3` |
| `ONVIF_PORT` | ONVIF のポート (Tapo は通常 `2020`) | `80` |
| `ONVIF_USER` / `ONVIF_PASS` | カメラアカウントのユーザー名とパスワード | `name` / `pass` |
| `MJPEG_QUALITY` | 配信する JPEG の画質 (0〜100) | `80` |
| `MQTT_HOST` / `MQTT_PORT` | MQTT ブローカーの接続先 | `localhost` / `1883` |

- カメラアカウントは Tapo アプリの「高度な設定 → カメラのアカウント」で作成したものです (TP-Link のログインアカウントとは別)。
- パスワードに `@` や `:` などの記号を含む場合、`RTSP_URL` 内では URL エンコードしてください。
- `config.yaml` (キーは小文字の項目名) でも設定できます。両方ある場合は環境変数が優先されます。
- `.env` と `config.yaml` は認証情報を含むため Git の管理対象外です。

## 起動方法

### Docker (推奨)

アプリ本体と MQTT ブローカー (mosquitto) がまとめて起動します。

```bash
cp .env.example .env   # 起動前に必ず作成して編集する
docker compose up -d --build
docker compose logs -f tapo-bridge
```

- コンテナ内では `MQTT_HOST` が `mosquitto` (compose のサービス名) に固定されます。
- MQTT ブローカーはホストの 1883 番で公開されます。ホスト側ですでにブローカーが動いている場合は、`docker-compose.yml` から `mosquitto` サービスを外し、`MQTT_HOST` をホストの IP にしてください。

停止するときは `docker compose down` を実行します。

### ローカル (uv)

Python 3.13 と [uv](https://docs.astral.sh/uv/) が必要です。別途 MQTT ブローカーを用意してください。

```bash
uv sync
uv run --env-file .env python main.py
```

## 使い方

### ブラウザ

`http://<ホストIP>:8000/` を開くと、ライブ映像と PTZ 操作ボタンが表示されます。方向ボタンを押している間カメラが動き、離すと止まります。

### HTTP API

| メソッド | パス | 説明 |
| --- | --- | --- |
| GET | `/` | 配信・操作画面 |
| GET | `/stream/cam1` | MJPEG ストリーム |
| POST | `/ptz/move` | 連続移動。本文 `{"pan": 1.0, "tilt": 0.0}` |
| POST | `/ptz/stop` | 停止 |
| POST | `/ptz/home` | ホーム位置 (0, 0) へ移動 |
| GET | `/health` | ヘルスチェック |

```bash
curl -X POST localhost:8000/ptz/move -H 'Content-Type: application/json' -d '{"pan":1.0,"tilt":0.0}'
curl -X POST localhost:8000/ptz/stop
```

### MQTT

| トピック | ペイロード例 | 説明 |
| --- | --- | --- |
| `camera/cam1/ptz/move` | `{"pan":1.0,"tilt":0.0}` | 連続移動 (-1.0〜1.0) |
| `camera/cam1/ptz/move` | `{"x":0.5,"y":-1.0,"absolute":true}` | 絶対座標へ移動 |
| `camera/cam1/ptz/stop` | `{}` | 停止 |
| `camera/cam1/ptz/home` | `{}` | ホーム位置へ移動 |
| `camera/cam1/ptz/zoom` | `{"zoom":1.0}` | ズーム (対応機種のみ) |
| `camera/cam1/ptz/set_speed` | `{"speed":0.5}` | MQTT 経由の移動速度を変更 |
| `camera/cam1/capture` | `{"path":"captures/shot.jpg"}` | 静止画を保存 |
| `camera/cam1/ptz/status` | (購読用) | 各操作の結果 `{"action":"move","result":"ok"}` |

```bash
mosquitto_pub -t camera/cam1/ptz/move -m '{"pan":1.0,"tilt":0.0}'
mosquitto_pub -t camera/cam1/ptz/stop -m '{}'
mosquitto_sub -t camera/cam1/ptz/status
```

Docker で起動した場合、`captures/` 以下に保存した画像はホストの `./captures` に残ります。

## ライセンス

[LICENSE](LICENSE) を参照してください。
