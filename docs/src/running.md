# 起動方法

## Docker (推奨)

アプリ本体と MQTT ブローカー (mosquitto) がまとめて起動します。起動前に `.env` を作成しておいてください。

```bash
docker compose up -d --build
docker compose logs -f tapo-bridge
```

停止するときは `docker compose down` を実行します。

| サービス | コンテナ名 | 公開ポート |
| --- | --- | --- |
| `tapo-bridge` | `tapo-bridge` | `8000` (HTTP) |
| `mosquitto` | `tapo-mosquitto` | `1883` (MQTT) |

- コンテナ内では `MQTT_HOST` が `mosquitto` (compose のサービス名) に固定されます。`.env` に書いた `MQTT_HOST` は無視されます。
- mosquitto は認証なし (`allow_anonymous true`) で起動します。信頼できるネットワーク内でのみ使ってください。
- ホスト側ですでにブローカーが動いている場合は、`docker-compose.yml` から `mosquitto` サービスを外し、`MQTT_HOST` をホストの IP にしてください。
- コンテナの `/app/captures` はホストの `./captures` にマウントされます。

コードを変更したら `--build` を付けてイメージを作り直してください。付けないと古いコードのまま起動します。

## ローカル (uv)

Python 3.13 と [uv](https://docs.astral.sh/uv/) が必要です。別途 MQTT ブローカーを用意してください。

```bash
uv sync
uv run --env-file .env python main.py
```

## 待ち受けアドレス

Web サーバーは `0.0.0.0:8000` で待ち受けるため、ホストが持つすべての IP アドレスからアクセスできます。例えば LAN の `192.168.0.x` に加えて Tailscale の `100.x.x.x` が割り当てられていれば、どちらの `http://<IP>:8000/` でも同じアプリにつながります。
