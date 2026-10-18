# はじめに

tapo-bridge は、Tapo などの ONVIF 対応ネットワークカメラの映像を HTTP で配信し、MQTT から操作するためのブリッジです。

- RTSP 映像を MJPEG に変換して HTTP で配信
- ONVIF 経由でパン・チルト・ズーム (PTZ) を操作
- MQTT のトピックで PTZ 操作を受け付け、結果をステータストピックに返す

```text
            RTSP (映像)                 MJPEG over HTTP :8000
  ┌────────┐ ───────────▶ ┌─────────────┐ ──────────────────▶ ブラウザ / <img>
  │ カメラ │              │ tapo-bridge │
  └────────┘ ◀─────────── └─────────────┘ ◀────────────────── MQTT クライアント
            ONVIF (PTZ)          ▲   │      camera/cam1/ptz/*
                                 │   ▼
                            ┌───────────┐
                            │ mosquitto │ :1883
                            └───────────┘
```

ブラウザ用の操作画面や HTTP の PTZ API はありません。PTZ 操作はすべて MQTT で行います。

## クイックスタート

```bash
git clone https://github.com/suke-toudara/tapo-bridge.git
cd tapo-bridge
# .env を作成 (詳細は「設定」を参照)
docker compose up -d --build
```

起動したら `http://<ホストIP>:8000/stream/cam1` をブラウザで開くと映像が表示されます。
