# PTZ 操作 (REST)

MQTT と同じ操作を HTTP でも呼べます。どちらから操作しても中身は同じ処理 (`PtzController`) で、速度の設定なども共有されます。

| メソッド | パス | 本文の例 | 説明 |
| --- | --- | --- | --- |
| POST | `/ptz/move` | `{"pan":1.0,"tilt":0.0,"duration":1.0}` | 連続移動 (-1.0〜1.0) |
| POST | `/ptz/absolute` | `{"x":0.5,"y":-1.0}` | 絶対座標へ移動 |
| POST | `/ptz/stop` | なし | 停止 (パン・チルト・ズームすべて) |
| POST | `/ptz/home` | なし | ホーム位置 (0, 0) へ移動 |
| POST | `/ptz/zoom` | `{"zoom":1.0,"duration":0.5}` | 連続ズーム (対応機種のみ) |
| GET | `/ptz/speed` | なし | 現在の速度を取得 |
| PUT | `/ptz/speed` | `{"speed":0.5}` | 連続移動・ズームの速度を変更 (0 より大きく 1.0 以下) |

```bash
# 右に 1 秒だけ動かす
curl -X POST http://<ホストIP>:8000/ptz/move \
  -H 'Content-Type: application/json' -d '{"pan":1.0,"duration":1.0}'

curl -X POST http://<ホストIP>:8000/ptz/stop
curl -X POST http://<ホストIP>:8000/ptz/home
```

`http://<ホストIP>:8000/docs` を開くと、ブラウザからそのまま試せる API 画面 (Swagger UI) が表示されます。

## duration (自動停止)

`move` と `zoom` に `duration` (秒, 60 まで) を付けると、その時間が経ったら自動で停止します。省略すると `stop` を送るまで動き続けます。

呼び出し側が途中で落ちてもカメラが動き続けないよう、できるだけ `duration` を付けることをおすすめします。動作中に次の操作 (`move` / `stop` / `home` など) が来ると、前の自動停止の予約は取り消されます。

## レスポンス

| ステータス | 意味 | 本文の例 |
| --- | --- | --- |
| 200 | 成功 | `{"action":"move","result":"ok"}` |
| 422 | 値が範囲外など、リクエストの形式が不正 | FastAPI 標準のエラー |
| 502 | カメラへの操作が失敗した | `{"detail":"カメラの操作に失敗しました: ..."}` |
| 503 | ONVIF に接続できておらず PTZ が使えない | `{"detail":"ONVIF未接続のためPTZを操作できません"}` |

PTZ が使える状態かどうかは `GET /health` の `ptz` で確認できます。

```json
{"status": "ok", "ptz": true}
```

## 注意

REST の API には認証がありません。ポート 8000 に届く人は誰でもカメラを動かせるので、LAN や Tailscale などの信頼できるネットワーク内でのみ公開してください。
