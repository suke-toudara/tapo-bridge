# PTZ 操作 (MQTT)

ペイロードはすべて JSON です。REST から操作した場合と同じ処理が呼ばれ、速度の設定も共有されます。

| トピック | ペイロード例 | 説明 |
| --- | --- | --- |
| `camera/cam1/ptz/move` | `{"pan":1.0,"tilt":0.0,"duration":1.0}` | 連続移動 (-1.0〜1.0) |
| `camera/cam1/ptz/move` | `{"x":0.5,"y":-1.0,"absolute":true}` | 絶対座標へ移動 |
| `camera/cam1/ptz/stop` | `{}` | 停止 (パン・チルト・ズームすべて) |
| `camera/cam1/ptz/home` | `{}` | ホーム位置 (0, 0) へ移動 |
| `camera/cam1/ptz/zoom` | `{"zoom":1.0,"duration":0.5}` | 連続ズーム (対応機種のみ) |
| `camera/cam1/ptz/set_speed` | `{"speed":0.5}` | 連続移動・ズームの速度を変更 |
| `camera/cam1/capture` | `{"path":"captures/shot.jpg"}` | 静止画を保存 (**現在は動作しません**。後述) |
| `camera/cam1/ptz/status` | (購読用) | 各操作の結果 |

```bash
mosquitto_pub -h <ホストIP> -t camera/cam1/ptz/move -m '{"pan":1.0,"tilt":0.0}'
mosquitto_pub -h <ホストIP> -t camera/cam1/ptz/stop -m '{}'
mosquitto_sub -h <ホストIP> -t camera/cam1/ptz/status
```

## 連続移動 (move)

`pan` / `tilt` / `zoom` に -1.0〜1.0 の値を指定します。省略した軸は 0 です。

- 実際にカメラへ送る速度は `値 × speed` です。`speed` の初期値は `0.5` で、`set_speed` で変更できます。
- `duration` (秒) を付けると、その時間が経ったら自動で停止します。
- `duration` を付けない場合は **`stop` を送るまで動き続けます。** ボタン操作などで使う場合は、押したときに `move`、離したときに `stop` を送ってください。
- `pan` の正負と画面上の左右の対応はカメラの設置向きによって変わります。

## 絶対移動 (move + absolute)

`"absolute": true` を付けると、`x` / `y` の座標へ移動します。値はカメラが報告する範囲 (通常 -1.0〜1.0) に丸められます。`home` は `(0, 0)` への絶対移動です。

## 速度 (set_speed)

`speed` を省略すると `0.3` になります。設定値はプロセスを再起動すると `0.5` に戻ります。

## ステータス

各操作の後に `camera/cam1/ptz/status` へ結果が publish されます。

```json
{"action": "move", "result": "ok"}
{"action": "absolute_move", "result": "error", "message": "..."}
```

`action` は `move` / `absolute_move` / `stop` / `home` / `zoom` / `set_speed` / `capture` のいずれかです。

ONVIF に接続できていない場合は `{"action":"move","result":"error","message":"ONVIF未接続のためPTZを操作できません"}` が返ります。

ステータスは MQTT から操作したときだけ publish されます。REST から操作した結果は HTTP のレスポンスで返ります。

## capture について

`camera/cam1/capture` は購読していますが、静止画用の RTSP クライアント (`CameraOnvif.connect_rtsp()`) がどこからも呼ばれていないため、現状は保存されません。ログに `RTSP未接続` が出て、ステータスは `ok` が返ります。
