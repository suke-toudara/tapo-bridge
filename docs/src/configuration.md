# 設定

プロジェクト直下に `.env` を作り、カメラの情報を書きます。

```bash
RTSP_URL=rtsp://user:pass@192.168.0.3:554/stream1
ONVIF_HOST=192.168.0.3
ONVIF_PORT=2020
ONVIF_USER=user
ONVIF_PASS=pass
```

## 設定項目

| 環境変数 | 説明 | 既定値 |
| --- | --- | --- |
| `RTSP_URL` | カメラの RTSP URL | `rtsp://name:pass@192.168.0.3/stream1` |
| `ONVIF_HOST` | カメラの IP アドレス | `192.168.0.3` |
| `ONVIF_PORT` | ONVIF のポート (Tapo は通常 `2020`) | `80` |
| `ONVIF_USER` / `ONVIF_PASS` | カメラアカウントのユーザー名とパスワード | `name` / `pass` |
| `MJPEG_QUALITY` | 配信する JPEG の画質 (0〜100) | `80` |
| `MQTT_HOST` / `MQTT_PORT` | MQTT ブローカーの接続先 | `localhost` / `1883` |

## カメラアカウント

`ONVIF_USER` / `ONVIF_PASS` と `RTSP_URL` 内の認証情報は、Tapo アプリの「高度な設定 → カメラのアカウント」で作成したものです。TP-Link のログインアカウントとは別物なので注意してください。

パスワードに `@` や `:` などの記号を含む場合、`RTSP_URL` 内では URL エンコードしてください (例: `@` → `%40`)。

## config.yaml

環境変数の代わりに、プロジェクト直下の `config.yaml` でも設定できます。キーは環境変数名を小文字にしたものです。

```yaml
rtsp_url: rtsp://user:pass@192.168.0.3:554/stream1
onvif_host: 192.168.0.3
onvif_port: 2020
onvif_user: user
onvif_pass: pass
```

両方に同じ項目がある場合は **環境変数が優先** されます。

`.env` と `config.yaml` は認証情報を含むため Git の管理対象外です (`.gitignore` 済み)。Docker イメージにも含まれません (`.dockerignore` 済み)。
