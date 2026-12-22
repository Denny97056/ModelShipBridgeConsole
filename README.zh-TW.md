<img src="icon.png" width="96" align="right">

# 模型船船橋操控台（Model Ship Bridge Console）

[English](README.md) | **繁體中文** | [日本語](README.ja.md)

仿照商船、軍艦船橋設計的 Raspberry Pi 5 模型船操控台。
原本要手動連 Wi-Fi、`ssh`、`sudo python3 …`，再用方向鍵操船；現在按一個按鈕就全部完成。

## 下載
**到 [Releases](../../releases/latest) 下載 `ModelShipController.exe`**。支援 Windows 10/11，不用安裝，也不用裝 Python。

> **第一次使用：** 請在［設定］填入一次 SSH 密碼和 Wi-Fi 密碼，密碼寫在操作說明書裡。本 repo 不含密碼。
>
> exe 沒有數位簽章，Windows SmartScreen 可能跳出警告。按「其他資訊」→「仍要執行」即可。

![DUSK](docs/screenshot_dusk.png)

| DAY | NIGHT（警報中） |
|---|---|
| ![DAY](docs/screenshot_day.png) | ![NIGHT](docs/screenshot_night.png) |

## 快速上手
1. 照平常一樣接線、固定電池，按電源開關的「―」側，等 Pi 開機約 30 秒。
2. 打開 **ModelShipController.exe**，按 **［連線並啟動］**。程式會自己連 Wi-Fi、用 SSH 登入並啟動船上程式。
3. 上方狀態變成綠色「● 操控中」，就可以開始操船。
4. 收工時按 **［關閉 Pi 電源］**，等 60 秒倒數結束、出現可以關電源的提示後，再切開關。

勾選 **［模擬模式］**，沒有船也能練習或展示。

## 畫面說明
- **車鐘（Engine Order Telegraph）**：有 STOP 和 FULL AHEAD 兩檔。馬達只能開或關，所以 ASTERN 是灰色、不能用。
  藍色桿是你下的命令，外圈的三角是船回報的狀態；兩者不一致時三角會紅色閃爍並發出警報。
- **舵角指示器（Rudder Angle Indicator）**：左舷 PORT 紅色，右舷 STBD 綠色。藍色三角是下令的舵角，指針是船回報的實際舵角。
  要下舵令，可以點擊或拖曳刻度盤，也可以按 P35 … MID … S35 按鈕。
- **系統狀態**：連線、船上程式、主機、斷線保護（watchdog）、Pi CPU 溫度。
- **警報**：未確認的警報會紅色閃爍並響聲，直到你按 ACK 或 A 鍵確認為止。
- **DAY / DUSK / NIGHT**：切換配色。NIGHT 用暗琥珀色，晚上看不刺眼。
- 介面語言可以在中文、日本語、English 之間切換。

## 鍵盤
| 按鍵 | 動作 |
|---|---|
| ↑ / ↓ | AHEAD / STOP |
| ← / → | 向左舷 / 右舷轉舵 5°（步距可在設定中更改） |
| M | 正舵（MIDSHIPS） |
| 空白鍵 / 0 / Esc | **緊急停止**（STOP + MIDSHIPS） |
| A | 確認警報 |

## 安全機制
船上超過 1 秒沒收到筆電的訊號，就會自己停掉推進器，例如 Wi-Fi 斷線、筆電睡眠或程式當掉的時候。車鐘會跟著回到 STOP，推進器**不會**自己重新啟動。

## 第一次下水前
- 先把船架起來，或把螺旋槳拆掉再測試。
- 如果畫面上的 PORT/STBD 和實際的舵方向相反，到［設定］勾選「Reverse rudder direction」。
- 實際量一下伺服打到極限（0.5）時的舵角，填到「Rudder at limit [deg]」，指示器上的度數才會準。

## 設定
［設定］可以修改 Pi IP、使用者名稱、密碼、Wi-Fi SSID、PWM chip 與 channel、馬達 GPIO、舵角換算、中立微調和 watchdog 時間。
設定存在 exe 同一個資料夾的 `config.json`。密碼在裡面是明碼，這個檔案不要外流。

## 檔案說明
| 檔案 | 用途 |
|---|---|
| `boat_gui.py` | 操控台畫面（筆電端） |
| `boat_link.py` | 設定、Wi-Fi 連線、SSH 與模擬通訊 |
| `boat_agent.py` | 船上程式。每次連線時自動上傳到 Pi 的 `~/boat_gui/` 並用 sudo 啟動。控制硬體的方式和原本的 demo 程式相同：馬達接 GPIO 17，舵機用 `pwmchip0/pwm0`、50 Hz |
| `make_icon.py` | 產生 `icon.ico` / `icon.png` |

## 自行打包
```
pip install paramiko pyinstaller pillow
build_exe.bat
```
直接從原始碼執行：`python boat_gui.py`（需要 paramiko）。

## 授權
[MIT](LICENSE) © 2026 Denny Hsu
