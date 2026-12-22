<img src="icon.png" width="96" align="right">

# Model Ship Bridge Console（模型船ブリッジ操作盤 / 模型船船橋操控台）

商船・艦艇のブリッジ風操作盤。従来の「Wi-Fi → SSH → sudo python3 … → 矢印キー」をボタン一つに置き換えます。

## ダウンロード / 下載
**[Releases](../../releases/latest) から `ModelShipController.exe` をダウンロード**（Windows 10/11、インストール不要、Python 不要）。

> 初回のみ：［設定］で SSH パスワードと Wi-Fi パスワードを入力してください（操作方法の資料に記載。パスワードはこのリポジトリには含まれていません）。
> 第一次使用：請在［設定］填入 SSH 密碼與 Wi-Fi 密碼（見操作說明書；本 repo 不含密碼）。

![DUSK](docs/screenshot_dusk.png)

| DAY | NIGHT（警報表示中） |
|---|---|
| ![DAY](docs/screenshot_day.png) | ![NIGHT](docs/screenshot_night.png) |

## 使い方（日本語）
1. 結線・バッテリ固定（従来どおり）→ スイッチ「―」側で電源 ON。ラズパイ起動まで約 30 秒待つ。
2. **ModelShipController.exe** をダブルクリック →［接続して起動］。Wi-Fi「mode-pi5」接続・SSH・船側プログラム起動まで自動。
   上部の表示が緑「● 操船中」になれば操船可能。
3. 画面構成
   - **ENGINE ORDER TELEGRAPH（テレグラフ）**：STOP / FULL AHEAD（モーターは ON/OFF のみのため ASTERN は使用不可）。
     青いレバー＝指令、外周の三角＝船からの応答。不一致なら赤点滅＋警報。
   - **RUDDER ANGLE INDICATOR（舵角指示器）**：PORT 赤 / STBD 緑。青い三角＝指令舵角、針＝船から報告された実舵角。
     文字盤をクリック／ドラッグ、または P35…MID…S35 ボタンで操舵。
   - **SYSTEM STATUS**：通信・船側プログラム・エンジン・ウォッチドッグ・CPU 温度。
   - **ALARMS**：未確認の警報は赤点滅＋警報音、［ACK］または A キーで確認。
   - **DAY / DUSK / NIGHT**：配色切替（夜間は暗い琥珀色で目に優しい）。
4. キーボード

   | キー | 動作 |
   |---|---|
   | ↑ / ↓ | AHEAD / STOP |
   | ← / → | 転舵 5°（設定で変更可） |
   | M | 舵中央（MIDSHIPS） |
   | Space / 0 / Esc | **緊急停止**（STOP＋MIDSHIPS） |
   | A | 警報確認 |

5. 終了：［ラズパイ終了］→ 60 秒のカウントダウンが「電源スイッチを切って大丈夫です」になってからスイッチ OFF。

**安全機能**：PC からの信号が 1 秒途切れると（Wi-Fi 圏外・PC スリープ・アプリ落ち）船側でプロペラを自動停止し、テレグラフも STOP に戻ります。自動では再始動しません。

## 使用方法（中文）
1. 接線、開電源，等 Pi 開機約 30 秒 → 雙擊 exe → 按［連線並啟動］。
2. 左：車鐘（STOP / FULL AHEAD）；中：舵角指示器（點或拖曳刻度盤、或按 P35…S35）；右：系統狀態、警報、緊急停止。
3. 上方可切換 DAY / DUSK / NIGHT 配色；勾「模擬模式」可在沒有船時練習。
4. 收工按［關閉 Pi 電源］，等 60 秒倒數結束再切開關。

## 初回の確認事項
- 船を架台に載せる（またはプロペラを外す）状態で、まず動作確認すること。
- 舵の PORT/STBD 方向が実機と逆なら［設定］→「Reverse rudder direction」にチェック。
- 「Rudder at limit [deg]」= サーボ上限（servo limit 0.5）での実舵角。実測して合わせると指示器の度数が正しくなります。

## 設定
［設定］で IP・ユーザ名・パスワード・SSID・PWM chip・モーター GPIO・舵角換算・トリム・ウォッチドッグを変更可能。
`config.json`（exe と同じフォルダ）に保存。パスワードは平文なので、このフォルダを外部に配布しないこと。

## ファイル構成
- `boat_gui.py` — 操作盤 GUI（PC 側）
- `boat_link.py` — 設定・Wi-Fi 接続・SSH / シミュレーション通信
- `make_icon.py` — アイコン（icon.ico / icon.png）生成
- `boat_agent.py` — 船側プログラム（接続時に `~/boat_gui/` へ自動アップロードし sudo で起動）。
  ハードウェア制御は元の `motor_servo_demo_hw.py` と同じ（GPIO17 モーター、pwmchip0/pwm0 50 Hz サーボ）。

## ビルド
```
pip install paramiko pyinstaller pillow
build_exe.bat
```

## License
[MIT](LICENSE)
