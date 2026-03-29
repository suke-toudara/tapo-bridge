
配信画面
http://0.0.0.0:8000/

```bash
# 連続移動（右）
mosquitto_pub -t camera/cam1/ptz/move -m '{"pan":1.0,"tilt":0.0}'

# 絶対座標移動
mosquitto_pub -t camera/cam1/ptz/move -m '{"x":0.5,"y":-1.0,"absolute":true}'

# 停止
mosquitto_pub -t camera/cam1/ptz/stop -m '{}'

# ホーム
mosquitto_pub -t camera/cam1/ptz/home -m '{}'

# ズーム
mosquitto_pub -t camera/cam1/ptz/zoom -m '{"zoom":1.0}'

# 速度変更
mosquitto_pub -t camera/cam1/ptz/set_speed -m '{"speed":0.5}'

# キャプチャ
mosquitto_pub -t camera/cam1/capture -m '{"path":"shot.jpg"}'

# ステータス監視
mosquitto_sub -t camera/cam1/ptz/status
```