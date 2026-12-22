<img src="icon.png" width="96" align="right">

# 模型船ブリッジ操作盤（Model Ship Bridge Console）

[English](README.md) | [繁體中文](README.zh-TW.md) | **日本語**

商船・艦艇のブリッジを模した、Raspberry Pi 5 模型船用の操作盤です。
これまでの「Wi-Fi 接続 → `ssh` → `sudo python3 …` → 矢印キー」という手作業を、ボタン一つで済ませられます。

## ダウンロード
**[Releases](../../releases/latest) から `ModelShipController.exe` をダウンロードしてください。** Windows 10/11 で動き、インストールも Python も不要です。

> **初回のみ：**［設定］で SSH パスワードと Wi-Fi パスワードを入力してください。パスワードは操作方法の資料に載っています。このリポジトリには含まれていません。
>
> exe には署名がないため、Windows SmartScreen が警告を出すことがあります。「詳細情報」→「実行」で起動できます。

![DUSK](docs/screenshot_dusk.png)

| DAY | NIGHT（警報表示中） |
|---|---|
| ![DAY](docs/screenshot_day.png) | ![NIGHT](docs/screenshot_night.png) |

## クイックスタート
1. いつもどおり結線し、バッテリを固定します。電源スイッチの「―」側を押し、ラズパイの起動を約 30 秒待ちます。
2. **ModelShipController.exe** を開き、**［接続して起動］**を押します。Wi-Fi 接続、SSH ログイン、船側プログラムの起動まで自動で行います。
3. 上部の表示が緑の「● 操船中」になれば操船できます。
4. 終了するときは **［ラズパイ終了］**を押します。60 秒のカウントダウンが終わり、電源を切ってよいと表示されてから、スイッチを OFF にしてください。

**［シミュレーション］**にチェックを入れると、船がなくても練習やデモができます。

## 画面構成
- **エンジンテレグラフ（Engine Order Telegraph）**：STOP と FULL AHEAD の 2 段です。モーターは ON/OFF しかできないため、ASTERN はグレーで使えません。
  青いレバーが指令、外周の三角が船からの応答です。食い違うと三角が赤く点滅し、警報が鳴ります。
- **舵角指示器（Rudder Angle Indicator）**：PORT は赤、STBD は緑です。青い三角が指令舵角、針が船から報告された実舵角です。
  操舵するには、文字盤をクリックまたはドラッグするか、P35 … MID … S35 ボタンを使います。
- **システム状態**：通信、船側プログラム、エンジン、ウォッチドッグ、ラズパイ CPU 温度を表示します。
- **警報**：未確認の警報は、ACK ボタンか A キーで確認するまで赤く点滅し、警報音が鳴ります。
- **DAY / DUSK / NIGHT**：配色を切り替えます。NIGHT は暗い琥珀色で、夜でもまぶしくありません。
- 表示言語は 中文・日本語・English から選べます。

## キーボード
| キー | 動作 |
|---|---|
| ↑ / ↓ | AHEAD / STOP |
| ← / → | 左舷 / 右舷へ 5° 転舵（刻みは設定で変更可） |
| M | 舵中央（MIDSHIPS） |
| Space / 0 / Esc | **緊急停止**（STOP + MIDSHIPS） |
| A | 警報確認 |

## 安全機能
PC からの信号が 1 秒途切れると、船側でプロペラを自動停止します。Wi-Fi の圏外、PC のスリープ、アプリの異常終了などが該当します。テレグラフも STOP に戻り、プロペラが**自動で再始動することはありません**。

## 初めて水に浮かべる前に
- 船を架台に載せるか、プロペラを外した状態で動作確認してください。
- 画面の PORT/STBD が実際の舵と逆なら、［設定］→「Reverse rudder direction」にチェックを入れてください。
- サーボ上限（0.5）での実舵角を測り、「Rudder at limit [deg]」に入力してください。これで指示器の度数が正しくなります。

## 設定
［設定］では、ラズパイの IP、ユーザ名、パスワード、Wi-Fi SSID、PWM chip・channel、モーター GPIO、舵角換算、トリム、ウォッチドッグ時間を変更できます。
設定は exe と同じフォルダの `config.json` に保存されます。パスワードは平文で入っているので、このファイルは外部に渡さないでください。

## ファイル構成
| ファイル | 内容 |
|---|---|
| `boat_gui.py` | 操作盤 GUI（PC 側） |
| `boat_link.py` | 設定、Wi-Fi 接続、SSH／シミュレーション通信 |
| `boat_agent.py` | 船側プログラム。接続のたびにラズパイの `~/boat_gui/` へアップロードし、sudo で起動します。ハードウェア制御は元のデモと同じです（モーター GPIO 17、舵サーボ `pwmchip0/pwm0` 50 Hz） |
| `make_icon.py` | `icon.ico` / `icon.png` を生成 |

## ビルド
```
pip install paramiko pyinstaller pillow
build_exe.bat
```
ソースから直接実行する場合：`python boat_gui.py`（paramiko が必要です）。

## ライセンス
[MIT](LICENSE) © 2026 Denny Hsu
