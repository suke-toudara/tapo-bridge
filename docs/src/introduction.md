# はじめに

tapo-bridge は、Tapo などの ONVIF 対応ネットワークカメラの映像を HTTP で配信し、REST API や MQTT から操作するためのブリッジです。

- RTSP 映像を MJPEG に変換して HTTP で配信
- ONVIF 経由でパン・チルト・ズーム (PTZ) を操作
- PTZ 操作を REST API と MQTT のどちらからでも受け付ける

```text
            RTSP (映像)                 MJPEG over HTTP :8000
  ┌────────┐ ───────────▶ ┌─────────────┐ ──────────────────▶ ブラウザ / <img>
  │ カメラ │              │ tapo-bridge │
  └────────┘ ◀─────────── └─────────────┘ ◀────────────────── curl / アプリ (REST /ptz/*)
            ONVIF (PTZ)          ▲   │ ◀──────────────────── MQTT クライアント
                                 │   │      camera/cam1/ptz/*
                                 │   ▼
                            ┌───────────┐
                            │ mosquitto │ :1883
                            └───────────┘
```

ブラウザ用の操作画面はありません。PTZ は REST (`/ptz/*`) か MQTT (`camera/cam1/ptz/*`) で操作します。どちらを使っても同じ処理が呼ばれます。

| 使い方 | おすすめ |
| --- | --- |
| `curl`、自作のページ、スマホのショートカットなどから呼ぶ | REST |
| Home Assistant / Node-RED と連携する、結果を複数の相手に通知したい | MQTT |

## クイックスタート

```bash
git clone https://github.com/suke-toudara/tapo-bridge.git
cd tapo-bridge
# .env を作成 (詳細は「設定」を参照)
docker compose up -d --build
```

起動したら `http://<ホストIP>:8000/stream/cam1` をブラウザで開くと映像が表示されます。
