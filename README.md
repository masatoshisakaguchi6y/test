# RELAY ZERO

迷路にいる赤いドローン6体をすべて撃破するとクリアです。1体につき100点です。
敵は視界に入ったプレイヤーに接近し、接触中はHPを10ずつ削ります。
HPが0になるとゲームオーバーです。

## Windows PowerShellでの起動

このフォルダーで次のコマンドを実行します。初回のみ仮想環境の作成とインストールが必要です。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Python 3.14.7 と pygame-ce 2.5.8 で動作確認しました。
pygame-ce は pygame としてインポートします。画像素材は不要です。

## 操作

- W / S で前進・後退、A / D で左右移動
- マウスを上に動かすと上を向き、下に動かすと下を向きます。左右で旋回します。
- 左クリックで単発射撃（弾数無制限）
- R で最初から再開
- Esc で一時停止してマウスを解放、もう一度 Esc で再開
- 一時停止中に Q またはウィンドウの × で終了

左上のマップでは水色が自分、白線が向き、赤点が敵です。
