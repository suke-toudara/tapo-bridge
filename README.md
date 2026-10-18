# tapo-bridge

[![docs](https://github.com/suke-toudara/tapo-bridge/actions/workflows/docs.yml/badge.svg)](https://suke-toudara.github.io/tapo-bridge/)

Tapo などの ONVIF 対応ネットワークカメラの映像を HTTP で配信し、REST API や MQTT から操作するためのブリッジです。

- RTSP 映像を MJPEG に変換して HTTP で配信
- ONVIF 経由でパン・チルト・ズーム (PTZ) を操作
- PTZ 操作を REST API と MQTT のどちらからでも受け付ける

## ドキュメント

📖 **[tapo-bridge ドキュメント (mdBook)](https://suke-toudara.github.io/tapo-bridge/)**

設定・起動方法・REST API と MQTT トピックの詳細・トラブルシューティングをまとめています。原稿は [`docs/`](docs/) にあり、`main` に push すると GitHub Actions でビルドされて自動公開されます。

## 構成

| ファイル | 役割 |
| --- | --- |
| `main.py` | エントリポイント。設定を読み込み、Web サーバー (uvicorn, 8000番) を起動 |
| `app.py` | FastAPI アプリ。MJPEG ストリーム・PTZ の REST API・ヘルスチェック |
| `camera_server.py` | RTSP → MJPEG 変換 (OpenCV) |
| `camera_onvif.py` | ONVIF による PTZ 制御 |
| `ptz_controller.py` | PTZ 操作の共通層 (REST と MQTT の両方から呼ぶ) |
| `mqtt_bridge.py` | MQTT トピックを購読して PTZ 操作に変換 |
| `config/config.py` | `config.yaml` の読み込みと環境変数による上書き |
| `docs/` | ドキュメント (mdBook)。`main` への push で GitHub Pages に公開 |

## 設定

プロジェクト直下に `.env` を作り、カメラの情報を書きます。

```bash
RTSP_URL=rtsp://user:pass@192.168.0.3:554/stream1
ONVIF_HOST=192.168.0.3
ONVIF_PORT=2020
ONVIF_USER=user
ONVIF_PASS=pass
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

アプリ本体と MQTT ブローカー (mosquitto) がまとめて起動します。起動前に `.env` を作成しておいてください。

```bash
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

### 映像配信

| メソッド | パス | 説明 |
| --- | --- | --- |
| GET | `/stream/cam1` | MJPEG ストリーム |
| GET | `/health` | ヘルスチェック (`ptz` で PTZ が使えるか分かる) |

`http://<ホストIP>:8000/stream/cam1` をブラウザで直接開くか、`<img src="http://<ホストIP>:8000/stream/cam1">` のように埋め込むと映像が表示されます。

### PTZ 操作 (REST)

| メソッド | パス | 本文の例 | 説明 |
| --- | --- | --- | --- |
| POST | `/ptz/move` | `{"pan":1.0,"tilt":0.0,"duration":1.0}` | 連続移動 (-1.0〜1.0)。`duration` 秒後に自動停止 |
| POST | `/ptz/absolute` | `{"x":0.5,"y":-1.0}` | 絶対座標へ移動 |
| POST | `/ptz/stop` | なし | 停止 |
| POST | `/ptz/home` | なし | ホーム位置へ移動 |
| POST | `/ptz/zoom` | `{"zoom":1.0,"duration":0.5}` | ズーム (対応機種のみ) |
| GET / PUT | `/ptz/speed` | `{"speed":0.5}` | 移動速度の取得・変更 |

```bash
curl -X POST localhost:8000/ptz/move -H 'Content-Type: application/json' -d '{"pan":1.0,"duration":1.0}'
curl -X POST localhost:8000/ptz/stop
```

ONVIF に接続できていないときは 503 を返します。`http://<ホストIP>:8000/docs` でブラウザから試せます。

### PTZ 操作 (MQTT)

REST と同じ処理を MQTT からも呼べます。`move` / `zoom` には REST と同じく `duration` を付けられます。

| トピック | ペイロード例 | 説明 |
| --- | --- | --- |
| `camera/cam1/ptz/move` | `{"pan":1.0,"tilt":0.0}` | 連続移動 (-1.0〜1.0) |
| `camera/cam1/ptz/move` | `{"x":0.5,"y":-1.0,"absolute":true}` | 絶対座標へ移動 |
| `camera/cam1/ptz/stop` | `{}` | 停止 |
| `camera/cam1/ptz/home` | `{}` | ホーム位置へ移動 |
| `camera/cam1/ptz/zoom` | `{"zoom":1.0}` | ズーム (対応機種のみ) |
| `camera/cam1/ptz/set_speed` | `{"speed":0.5}` | MQTT 経由の移動速度を変更 |
| `camera/cam1/capture` | `{"path":"captures/shot.jpg"}` | 静止画を保存 (現在は未接続のため保存されない) |
| `camera/cam1/ptz/status` | (購読用) | 各操作の結果 `{"action":"move","result":"ok"}` |

```bash
mosquitto_pub -t camera/cam1/ptz/move -m '{"pan":1.0,"tilt":0.0}'
mosquitto_pub -t camera/cam1/ptz/stop -m '{}'
mosquitto_sub -t camera/cam1/ptz/status
```


## ライセンス

[LICENSE](LICENSE) を参照してください。
