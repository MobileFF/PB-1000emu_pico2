# 変更履歴

このファイルは `git` のコミットログとは別に、ユーザー向け・開発者向けの主な変更点をまとめた
ものです。日付は変更が行われた（おおよその）日を示します。GitHub へは変更のたびに直接
push される運用のため、バージョン番号や「未リリース」の区分けは設けず、作業のまとまりごとに
日付見出しで記録します。

---

## 2026-11-28

### 追加

- **Bluetooth キーボード対応（Pico 2 W のみ）**（`mp/bt_keyboard.py`・`mp/emulator_menu_bt.py`・
  `src/modbt_sm.c`・`src/modbt_classic.c`）: BLE と Bluetooth Classic のキーボードを登録して使えるように
  した。登録は Win+F7 メニューの新しいカテゴリ **Bluetooth** から行い、パスキーまたは PIN は液晶に表示
  される。最大4台を Pico 本体（`/bt_keyboards.json`）に記憶し、次回からはキーを押せば自動で再接続する。
  USB キーボードがない場合は `pb1000.ini` の `[bluetooth] pair_on_boot = true` で、起動時にペアリング
  画面を開ける。詳細は [Usage Guide](doc/usage_guide.md) の「Bluetooth キーボード」参照。
- **`pb1000.ini` に `[bluetooth]` セクションを追加**: `enable`（既定 `true`）、`pair_on_boot`（既定
  `false`）。詳細は [設定ファイルガイド](doc/config_guide.md) 参照。
- **`hd61700.inject_usb_key(code, pressed)`・`hd61700.inject_kbd_report(buf)`**: USB HID のキーコード、
  または 8 バイトのブートキーボードレポートを、USB キーボードと同じキーマップ経由で入力する。

### 変更

- **Pico 2 W 版ファームウェアに Bluetooth を組み込んだ**（`src/micropython.cmake`）: これまでは RAM 節約の
  ため無効にしていた。組み込みにより GC ヒープが約 11KB 減る。不要な場合は `-DPB1000_ENABLE_BT=OFF` で
  ビルドする（[Build Guide](doc/build_guide.md) 参照）。無印 Pico 2 版は変わらない。
- **[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) に BTstack を追記**: Pico 2 W 版ファームウェアに
  リンクされる BTstack と、そのライセンス（Raspberry Pi 製品向けの使用許諾を含む）を記載した。

---

## 2026-11-14

### 変更

- **仮想 FDD（MD-100）層を独立実装に置き換え**（`mp/md100_volume.py`・`mp/md100_link.py`）:
  これまでの `mp/md100_dos.py`・`mp/fdd_protocol.py` は、ライセンスの明示がない Piotr Piatek 氏の
  PB-1000 エミュレータのソースコードを移植したものだったため削除し、MD-100 のディスク形式と
  通信プロトコルの機能仕様から書き直した実装に置き換えた。ディスクイメージの形式は変わらず、
  既存のイメージはそのまま使える。詳細は [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) 参照。
- **`ext/bank_loader.py`・`ext/vram_loader.py` を新しい仮想 FDD 層に合わせて更新**: 動作は変わらない。
  これらを SD カード（`/sd/ext/` やプロファイル配下の `ext/`）や `/ext/` にコピーして使っている場合は、
  ファームウェアの更新と同時に差し替えること。古い版は削除されたモジュールを import するため、
  新しいファームウェアでは読み込みに失敗する（逆に、新しい版は古いファームウェアでは動かない）。

### 修正

- **APPEND モードで開いたファイルの最終レコードが 1 バイト欠ける不具合を修正**: 追記のために
  返す最終レコードの内容から、末尾の有効な 1 バイトが落ちていた（"ABC" が "AB" になる）。
- **ディスクイメージの範囲外のセクタを読み書きするとエラーを返すようにした**: セクタ読み出しは
  「不正コマンド」(0x20)、書き込みは「書き込み禁止」(0x02) を返す。

---

## 2026-11-08

### 追加

- **PIO-USB で USB ハブ経由のキーボードに対応**（`src/usb_host/tusb_config.h`）: ハブの先に
  つなげる機器を 1 台から 4 台に増やした（ハブに内蔵されたカードリーダー等も 1 台に数える）。
  GP4/GP5 に直接つなぐと認識しないキーボード（ワイヤレスキーボードの受信機を含む）でも、
  ハブを挟むと認識する場合がある。詳細は
  [Hardware Guide §8](doc/hardware_guide.md#8-usb-キーボード) 参照。
- **USB キーボードの診断用関数とテストスクリプトを追加**（`src/usb_host_core.c`・
  `src/modusb_host.c`・`mp/test/usb_kbd_diag.py`）: 接続した機器の VID:PID、HID インターフェースの
  種類（キーボード／マウス等）とレポートディスクリプタ、受信した生のレポート、接続処理で送った
  直近のセットアップパケット（PIO-USB のみ）を `usb_host.dev_info()`・`hid_info()`・
  `hid_reports()`・`setup_log()` で読める。キーボードが反応しない原因（接続処理の途中で
  止まる、キーボードとして扱えるインターフェースがない、レポートの形式が違う）の切り分けに使う。
  全ボード共通。

### 修正

- **PIO-USB の SOF（1ms ごとのフレーム開始）の間隔がずれる不具合を修正**（`src/usb_host_core.c`）:
  これまでは前のフレームの処理が終わった時刻から 1ms 後を次の SOF にしていたため、間隔が
  1ms より長くなり、割り込みの遅れの分だけ前後にもずれていた。USB ハブはこのずれを
  フレームの終わりでの通信とみなしてポートを無効にするため、ハブ経由の機器が途中から
  応答しなくなっていた。SOF を正確に 1ms 間隔で送るようにした。

### 変更

- **PIO-USB ライブラリを 0.7.3 に更新**（`src/usb_host/pio_usb/`、
  [PROVENANCE.md](src/usb_host/pio_usb/PROVENANCE.md) 参照）。
- **`usb_host.init()` に clk_sys を kHz で指定する省略可能な引数を追加**（`src/modusb_host.c`）:
  省略時は従来どおり 252MHz。RP2350-PiZero では無視する。

---

## 2026-11-03

### 追加

- **Waveshare RP2350-PiZero に対応（実験的）**: オンボードの DVI 出力（HDMI 端子）に
  PB-1000 の画面を表示するボード向けのビルドを追加した。物理 LCD・タッチパネルは使わない。
  `bash bldfrm.sh pizero` でビルドし、`firmware/firmware_pb1000_pizero.uf2` を出力する
  （引数なしの Pico 2 W / Pico 2 向けビルドは変更なし）。詳細は
  [Hardware Guide §10](doc/hardware_guide.md#10-waveshare-rp2350-pizeroオンボードdvi出力実験的) 参照。
  - 画面: 320×240 を 640×480（60Hz）に 2 倍で出力する。液晶部分は液晶 VRAM を走査線ごとに
    読み取って表示し、起動時のプロファイル選択画面・Win+F7 エミュレータメニュー・
    F1 セットアップメニュー・FunKeyBar・ベゼル・ステータス表示・常時時計／メモリ表示は、
    液晶の上に重ねる 320×240 の画面（同時に 16 色まで）に描く。
  - `pb1000.ini` の `[display] driver=DVI` で使う。設定ファイルの雛形 `mp/pb1000_pizero.ini` を追加。
  - `[display] scale` に 320 ドット幅に収まらない倍率（`2.0` 等）を指定した場合は、起動時に
    収まる最大の倍率（320/192 ≒ 1.67）へ縮小する。
  - 常時メモリ表示は、右上の時計と重ならないよう時計の下の行に表示する（Pico 2 / Pico 2 W は
    従来どおり上部中央）。
  - USB キーボードはボードの USB-PIO コネクタ（PIO-USB、GP28/GP29）に接続する。REPL は
    USB-C（CDC）または UART0（GP0/GP1）。
  - 40 ピンヘッダに USB-A コネクタを外付けする場合向けに、PIO-USB を GP22/GP23 に割り当てた
    `firmware/firmware_pb1000_pizero_gp22.uf2`（`bash bldfrm.sh pizero gp22`）も用意した。
    配線の確認用にテストスクリプト `mp/test/pio_usb_gp22_test.py` を追加。
  - オンボード microSD（SPI1: SCK=GP30、MOSI=GP31、MISO=GP40、CS=GP43）を `/sd` にマウントする。
  - RS-232C（PIO UART）は pio2（ステートマシン 8/9）を使う（pio0 = DVI、pio1 = PIO-USB）。
  - フラッシュへの書き込み中（RAM プロファイルの保存等）も DVI 表示を続ける。
  - WiFi を搭載しないため、NTP による時刻合わせはできない。
  - 新規ファイル: `src/dvi_display.c/.h`・`src/moddvi_display.c`・`src/libdvi/`（PicoDVI 由来、
    BSD-3-Clause。`src/libdvi/PROVENANCE.md` 参照）・`src/boards/WAVESHARE_RP2350_PIZERO/`。
  - 確認用: `dvi_display.timing_info()`・`dvi_display.pio_debug_info()`・`usb_host.debug5()`、
    テストスクリプト `mp/test/test_dvi_display.py`（カラーバー）・`test_dvi_init_trace.py`・
    `test_dvi_lcd_vram.py`・`test_dvi_pio_fdebug_colorbar.py`。
- **PIO-USB の D+ ピンをビルド時に指定できるようにした**（`src/usb_host_core.c` の
  `PB1000_PIO_USB_DP_PIN`、D- は D+ の次の番号）。既定は従来どおり GP4、pizero ターゲットは GP28。

### 改善

- **USB キーボードのキー入力の反応を改善**（`mp/main_entry.py`）: これまで USB キーボードの
  処理はメインループ 1 周に 1 回だけで、ループ 1 周（CPU の実行と画面更新）が長いと、
  キーを押した・離したことがエミュレータに届くまで遅れていた。CPU を `step_chunk`
  （既定 2048 ステップ）実行するごとにも処理するようにした。全ボード共通。

### 修正

- **SD カードの連続読み出しの終了処理を修正**（`mp/sdcard.py`）: 読み出し停止コマンド
  （CMD12）の後、カードの処理完了を待ってから次のコマンドを送るようにした。
- **SD カードのルートに UTF-8 で読めない名前のファイルがあると、エミュレータメニューの
  Full Capture 等が `UnicodeError` で止まる不具合を修正**（`mp/emulator_menu_capture.py`・
  `mp/emulator_menu_display_actions.py`・`mp/emulator_menu_system_actions.py`）: SD カードの
  有無をルートの一覧（`os.listdir("/sd")`）ではなく `os.stat("/sd")` で判定するようにした。

### 変更

- MODE 領域（&H6F51〜53）への書き込みを REPL に出力するログ（`[investigate]`）を削除
  （`mp/main_entry.py`）。

### その他

- `firmware/` の全ファームウェア（`firmware_pb1000_pico2w.uf2`・`firmware_pb1000_pico2.uf2`・
  `firmware_pb1000_pico2w_native_usb.uf2`・`firmware_pb1000_pico2_native_usb.uf2`・
  `firmware_pb1000_pizero.uf2`）を更新し、`firmware_pb1000_pizero_gp22.uf2` を追加。

---

## 2026-10-27

### 追加

- **PC Link: Pico 2 W では WiFi でも接続できるように**: `pb1000.ini` の `[wifi] ssid` が
  設定されていれば、PC Link 画面に入ると WiFi に接続し、画面に表示される IP アドレス
  （ポート 8100）と 4 桁の PIN で PC から接続できる。シリアルポートも同時に使える。
  - 実機側（`mp/pc_link.py`）: 接続の経過（経過秒数・再試行回数）を画面に表示し、接続に
    失敗した場合は自動で再試行する（最大 45 秒）。PIN は F2 のたびに変わり、誤った PIN の
    接続は拒否する。同時に接続できる PC は 1 台。PC Link 画面を抜けると WiFi も切断する。
  - PC 側: `tools/device_files_gui.py` の **Port / WiFi** 欄に IP アドレスを入力して接続する
    （PIN を入力）。接続できた IP アドレスは記録して次回から一覧に表示する
    （`~/.pb1000_device_files.json`）。一覧には実機の名前 `pb1000.local`（mDNS）も表示
    されるが、名前を解決できない環境では PIN を聞く前にその旨を表示する。
    `tools/pc_link.py` は `--port <IPアドレス> --pin <PIN>` で WiFi 接続する。
  - 通信は暗号化されない（PIN による接続制限のみ）。
  - 詳細は [Usage Guide](doc/usage_guide.md) の「F2: PC Link」参照。

### 修正

- **PC Link 画面が ESC キーや表示の更新に反応しなくなることがある不具合を修正**
  （`mp/pc_link.py`）: `mpremote` 等が切断時にシリアルポートへ送る制御文字（`\r\x02`）が
  残っていると、実機が PC からの次の要求行を待ち続けてしまい、その間 ESC キーや画面の
  更新（WiFi の接続経過の表示など）が止まっていた。シリアルポートからの受信を 1 バイト
  ずつ待たずに読む方式に変更した。

### その他

- `firmware/firmware_pb1000_pico2w.uf2`・`firmware/firmware_pb1000_pico2.uf2` を更新
  （2026-10-25 以降の `mp/*.py` の変更をフリーズ済みで含む）。以前これらのファイル
  （`pc_link.py`・`boot_session.py`・`setup_menu.py`・`emulator_menu.py`）を
  `mpremote cp` で実機に置いていた場合は、`mpremote rm` で削除すること（フラッシュ上の
  ファイルがフリーズ版より優先されるため）。

---

## 2026-10-25

### 追加

- **PC Link: SD カードを実機に挿したまま、PC の GUI ツールからファイルを操作できるように**:
  起動時のプロファイル選択画面で **F2** を押すと PC Link モードになり、REPL 用のシリアル
  ポート（既定のビルドでは USB-C）経由で PC とファイルをやり取りできる。
  - 実機側: `mp/pc_link.py`（新規、フリーズ対象に追加）。プロファイル選択画面
    （`mp/boot_session.py`）に F2 を追加し、戻ったときにプロファイル一覧を再読み込みする。
  - PC 側: `tools/device_files_gui.py`（新規、`tools/launcher.py` に「Device Files (PC
    Link)」として追加）。ディスクイメージを MD-100 Disk Image Utility で直接編集して
    書き戻す・スクリーンショットのプレビューとダウンロード・RAM プロファイルのダウン
    ロード／アップロード／削除ができる。通信部分は `tools/pc_link.py`（新規、コマンド
    ラインでも使える）。PC 側には pyserial が必要。
  - エミュレータ起動前にだけ使えるモードなので、使用中のファイルを書き換えることはない。
    アップロードは CRC を確認してから元のファイルを置き換える。
  - 同じシリアルポートを他のプログラム（起動したままの `mpremote ... run main.py` 等）が
    開いていると通信できないため、Linux では Connect 時にそれを検出して、使用中の
    プログラムを表示する。
  - 詳細は [Usage Guide](doc/usage_guide.md) の「F2: PC Link」参照。

### 改善

- **エミュレータメニュー（Win+F7）の画面描画で、全画面を一旦黒く消さないように変更**
  （`mp/emulator_menu.py`）: 従来はカーソルを1つ動かすたびに全画面を黒で塗りつぶして
  から全項目を描き直していたため、操作のたびに画面が一瞬消えて見えていた。
  - カーソル移動時は、選択が外れる行と選択される行の2行だけを描き直すようにした
    （描画量は画面全体の約1割）。
  - 項目の実行後やサブメニューの表示時など、画面全体を描き直す場合も、先に黒で
    消さず、見出し・各行・空き領域・メッセージ欄をそれぞれの背景色で上から描くように
    した。最終的な画面の内容は従来と同じ。
  - HDMIミラー出力でも同じく差分だけが送られる（受信側は描画済みの内容の上に
    重ねて描くため、変更不要）。
  - ディスク選択・メニュー内の各設定画面は、まだ従来どおり全画面を消してから描き直す。
- **起動時のプロファイル選択画面でも、↑↓キーのたびに全画面を黒く消さないように変更**
  （`mp/boot_session.py`）: 上記のエミュレータメニューと同じ方式。カーソル移動時は
  選択が外れる行と選択される行の2行だけを描き直す。一覧がスクロールしたときや、
  F1セットアップメニュー・F2 PC Linkから戻ったときの全体描画も、先に黒で消さずに
  上から描く。
- **F1セットアップメニューでも、操作のたびに全画面を黒く消さないように変更**
  （`mp/setup_menu.py`）: 同じ方式。項目一覧のカーソル移動は2行だけを描き直し、
  一覧のスクロールや項目の変更後、画面の切り替え時も黒で消さずに上から描く。
  文字列・数値の入力画面はキー入力のたびに入力行だけを、確認画面・保存完了画面も
  黒で消さずに描く。

---

## 2026-10-20

### 修正

- **エミュレータメニュー（Win+F7）の最上位画面で、ESCキーによる終了を無効化**
  （`mp/emulator_menu.py`）: ESCキーはPB-1000本体のBRKキーに割り当てられている
  ため、ESCでメニューを閉じた直後にCPUの実行が再開する瞬間、まだESC/BRKキーが
  物理的に押されたままだと実行中のBASICプログラムにBREAKがかかってしまう
  不具合があった。最上位画面ではESCキーを無効化し、メニューを閉じるには
  **Exit** 項目の選択のみとした。サブメニュー（Toggles/Storage/Display/
  System）内でのESCキーによる「1つ前の画面に戻る」動作は変更していない
  （CPUの実行再開を伴わないため対象外）。
- **メニュー画面上部のキー案内表記「EXE」「BRK」を「Enter」「ESC」に修正**
  （`mp/emulator_menu.py`・`mp/emulator_menu_debug.py`・
  `mp/emulator_menu_display_actions.py`・`mp/emulator_menu_system_actions.py`・
  `mp/emulator_menu_ram.py`・`mp/disk_select_ui.py`・`mp/boot_session.py`・
  `mp/setup_menu.py`）: これらの画面はUSB HIDキーボードのEnterキー
  （スキャンコード0x28）・Escキー（0x29）を直接読み取って操作するもので
  あり、PB-1000本体のEXE/BRKキーの意味とは独立している。表記を実際に
  押すべきキーに合わせて修正。

### ドキュメント

- `doc/emulator_menu_guide.md`・`doc/emulator_menu_guide_en.md`を上記2点に
  合わせて更新: キー案内表(EXE/BRK→Enter/ESC)、最上位画面でのESC無効化の
  説明、「困ったときは」節の手順（ESCではなくExitでメニューを閉じる）。
  また、Full Captureの説明に残っていた古い「PPM」表記を`PNG`に修正
  （`doc/usage_guide.md`は2026-10-19に修正済みだったが、このガイドには
  反映されていなかった）。
- `doc/usage_guide.md`・`doc/usage_guide_en.md`・`doc/dev_guide.md`・
  `doc/dev_guide_en.md`・`doc/config_guide.md`・`doc/config_guide_en.md`に
  残っていた同種の古い「EXE」「BRK」表記も合わせて修正。

---

## 2026-10-19

### 修正

- **エミュレータメニューの Storage > Full Capture を高速化**（`mp/
  emulator_menu_capture.py`）: 実機で完了まで1分前後かかっていた。実際のPB-1000
  画面内容は出力ピクセル全体のごく一部（デフォルト設定で1割前後）に過ぎず、
  残りの大部分（ベゼルの縁取り・ファンクションキーバーの背景や枠線など）は
  1色または列位置だけで決まる単純なパターンのため、それらをPython側の
  1ピクセルずつのループではなく、まとまった範囲への一括代入で描画するように
  変更。生成されるPNGの内容は変えていない。
- **Full Captureのファンクションキーバー部分に文字（キーラベル）が描画されない
  不具合を修正**（`mp/emulator_menu_capture.py`）: 上記の高速化以前から、枠と
  塗りつぶしのみで文字が一切描画されない状態だった。実機のファンクションキーバー
  描画ロジック（`funckey_bar.py`の`FuncKeyBar.draw()`）を、実ディスプレイの
  代わりに使い捨ての`framebuf.FrameBuffer`に対して実行することで、キー塗り・
  ラベル・枠線を実機と同じ内容で再現するよう修正。

### ドキュメント

- `doc/usage_guide.md`・`doc/usage_guide_en.md`の「画面全体のキャプチャ
  （Full Capture）」節が「PPM画像として保存」という古い記載のままだったため
  `PNG`に修正し、上記2点の変更内容も追記。

---

## 2026-10-18

### 追加

- **RAMオートセーブの起動時キャッシュ復元動作を設定可能に**（`[emulator]
  ram_autosave_restore`、デフォルト`prompt`）: `prompt`（画面で確認、既存動作）/
  `yes`（常に自動で復元）/`no`（常に復元しない）から選択できる（`mp/config.py`・
  `mp/main_entry.py`）。
- **F1 BIOS風セットアップメニューに`ram_autosave`関連3項目を追加**
  （`mp/setup_menu.py`の`SCHEMA`に`ram_autosave`/`ram_autosave_log`/
  `ram_autosave_restore`を追加）。以降、新しい設定項目を追加する際は必ず
  このメニューにも反映する運用とする（`doc/dev_guide.md`「設定マージ」節）。
- **NTP時刻同期の切り分け用テストスクリプトを追加**（`mp/test/
  test_ntp_timesync.py`）: WiFi接続・NTPサーバー応答・タイムゾーン適用・Pico
  RTC設定の各段階を個別に確認できる。実行中のPB-1000側時刻を確認する
  `ntp_sync.read_pb1000_clock()`も追加。
- **キーマップエディタ（`tools/keymap_editor.py`）が`keymap.map`（実機が読み込む
  形式）を直接開いて編集・保存できるように**: これまでは`keymap.json`という
  別の編集用形式でしか編集できず、「Export for Device」コマンドで別途
  `keymap.map`へ書き出す必要があったが、この変更により通常の運用では
  `keymap.json`自体が不要になった。既存の`keymap.json`しか持っていない場合は
  「Import legacy keymap.json…」コマンドで一度取り込める。起動時に自動で開く
  ファイルも`mp/keymap.map`優先に変更。

### 修正

- **変数領域スナップショット（`VarAreaAutosave`、watch 3）の実機不具合を複数修正**
  （`mp/ram_autosave.py`）:
  - CALモードの判定条件を、`references/sysvars.txt`記載の`MODE`バイト（`&H6F51`）
    bit4（CALC）ではなく、実機検証で確認した「全ビット0」に修正。
  - CALプロンプトでアイドル状態が続くと継続的にフラッシュが発生していた問題を、
    直前に書き込んだ内容とのチェックサム比較によるダーティチェックで解消。
  - ファイル領域キャッシュ（watch 1/2）が存在しない場合、変数領域キャッシュ
    （watch 3）の復元が丸ごとスキップされてしまう不具合を修正（両者を独立に
    復元するよう変更）。
  - 変数領域の内容バイトだけでなく、その内部構造（数値・文字列変数テーブルや
    FOR/GOSUBスタックの現在位置を示す18バイトのポインタ群、`&H692F`〜`&H6940`）
    も一緒にスナップショット・復元するよう修正。内容バイトは復元されていても
    このポインタが古いままだと、ROM側が変数を未定義（値0）として扱ってしまう
    不具合があった（キャッシュファイル形式が変わったため、先頭にマジック
    バイトを追加し、旧形式のキャッシュは安全に破棄するようにした）。
- **起動中の時計表示（`[overlay] show_clock`）を廃止し、実行中のみ表示するように
  変更**（`mp/boot_status.py`・`mp/clock_overlay.py`・`mp/main_entry.py`）:
  NTP同期が完了する前の時刻（Pico内蔵RTC）を表示しても意味が無いため。これに
  伴い、起動時計とランタイム時計の文字幅の差によるグレー残り描画（西暦の上2桁
  だけ色が異なる）も解消。
- `[emulator] ram_autosave_log`有効時に出力されていた`vararea ready ...`形式の
  診断用トレースログを削除（その他のram_autosaveログは維持）。
- **`USE_PIO_USB=OFF`（ネイティブUSB版）ビルド手順に潜んでいた不具合を修正**
  （`CLAUDE.md`・`doc/build_guide.md`・`doc/build_guide_en.md`）: `CMAKE_ARGS="..."`
  を`BOARD=`/`USER_C_MODULES=`と同時に`make`のコマンドラインへ直接指定すると、
  GNU Makeの仕様でMakefile内部の`CMAKE_ARGS += ...`（`BOARD=`/`USER_C_MODULES=`
  がcmakeへ渡る仕組みそのもの）が丸ごと上書きされ、ボード判定が無印Raspberry Pi
  Pico(RP2040)のデフォルトにフォールバックし、PB-1000本体のCコードを一切含まない
  ビルドが生成されてしまう（ビルド自体はエラー無く成功するため気付きにくい）。
  以前のドキュメント自体にこの誤った手順が書かれていたため、実際にネイティブ
  USB版をビルドした際に発覚した。cmakeの明示的な設定を別コマンドとして先に
  実行する安全な手順に修正。

### ドキュメント

- `doc/config_guide.md`（設定リファレンス）の`[emulator]`セクションに
  `ram_autosave`/`ram_autosave_log`/`ram_autosave_restore`の記載が無かったため
  追加（既存の`ram_autosave`/`ram_autosave_log`も含め、元々未記載だった）。
- `tools/launcher.py`・`doc/keymap_guide.md`・`doc/keymap_guide_en.md`の
  キーマップエディタに関する説明が、上記の`keymap.map`直接編集対応後も
  `keymap.json`前提のままだったため更新。`keymap_guide.md`の`keymap.map`
  検索優先順位の記載が実際と逆（SDカード優先と記載されていたが、実際は
  2026-10-17以降フラッシュ優先）になっていたのも合わせて修正。

---

## 2026-10-17

### 追加

- **`mp/*.py` の大半をファームウェアへフリーズ**（`src/manifest_freeze.py`新規・
  ビルド手順更新）: `boot.py`/`main.py`/`ext/`配下を除く約40ファイルをビルド時に
  バイトコード化してフラッシュへ焼き込み、起動時の`import`コンパイルを省略する
  ことで、起動シーケンス中のGCヒープ断片化による`MemoryError`を大幅に抑制した。
  `main.py`は`pyexec_file_if_exists()`がフリーズをファイルシステムより優先する
  特性上フリーズ対象から除外し、本体を`main_entry.py`（通常のフリーズ対象
  モジュール）へ分離、`main.py`は3行のランチャーのみに縮小した。
- **ROM (`rom0.bin`/`rom1.bin`) ・`keymap.map`をフラッシュに無い場合SDカード
  （`/sd/roms/`）からも読み込めるように**（`mp/main_boot.py`・`mp/keymap.py`）:
  検索順はフラッシュ優先、無ければSDへフォールバック。
- **RAMオートセーブのフラッシュ発生ごとのログ出力を復活**（`[emulator]
  ram_autosave_log`、デフォルト`false`）: ヒープ削減のため一旦削っていたが、
  オプトイン設定として復活。
- **RAMオートセーブのキャッシュ復元を、プロファイル本体の保存ファイル
  （`ram0.bin`/`ram1.bin`）にも反映するように**（`mp/ram_autosave.py`
  `commit_to_profile()`）: 従来は復元後も「次回起動時にまたキャッシュから
  復元される」状態がプロファイル本体に反映されないままだったが、復元が
  成功したら即座にプロファイル本体へコミットし、キャッシュを破棄するよう
  変更。万一キャッシュが失われても、直近の復元内容がプロファイル側に
  残る。
- **キーマップエディタに「Export for Device」コマンドを追加**
  （`tools/keymap_editor.py`）: 編集用JSONから実機配備用の`keymap.map`を
  書き出す（Ctrl+E）。

### 修正

- **ファンクションキーバー（LCKEY〜CALCのタッチバー）を、SDカードから
  読み込むと表示が崩れる不具合を修正**（`mp/funckey_bar.py`）: 原因は
  SDカードのSPI読み込みとLCDへのSPI書き込みを交互に行うことによる
  バス上の電気的干渉と見られる（調査の詳細はコミット対象外の調査記録
  参照）。画像ファイル（`fkbar.raw`）を一切使わず、`fill_rect()`/
  `draw_text()`によるコード描画に置き換えることで、この種の崩れが
  起きる経路自体を無くした。配色は実機の参考写真から実測した値を
  使用。これに伴い`mp/emulator_menu_capture.py`のフルキャプチャ機能も
  ファイル読み込み無しの計算方式に書き換えた。

### 変更

- **ヒープ削減: `keymap.json`方式を廃止し、コンパクトな`keymap.map`
  形式に変更**（`mp/keymap.py`・`tools/keymap_editor.py`）: カスタム
  キーマップを`json.load()`で読み込むと、実際のデータ量（数百個の
  整数・文字列）に対して、汎用JSONツリー構築のオーバーヘッド（エントリ
  ごとの辞書オブジェクト・キー文字列の重複）で約17KBのGCヒープを消費
  することが実機で判明したため。`tools/keymap_editor.py`は引き続き
  人間が編集しやすいJSON形式で保存・読み込みし、「Export for Device」
  でこの軽量形式を書き出す。キー表示ラベル（`get_label()`）もC側の
  `hd61700.get_key_label()`を参照するように変更し、USB_MAP/ADV_MAP
  辞書を設定完了後に解放する`release_maps()`を追加。
- **ヒープ削減: VFDD（仮想FDD）有効時にPythonヒープ上へも保持していた
  ROMコードのコピー（`keep_copy`機構）を削除**（`mp/pb1000.py`・
  `mp/pb1000_fdd.py`・`mp/main_boot.py`）: CPUコア（C側）は独立した
  固定バッファへROMデータをコピー済みで、Python側の保持に実際の利用箇所
  が無かったため、VFDD有効プロファイルで約38KBのヒープを削減。

---

## 2026-10-16

### 修正

- **3バンク構成プロファイル（`bank23`等）で、空き容量は十分あるのに
  起動時に`MemoryError`になる不具合を修正**（`src/modhd61700.c`）:
  バンク1〜3用バッファの動的確保（GCヒープからの`m_malloc()`）が、
  起動シーケンス中に積み上がった生きたオブジェクトによる外部
  フラグメンテーションで、合計の空き容量が足りていても32KB連続した
  空きブロックが見つからず失敗することがあった。`rom0_buf`/
  `rom1_buf`/`ram_buf`と同じ、ビルド時に確保する固定サイズの静的配列
  （96KB、GCヒープ外）に変更し、バンク確保が原理的に失敗しなくなった。
  トレードオフとして、バンクを一切使わないプロファイルも含め、全
  プロファイルが常に96KB分のGCヒープを失う（ファームウェア再ビルドが
  必要）。
- **RAMオートセーブで、ファイル領域の内容を追跡するネイティブdirty
  監視（watch 2）の範囲が、拡張RAM(bank1)側の境界ポインタ更新のたびに
  無条件で再アームされ、直前に蓄積していた未フラッシュの差分範囲を
  破棄してしまう不具合を修正**（`mp/ram_autosave.py`
  `_resync_ranges()`）: SAVE直後の電源断で保存内容が空になる不具合の
  根本原因だった。再アームは監視範囲が実際に変化した場合のみ行うよう
  修正し、あわせてフラッシュのデバウンス時間を800ms→300msへ短縮。
- **プロファイル選択後の既定プロファイル（`default_profile`）が
  `pb1000.ini`に保存されず、再起動のたびに固定値へ戻ってしまう挙動を
  変更**（`mp/boot_session.py` `save_default_profile()`新規）:
  選択確定のたびに実際に使ったプロファイルを自動保存するように
  した。ファイル書き込みは一時ファイル書き込み→`os.rename()`方式に
  しており、途中で例外が発生しても`pb1000.ini`本体が破損しないように
  している。

### 変更

- **ヒープ削減: ファームウェア（C拡張モジュール）が提供する機能の
  有無を実行時に確認する`hasattr(cpu_core/lcd_c/usb_host/hd61700, ...)`
  ガードをプロジェクト全体から撤去**（`mp/pb1000.py`・
  `mp/pb1000_state_io.py`・`mp/pb1000_fdd.py`・`mp/lcd_controller_c.py`・
  `mp/main_boot.py`・`mp/emulator_menu.py`・`mp/emulator_menu_capture.py`・
  `mp/hdmi_menu_mirror.py`）: フォールバック分岐のバイトコードが
  `.mpy`に両方含まれて残るため、むしろファイルサイズが増えることが
  実測で判明。`mp/*.py`とファームウェアのバージョンが食い違っている
  場合は、古い実装へ静かに縮退するのではなく`AttributeError`で即座に
  気づけるようにする方針へ変更（要ファームウェア再ビルド）。
- **RGB565⇔RGB332変換・USBスキャンコード→表示ラベル変換を、複数ファイル
  に重複していたPython実装からC拡張モジュール側の共通実装へ統合**
  （`src/modlcd_controller.c`・`src/modhd61700.c`・`mp/emulator_menu.py`・
  `mp/hdmi_menu_mirror.py`）。

---

## 2026-10-14

### 追加

- **Win+PageUpでRAMオートセーブの累積統計を表示する機能を追加**（`mp/ram_autosave.py`
  `stats_summary_line()`・`mp/main.py`）: 起動からのフラッシュ回数・書き込みバイト数・
  平均所要時間を、Win+F8のON/OFF表示と同じステータスバー（画面下）に約4秒間表示する。

### 修正

- **RAM オートセーブのキャッシュ復元が、追跡範囲外の古いバイト列でライブRAMを
  上書きしてしまう不具合を修正**（`mp/ram_autosave.py` `restore_from_cache()`）:
  差分フラッシュはHIMEM..DIRENの内容範囲だけを最新に保つため、それ以外の範囲は
  キャッシュ生成時点のまま古くなりうる。以前の実装はファイル全体を一括で
  `readinto()`していたため、この古いバイト列でOS作業変数等の正しいライブRAM内容を
  上書きしてしまい、復元直後にキー入力は効くものの内部動作が異常になる
  （リセットしても直らない）症状の原因になっていた。境界ポインタ12バイト＋
  キャッシュ自身に記録されたHIMEM〜DIRENの範囲だけを重ね書きするよう修正。
  併せて、拡張RAM(RAM1)側の復元で`f.read(32768)`が`MemoryError: ... allocating
  32769 bytes`で失敗する不具合も、`f.readinto()`へ切り替えて解消（`f.read(n)`は
  実機でこのサイズだとn+1バイトの内部確保が必要になるらしく、destinationバッファに
  直接書き込む`readinto()`ではこの問題が起きない）。
- **RAM オートセーブで、ファイル操作が全く無いBASICプログラム実行中もフラッシュが
  継続的に発生する不具合を修正**（`mp/ram_autosave.py` `_resync_ranges()`）:
  ファイル領域が拡張RAM(bank1)側まで伸びている場合の監視範囲下限が常に`0x8000`
  固定になっていたため、HIMEM自体がbank1側にあるプロファイルでは、HIMEM未満の
  BASIC自身の数値・文字列変数テーブル領域までファイル内容として誤監視しており、
  変数が更新されるたびに不要なフラッシュが発生していた。下限を`max(HIMEM, 0x8000)`
  に修正。起動時の復元処理も同様に、この範囲を復元対象から除外するよう修正。
- **Win+F8（オートセーブON/OFF）・Win+PageUp（統計表示）のメッセージが画面に
  表示されない不具合を修正**（`mp/main.py`）: 両方とも`system.set_status()`で
  メッセージを表示していたが、同じ仕組みを使うキー入力ラベル表示処理
  （`handle_key_status_and_capture()`）がメインループの後段で毎回呼ばれており、
  同一ループ内でメッセージを即座に上書きしていた。呼び出し順を入れ替え、
  Win+F7/F8/PageUpのメッセージが最後に設定されるようにして解消。
- **Win+F7（エミュレータメニュー）・Win+F8（オートセーブ切替）を押すと、
  それぞれマッピング先の物理キー（CAL・MEMO IN）も同時に入力されてしまう不具合を
  修正**（`src/modhd61700.c` `c_kb_process_usb_key()`）: Win+F11（リセット）には
  既にWin押下中は通常のキー入力を止める特別処理があったが、F7・F8には同様の
  処理がなく、Winコンボとキー入力が同時に発生していた。F11と同じ方式で、
  Win押下中はF7・F8の通常キー入力を止めるよう修正（ファームウェア再ビルドが
  必要）。
- **RAMプロファイル名表示が、RAMオートセーブの復元確認後およびエミュレータメニュー
  終了後に消えてしまう不具合を修正**（`mp/boot_status.py` `redraw_header()`
  （新規）・`mp/main.py`・`mp/emulator_menu.py`）: 画面左上のプロファイル名表示は
  起動時に1回描画されるだけで、それ以降の全画面クリア（復元確認プロンプトの
  消去・メニューを閉じた際の画面復元）で消えても再描画されていなかった。
  `pb1000.ini`の設定に従って再描画する`redraw_header()`を追加し、該当する
  全画面クリアの直後に呼ぶようにした。
- **SDカードの転送速度を改善**（`mp/display_init.py`・`mp/sdcard.py`）:
  データ転送が初期化用の400kHzハンドシェイクボーレートのまま行われていた
  不具合を修正し、専用の`SD_DATA_BAUD`（12MHz、兄弟プロジェクトMSX_emu_pico2の
  実機スイープ結果を流用）を導入。`readinto()`/`write()`も、データトークン
  待ちの先頭100回をビジーポーリングにし、チェックサムの読み書きを1バイト単位
  2回から2バイト単位1回にまとめて高速化。

---

## 2026-10-11

### 追加

- **PIO-USBホストモード（GP4/GP5）を追加し、デフォルトを切り替え**: USBキーボードホストを
  PIO-USB（GP4/GP5）に移し、ネイティブUSB-CポートをCDCデバイス（`mpremote`直結）として
  使えるようにした。`USE_PIO_USB`ビルドオプション（デフォルト`ON`）で有効・`OFF`で従来の
  ネイティブUSBホスト専用ビルドに戻せる。配線・ビルド手順は`doc/hardware_guide.md`・
  `doc/build_guide.md`を参照。既知の制限: 一部のUSBキーボードはPIO-USB方式で認識しない
  場合がある。

### 修正

- **GCヒープ上のバンクRAMバッファ用ポインタがGCのルートとして認識されていなかった不具合を
  修正**（`src/modhd61700.c`）: `bank1_buf`等を`MP_REGISTER_ROOT_POINTER()`でGCルート登録
  するよう変更。登録していない状態では、`gc.collect()`によってそのバッファが到達不能と
  誤判定され、別のPythonオブジェクトに再利用されてしまうことがあった。

---

## 2026-10-04

### 修正

- **`[joystick] key_fire1`/`key_fire2`デフォルト座標の不具合を修正**（`mp/main_input_joystick.py`
  `JoystickInputManager.DEFAULT_KEY_MAP`）: コメント・`pb1000.ini`の記載ではFIRE1=EXE、
  FIRE2=SHIFTとなるはずだったが、実際に書かれていた座標は`fire1: (10,1)`（実際はSPACE）・
  `fire2: (10,4)`（実際はEXE）であり、デフォルト設定のままではFIRE1を押すとSPACE、FIRE2を
  押すとEXEが入力される状態になっていた（`key_fire1`/`key_fire2`を明示的に設定していれば
  問題なかったため気づかれにくかった）。`fire1: (10,4)`・`fire2: (11,2)`に修正し、
  意図通りEXE/SHIFTになるようにした。
- **`[joystick]`のキー名指定（`bs`・`exe`・`menu`等）が実際には全く機能していなかった不具合を
  修正**（`mp/keymap.py`・`mp/main_input_joystick.py`）: `pb1000.ini`は複数文字の名前指定
  （`bs`, `exe`, `ans`, `shift`, `up`, `down`, `left`, `right`, `ins`, `brk`, `newall`,
  `menu`, `cal`, `cls`, `kana`等）を文書化していたが、名前解決を行う`_parse_joystick_key()`
  は1文字ラベルのみを収録する`keymap.KEY_MAP`と、存在しない`keymap.KEY_<名前>`モジュール
  定数しか見ておらず、これらの名前は常に解決失敗（エラーも警告も出さずデフォルト値へ
  黙ってフォールバック）していた。`keymap.py`に複数文字ラベル用の`NAMED_KEYS`辞書を追加し
  （`USB_MAP`/`ADV_MAP`から自動収集、ラベル表記が食い違う`brk`→`BREAK`のみ明示エイリアス）、
  `_parse_joystick_key()`から参照するようにした。`space`・`caps`・`eng`・`stop`・`func`・
  `contr.`・`in`・`out`・`calc`・`memo`・`memo in`・`lckey`・`f1`-`f4`等、ドキュメントに
  なかった名前も含め、`references/keyboard_layout.md`記載の特殊キーを名前指定で網羅できる
  ようになった。

### 追加

- **ジョイスティックの2ボタン同時押しへの任意キー割り当て（`[joystick_combo]`）を追加**
  （`mp/main_input_joystick.py`・`mp/pb1000.ini`）: `fire1+fire2 = exe`、
  `up+fire1 = brk`のように、2つ以上のボタンを同時に押した時だけ発火する専用のキーを
  定義できるようにした。より多くのボタンを含む組み合わせが優先され、組み合わせ成立中は
  該当ボタン個別のキー割り当てを発火しない。ポーリングを「ボタン毎に即時press/release」
  方式から「毎ポーリングで物理ボタン状態＋コンボ定義から目標キー集合を再計算し差分だけ
  press/release」方式（`_apply_state()`）に変更して実装（コンボ未設定時は従来と同じ挙動）。

---

## 2026-09-16

### 修正

- **`tools/md100_gui.py`／`tools/md100.py`: ディスク内BASICプログラムのデコードが正しく
  行われない不具合を修正**: MD-100ディスクイメージ内のBASICプログラム（Type B）を
  「内容表示」または「PCに取り出し」した際、トークンを平文に戻す`md100.py`の
  `print_basic()`に複数の不具合があった。
  - キーワードトークンが連続する箇所（例:`THEN`の直後の`GOTO`）でスペース補完が働かず
    `THENGOTO`のように連結表示されていた。文字列リテラルの前・`REM`コメントの直後・
    `&H`16進数リテラルの前でも同様にスペースが欠落し、`PRINT"HELLO"`／`REM====`／
    `CALL&H1000`のような出力になっていた。
  - **根本原因（最重要）**: PB-1000実機のROM逆アセンブル（`references/rom1.src`の
    キーワードテーブル、`&H88ED`-`&H8BC9`）と照合した結果、文字列関数用テーブル`_T6`・
    演算子用テーブル`_T7`の後半エントリのトークンコードが実機と大きくずれていた。
    `AND`/`OR`/`XOR`/`MOD`/`NOT`/`TO`/`STEP`/`USING`/`AS`/`APPEND`/`OFF`/`TAB`/`REV`/`NORM`
    および`CHR$`/`STR$`/`MID$`/`LEFT$`/`RIGHT$`/`INKEY$`/`HEX$`/`DATE$`/`TIME$`/`INPUT`/
    `DMS$`が誤ったコード位置に割り当てられており、実機で作成された本物のBASIC
    プログラムをデコードすると**別のキーワードとして誤表示、または文字化け**する状態
    だった。ROMの正しいコードに基づいてテーブルを再構築し、実機に存在しないと確認できた
    架空のキーワード`CSR`/`ALL`（実際は`NOT`/`XOR`のコードを不正占有していた）を削除。
  - サンプルディスクの実プログラム（`sample/basic/CLVRAM1.BAS`/`CLVRAM2.BAS`/
    `BNK23TST.BAS`）を使ったtokenize/decode往復テストで、修正前は複数箇所の不一致が
    あったが修正後は完全一致することを確認。

---

## 2026-08-31

### 追加

- **`[keyboard] poll_interval_ms`設定を追加**: USB HIDキーボードのポーリング間隔
  （`usb_host_core.c`のバックグラウンドタイマーが`tuh_task()`を呼ぶ周期）が
  従来8ms固定だったのを、iniファイル・起動時セットアップメニュー(F1)から調整
  できるようにした（デフォルト`8`で従来と同じ挙動）。値を小さくするほどキー入力の
  反応が良くなる（その分USBホスト処理の頻度が上がる）。キー入力の反応が鈍いと
  感じる場合の調整項目として、既存の`[emulator] active_step_count`/`loop_idle_ms`
  （EMULATOR MENU → Systemから調整可）と合わせて案内。

---

## 2026-08-25

### 修正

- **SDカード・タッチコントローラとのSPIバス競合を修正**（`mp/ili9341.py`/`mp/st7796.py`/
  `mp/display_init.py`）: `src/lcd_controller.c` のC側高速レンダラーには、毎回SDカード
  （GP15）・タッチ（GP16）のCSピンを明示的にHighへ強制する「SPI Bus Arbitration」処理が
  既にあったが、ベゼル・ステータスバー等のUI描画が使うPython側ドライバの`write_cmd()`/
  `write_data()`/`fill_rect()`には同等のガードがなかった。`_deselect_others()`を追加し、
  `display_init.py`からSD_CS/T_CSのPinオブジェクトをドライバへ渡すよう修正。
- **FuncKeyBar再描画がResetなど直後に間欠的に表示されない不具合を修正**
  （`mp/funckey_bar.py`）: `_blit_raw()`がファイルI/OとLCDへのSPI書き込みをCS Lowの
  ままインターリーブしていたため、SDカード経由（`/sd/fkbar.raw`）利用時にバス競合の
  リスクがあった。一度画像全体をメモリへ一括読み込みする方式へ直したところ、今度は
  ヒープ断片化時（Reset直後など）に約27KBの連続確保が失敗し描画自体が飛ぶ回帰を誘発。
  最終的に、小さな固定バッファ（512B）を使い回しつつファイル読込中はLCDのCSをHighへ
  戻す方式へ修正し、両方の問題を解消。

### 追加

- **`[overlay] show_log`設定を追加**: 起動中にREPLログの最終行をLCDへミラー表示する
  機能（`BootStatusOverlay`）にON/OFF切り替えがなかったため追加（デフォルトOFF）。

---

## 2026-08-24

### 変更

- **`[pio_uart]` を `[rs232c]` へ名称変更**（PB-1000の機能名に合わせた分かりやすい設定名に
  変更。内部実装のPythonクラス名・モジュール名は`pio_uart.py`のまま維持）。あわせて
  `tx_pin`/`rx_pin`をini経由で設定可能にし、`baudrate`のセットアップメニュー入力範囲を
  実機PB-1000のRS-232C仕様に合わせて300〜9600bpsに修正。
- **`[boot_status]`/`[clock_overlay]`/`[mem_overlay]` を `[overlay]` へ統合**:
  `show_profile_name`/`show_clock`/`show_mem_free`の3設定を1セクションにまとめた
  （`BootStatusOverlay`/`ClockOverlay`/`MemOverlay`は実装としては引き続き別クラスのまま。
  起動時と実行時とでは時刻の取得元が異なるため）。
- **EMULATOR MENUからHDMI設定を削除**: 起動中のHDMI ON/OFF切り替えができなくても、
  起動時セットアップメニュー(F1)/`pb1000.ini`の`[hdmi] enable`で設定できるため。
  Systemサブメニューの並び順も変更し、`Reboot Emulator (MCU)`を一番最後に移動。

### 削除

- **`new_all_debug`機能を完全削除**（`[debug] newall_debug`設定・C側のROM/USBスキャン
  コードトレース出力とも）。現状のコードベースでは不要と判断。

---

## 2026-08-23

### 追加

- **BANK1/2/3 の動的メモリ確保**（`src/modhd61700.c`）: 拡張RAMバンク1〜3のバッファを、
  起動時に選択されたプロファイルが実際に持つ `ramN.bin` の分だけ MicroPython の GC ヒープから
  都度確保する方式に変更。使用バンク数が少ないプロファイルほど実際に空きヒープが増える。
  最初の実装は実機で起動不能（LCD真っ暗・REPL応答なし）になり、静的配列版へ一旦切り戻した上で
  原因を特定（CPUの毎バイトメモリアクセス経路が `has_bank[]` フラグのみでバッファポインタの
  NULLチェックをしていなかった）。この不整合が起きないよう確保順序を含めて修正した再実装版を
  実機で複数回の起動・長時間セッションにわたって確認済み。

### 修正

- 起動時のヒープchurn（`[mem_overlay]` の空きメモリ表示のギザギザ変動）を実機ログでの
  地道な二分探索により多数特定・修正。ディスプレイドライバの `set_window()`/`write_cmd()`/
  `fill_rect()` が毎回新規バッファを確保していた問題、ステータスバー描画のフォント辞書再構築、
  `PB1000System` の一部属性が `__init__` で初期化されておらず `getattr(obj, name, default)` が
  毎ループ `AttributeError` を発生させていた問題、PIO UART/CPU実行ループのバウンドメソッドが
  毎回再生成されていた問題など。合計で秒間十数KB規模あった変動を、実質ゼロに近い水準まで削減。

---

## 2026-08-22

### 削除

- **UART1 経由のシリアルコンソール・キーボード入力を完全に削除**（GP4/GP5、
  `[keyboard] enable_uart_kbd`）。PIO UART 経由の仮想 RS-232C（GP6/GP13）とは別機能で、
  そちらには影響なし。
- **EMULATOR MENU の RAM Load（保存済みスナップショットの実行中復元）を削除**。
  Toggles サブメニューも Beep のみに縮小（他のトグルは起動時セットアップメニュー(F1)や
  `pb1000.ini` の設定項目に統一）。別プロファイル・別セーブに切り替えたい場合は、
  Reboot Emulator (MCU) 後にプロファイル選択画面から選び直す運用に変更。

### 変更

- コンパイル時ヒープ断片化対策として、大きめのファイルを機能単位で分割:
  - `pb1000.py`（1943行）→ 多重継承ミックスインで `pb1000_fdd.py`（仮想FDD関連）・
    `pb1000_state_io.py`（save_state/load_state・フックレジストリ）を分離。
  - `emulator_menu_ext.py`（704行）→ `emulator_menu_ram.py`・`emulator_menu_capture.py`・
    `emulator_menu_debug.py` に分割。
  - `main.py` の起動時 import を遅延化し、プロファイル選択画面や起動時セットアップメニュー(F1)
    の段階で `main_input`・`main_runtime`・`pb1000.py` 本体をコンパイル対象に含めないよう変更。
- `pio_uart.py` の RX/TXバッファを list+`pop(0)` からゼロアロケーションのリングバッファに
  書き換え。
- LCD文字描画の共通処理を7箇所の重複実装から `mp/draw_text.py` に統一。

---

## 2026-08-17

### 追加

- **拡張（ext）モジュールの自動ロードを RAM プロファイル単位に対応**（`mp/pb1000.py`の
  `_ext_load_modules()`）。従来は`/sd/ext/`・`/ext/`の2箇所のみを走査していたが、これに
  選択中のRAMプロファイル配下の`<プロファイル>/ext/`（例: `/sd/rams/FOREX_PB/ext/`）を
  最優先で追加した。特定のプログラム専用のパッチ的な拡張（例:
  `forex_pb_inkey_patch.py`をFOREX_PBプロファイルの読み込み時だけ有効にする）を、他の
  プロファイルには一切影響を与えずに導入できるようにするため。同名モジュールが複数箇所に
  ある場合の優先順位は「プロファイル別 > `/sd/ext/` > `/ext/`」。
  あわせて、この優先順位を`sys.path`へも正しく反映するよう修正（`sys.path.insert(0, ...)`を
  優先順位と同じ順で呼んでいたため、`insert(0,...)`の性質上、実際には優先順位が逆転して
  いた——同名モジュールが複数箇所に存在する場合にのみ顕在化する潜在バグで、今回3箇所目の
  追加を機に発見・修正した）。
- EMULATOR MENU の System サブメニューに **Reboot Emulator (MCU)** を追加
  （`mp/emulator_menu.py`、確認ダイアログ付き）。既存の **Reset** はエミュレートされた
  PB-1000 側のリセット（実機のNumLockキー相当）のみで、Pico本体（MCU）自体は再起動しない。
  今回追加した項目は`machine.reset()`でPico本体を実際にハードウェアリブートする、明確に
  別種の操作。フリーズ・ハングして実行状態からの復帰が困難な場合の手段として用意した。
  RAM Saveしていない進行状況は失われるため、確認画面を経てから実行する（NEW ALLと同水準の
  警告）。
- 起動時のプロファイル選択画面に **F12: REPLへ抜ける（ブートしない）** ショートカットを追加
  （`mp/boot_session.py`、確認ダイアログ付き）。新しく書き込んだ`main.py`に、起動後半や
  対話ループで初めて顕在化するバグがあった場合、`main.py`は毎回自動実行されるためREPL
  接続そのものが塞がれてしまい、BOOTSEL+`flash_nuke.uf2`でのフルワイプ以外に復旧手段が
  無くなる、という運用上のリスクがあった（このリスクを避けるため、これまで`main.py`は
  意図的に一度もフラッシュへ転送せず`mpremote run`でのみテストする運用にしていた）。
  ROM/RAMロードやCPU起動より前の、最も安全なこの画面でF12を押すと`SystemExit`を送出して
  `main()`を安全に抜け、REPLへ戻れるようにした。これにより`main.py`を実際にフラッシュへ
  書き込んでの検証もしやすくなる。
- **HDMIミラー出力機能**（目玉機能）: 第2の Raspberry Pi Pico 2 + HDMI出力アドオン
  （PICO-HDMI-PLUS 等）を追加すると、本体LCDの表示内容をHDMIモニターへリアルタイムで
  ミラー表示できるようになった。オプトイン設計で、アドオンを持たないユーザーの動作には
  一切影響しない（`pb1000.ini` の新設 `[hdmi]` セクション、デフォルト `enable=false`）。
  - 配線は既存のSPI1バス（LCD/SDと共有、GP10=SCK／GP11=MOSI）に、新設のCSピン
    （GP28固定を推奨、外部SPIデバイス用に唯一空いているGPIO）を追加するのみ。
    `baudrate`／`frame_skip` も `pb1000.ini` から調整可能。
  - EMULATOR MENU（GUI+F7 > Display > HDMI）からON/OFFの切り替え・保存が可能。
  - ゲーム画面（LCD VRAM／Color VRAM拡張）だけでなく、起動時のRAMプロファイル選択画面・
    EMULATOR MENU・ベゼル（枠装飾）も、それぞれ独立したレイヤーとしてHDMI側にミラー
    表示される。各レイヤーは受信側でのウィンドウ中央寄せ・前回描画領域のクリアを完全に
    独立して管理しているため、キャンバスサイズの異なる複数レイヤーが同時に存在していても
    互いの表示位置がずれたり、他レイヤーの表示を誤って消してしまったりしない。
    テキスト/矩形中心の画面（メニュー等）は生ピクセルではなく「矩形塗り」「文字列描画」の
    コマンド列として送信することで、送信側（本体）の処理負荷と転送データ量を抑えている。
  - 受信側ファームウェア（第2Pico 2上でHSTX経由のHDMI/DVI信号生成を行う）は、姉妹
    プロジェクト MSX_emu_pico2 とも共有する汎用ファームウェアとして、独立プロジェクト
    [`hdmi_bridge_receiver`](https://github.com/MobileFF/hdmi_bridge_receiver)
    （MITライセンス）として公開。プロトコル仕様・配線・ビルド手順は同プロジェクトの
    ドキュメント（日本語／英語）を参照（本プロジェクトの `hdmi_bridge/README.md` からも
    リンクしている）。

### 修正

- `mp/sdcard.py`・`mp/xpt2046.py`（タッチパネル）: SDカード／タッチパネルへのアクセス直前に
  行っていた`self.spi.init(baudrate=...)`が、ボーレートしか再設定しておらずSPI通信モード
  （CPOL/CPHA）は直前の状態のまま残ってしまう不具合を修正（姉妹プロジェクト MSX_emu_pico2 の
  `mp/sdcard.py`で発見された既知のMicroPython挙動——`polarity`/`phase`を明示的に渡さない限り
  `spi_set_format()`が呼ばれない——が原因。詳細は `references/sdcard_spi_mode_bug.md`）。
  今回追加したHDMIミラー出力（モード3で通信）が有効な状態でSDカード／タッチパネルへ
  アクセスすると、モードの取り違えにより読み込みタイムアウトやデータ破損、タッチ座標の
  誤読が発生し得た。全該当箇所（`sdcard.py`6箇所、`xpt2046.py`2箇所）に`polarity=0, phase=0`を
  明示的に追加し修正。HDMIミラー出力機能自体が今回初めて追加されたものであり、この経路は
  これまでのリリース版では一度も到達されていないため、独立した不具合修正としてではなく
  HDMIミラー出力機能の一部として記載する。
- `[hdmi]` セクションを**内蔵フラッシュの `/pb1000.ini` 限定**に変更（`mp/config.py` の
  `load_config()` が `/sd/pb1000.ini`・プロファイル別 ini の `[hdmi]` を丸ごと無視するように
  なった。あわせて `mp/emulator_menu.py` の HDMI トグルの保存先も常に `/pb1000.ini` に固定、
  `mp/setup_menu.py`（F1のBIOS風設定メニュー）の `[hdmi]` 項目もSD/プロファイルiniの編集時は
  非表示に）。実機検証時、EMULATOR MENUからのHDMIトグルが `/sd/pb1000.ini` に
  `enable=true` を保存していたため、後から内蔵フラッシュ側の `/pb1000.ini` を
  `enable=false` に書き換えても優先順位（`/pb1000.ini` < `/sd/pb1000.ini`）により
  SD側が勝ち続け、`enable=false` にしたつもりが実際には効かない、という不具合が
  実際に発生した。固定のハードウェア配線に関する設定がSDカードやプロファイルごとに
  変わりうる設計だったこと自体が原因のため、`[display]`/`[touch]` の一部キーと同様に
  「内蔵フラッシュのみ有効」な設定として扱うよう変更。
- 起動時の **RAM Profile 選択画面**で、プロファイル数が画面に収まる行数を超える場合に
  スクロールが機能しない不具合を修正（`mp/boot_session.py`）。`_draw_profile_ui()` は常に
  先頭のプロファイルから描画し、画面に収まらなくなった時点で単純に打ち切るだけで、
  選択位置（カーソル上/下で移動する`sel`）が画面外に出てもスクロール位置を追従させる
  仕組みが元々存在しなかった。そのため、プロファイル数が表示可能行数を超えている状態で
  カーソル上を押して末尾（一番下）のプロファイルへラップアラウンドした場合、選択中の
  項目がそもそも描画範囲外になり、ハイライトも一切表示されなくなっていた。EMULATOR MENU
  （`emulator_menu.py`の`_run_menu()`）と同じ「スクロールオフセットをカーソル位置に追従させる」
  方式を導入して修正。
- **起動時のプロファイル選択でも、EMULATOR MENU の RAM Load と同じ完全復元（PC・レジスタ
  復元、リセットなし）を行うように変更**（`mp/main.py`）。2026-08-13にRAM Load完全復元機能を
  追加した際、起動時の自動ロードだけは`system.load_state(restore_cpu_state=False)`を明示的に
  指定し、RAMのみ復元してPC=0x0000にリセットする保守的な挙動のままにしていた（無人起動——
  プロファイル選択画面がタイムアウトし誰も操作していない状態——で壊れたセーブを復元して
  ハングし続けることを避ける意図）。しかし実際には、この配慮がタイムアウト自動選択と
  Enterキーでの明示選択を区別せず一律に適用されており、明示的にプロファイルを選んで起動
  した場合も期待されていた「セーブした時点から再開する」挙動にならなかった。
  `load_state()`本来のデフォルト（`restore_cpu_state=True`）を使うよう変更し、起動時も
  EMULATOR MENUのRAM Loadと同じ完全復元を行うようにした。無人起動時の保険としては、
  起動後1.5秒以内にCPUがKEY_INT無効のままスリープしていないか確認し、該当すれば強制リセット
  する既存の仕組み（"Startup sleep detected"ガード）が別途存在する。
  - この変更に伴い、再開直後の画面がロード前の表示（黒画面）のまま更新されない不具合が
    判明・修正した。原因はタイミングの問題ではなく、**LCDハードウェア自体が持つピクセル
    バッファ（`src/lcd_controller.c`の`lcd_state.vram`）がRAM Save/Loadの保存対象に
    含まれていない**ことだった。PB-1000はLCDへのアクセスにHD61700の専用I/Oポート命令
    （STL/PPO/STLM等、`ram0.bin`へのメモリ書き込みではない）しか使わないため、`vram`は
    `ram0.bin`とは別のCバッファであり、`load_state()`は一切触れない。通常はROM自身の
    起動処理（PC=0x0000から）がこの`vram`を再構築するが、途中のPCから再開する場合は
    再開後のプログラムが自発的に何か描画しない限り`vram`は空のまま。
    一方、ROMがテキスト画面管理に使う`LEDTP`（`&H6201`-`&H6800`、通常RAM内・`ram0.bin`に
    含まれ正しく復元される）はROM本来のDOTDSルーチン（`&H022C`、`references/rom0.src`）
    により`vram`へ転送される。このDOTDSの転送ロジックを踏襲した`system.refresh_lcd_from_ledtp()`
    （`mp/pb1000.py`、CPUレジスタには一切触れない純粋なデータ移動）を新設し、`main.py`の
    起動時と`emulator_menu_ext.py`の`_do_ram_load()`（EMULATOR MENUのRAM Load）の両方で、
    `power_on()`直後・`force_full_redraw()`の前に呼ぶようにした。LEDTP転送ロジック自体は
    64ドットモード用のDOTDS置き換え（`mp/ext/dotds_64dot.py`の`_dotds_override()`）を
    参考にしており、そちらとの違いはSCTOP（スクロール位置）を正しく考慮する点（64ドット版は
    用途上SCTOPを無視する設計のため流用できなかった）。C側の変更は無く（既存の
    `lcd_c.blit_reversed()`/`get_num_pages()`/`mark_dirty()`を再利用）、Python側の
    変更のみで完結する。
  - 同種の欠落が**カラーVRAM（VDP拡張、`lcd_state.color_vram`）**にもあったため、あわせて
    対応した。モノクロVRAMと異なりカラーVRAMは`LEDTP`のような「通常RAM内に元データがあり
    そこから再構築できる」性質のものではなく（プログラムの実行に伴い`write_vram_pixel_byte()`
    が逐次スタンプするか、バンクRAM→カラーVRAM DMA、または`vram_loader.py`のSD/FDDローダー等で
    直接書き込まれる）、独自のファイルとして保存する以外に手段が無い。`save_state()`が
    VDP実際に使用中（`system.lcd.vdp_enabled`）の場合のみ`color_vram.bin`（12,288B）を
    保存し、`load_state()`が存在すれば読み戻して`vdp_enable`/VDP初期化済みフラグも復元、
    存在しなければ（VDPを使わない通常プログラム、または明示的にVDP無効化）VDPを無効化する
    ように変更（プロファイル切り替え時に前のプロファイルのVDP状態が残らないようにするため）。
    `lcd_c.get_color_vram()`が`lcd_state.color_vram`への直接参照（bytearray）を返す既存API
    のため、こちらもC側の変更は無い。

### ドキュメント

- `doc/usage_guide.md` / `_en.md`: §2「起動フロー」に、これまで未記載だった **F1: BIOS風
  設定メニュー**（`mp/setup_menu.py`。編集対象の選択・キー編集・Save & Exit時のリセット・
  Discard）と **F12: REPLへ抜ける**（開発・復旧用のエスケープハッチ）を追記。あわせて
  プロファイル選択画面が自動スクロールする旨も追記。「自動ロード」節を、起動時も
  RAM Loadと同じ完全復元を行うようになった実装に合わせて更新（旧挙動は補足として残す）。
  §8「ステート管理」の保存ファイル一覧に`color_vram.bin`（VDP使用時のみ）を追記。
- `doc/hardware_guide.md` / `_en.md`: 新設セクション9として、HDMIミラー出力の配線
  （本体側Pico 2 W↔受信側Pico 2、GP28 CS追加）と受信側プロジェクトへのリンクを追加。
- `doc/config_guide.md` / `_en.md`: 新設セクション14として `[hdmi]` の全キー
  （`enable`/`cs_pin`/`baudrate`/`frame_skip`）を追加。また §1に「例外2」として
  `[hdmi]` がセクション丸ごとフラッシュ限定である旨（`[display]`/`[touch]`の一部キーとは
  実装機構が異なる点も含め）を追記。
- `doc/usage_guide.md` / `_en.md`: 新設セクション11として、有効化方法とLCD/HDMI排他仕様
  （HDMI有効時はゲーム画面・ベゼル・RAMプロファイル選択画面・EMULATOR MENUのすべてが
  物理LCDではなくHDMI側にのみ表示される）を追加。
- `doc/emulator_menu_guide.md` / `_en.md`: Display サブメニューの表に **HDMI** 項目を追加。
  あわせて、メニュー構成図の Display の説明が「表示色の変更」のまま古くなっていた
  （以前のセッションで追加された LCD Height が反映されていなかった）のを
  「表示色・解像度・HDMI出力の設定」に修正（今回の機能追加ではなく既存の記載漏れの修正）。
  System サブメニューの表にも **Reboot Emulator (MCU)** を追加し、既存の **Reset**
  （エミュレートされたPB-1000側のみ）との違いを明確化する警告文を追記。
- `mp/pb1000.ini`: `[hdmi]` セクションのコメントが参照する見出し番号を、新設した
  `hardware_guide.md` セクション9に合わせて修正。あわせて、内蔵フラッシュ限定である旨の
  注記を追加。
- `doc/extension_api.md` / `_en.md`: `<プロファイル>/ext/`ディレクトリと3箇所の優先順位
  （プロファイル別 > `/sd/ext/` > `/ext/`）を追記。

---

## 2026-08-13

### 追加

- **RAM Load の実行状態フル復元**（目玉機能）: これまで EMULATOR MENU の **RAM Load** は
  RAM の内容だけを復元し、CPU は強制的にリセット（PC=0x0000）されていたため、プログラムの
  実行途中から再開することができなかった。**RAM Save 実行時点の PC・フラグ・全レジスタ・
  UA バンク・IRQ 状態までを保存し、RAM Load でそれらを完全に復元して、保存した瞬間の続きから
  そのまま実行を再開できるようにした。** リセットは行われない。
  - 起動時にプロファイルディレクトリから自動ロードされるステート（無人起動時の安全性のため）は
    従来通り RAM のみ復元して PC=0x0000 にリセットする、保守的な挙動のまま。完全復元は
    EMULATOR MENU から明示的に RAM Load を選んだ場合のみ行われる。
  - **既知の制限（不完全な部分）**: 仮想FDDの転送中などプログラム側が持つ周辺機器の状態までは
    保存対象に含まれていないため、その途中でのセーブは復元後に状態が食い違う可能性がある。
- EMULATOR MENU に **CPU Status** 画面を追加（PC・フラグ・UA・IA/IB/IE・IX〜KY・$0〜$31 の
  レジスタダンプ、PC 周辺の生バイト列、逆アセンブル表示。読み取り専用）。
- `_ext_load_modules()` が `.py` に加えて `.mpy`（`mpy-cross` で事前コンパイルしたもの）も
  自動ロード対象として認識するように修正。同名モジュールが両方存在する場合は従来通り `.py` が
  優先される。

### ドキュメント

- `doc/emulator_menu_guide.md` / `_en.md`: RAM Load が「リセットする」という誤った記述を
  修正し、実際の動作（リセットせず保存時点から再開）に合わせて更新。新規追加した CPU Status
  の項目を追記。また、**LCD Height**（32/64ドット切り替え、Display サブメニュー）は
  以前のセッションで実装済みだったにもかかわらずドキュメントに記載が漏れていたため、
  今回あわせて追記（このセッションでの機能追加ではなく、ドキュメント側の抜け漏れ修正）。
- `doc/usage_guide.md` / `_en.md`: 同様に RAM Load / 自動ロードの説明を実装に合わせて修正。
- `doc/extension_api.md` / `_en.md`: ext ローダーの `.mpy` 対応を追記。
- `doc/dev_guide.md` / `_en.md`: サブルーチンフック（call_hook）機構について、呼び出し経路
  （CAL直接／JP・JR直接／その他の汎用経路）によってスタックへの副作用が異なること、
  Python側の戻り値を無視して常に intercept する仕様であることを注記として追加。
- `doc/build_guide.md` / `_en.md`: 初期導入・ファームウェア更新時の `.mpy` の扱いについて
  未記載だったため追記。要点は次の3つ:
  1. デバイス上に同名の `.py` と `.mpy` が両方存在すると常に `.py` が優先されてしまうため、
     `mp/` を丸ごとアップロードしただけでは `.mpy` 版（`debug.py`/`keymap.py`/`pb1000.py`/
     `main_runtime.py`/`emulator_menu.py`/`emulator_menu_ext.py`）が無視される。`.mpy` を
     有効にするにはデバイス側の対応する `.py` を削除する必要がある——**「.py をコピー→
     該当分だけ明示的に rm→.mpy をコピー」という順序が必須**で、フォルダ単位で分けて
     コピーする方法（例: `mp/` の後に `mpy/` を上書きコピー）では `.py` の削除を代替
     できないため不十分（誤った初期案を訂正）。
  2. `.mpy` はコンパイルした `mpy-cross` と完全に同じ MicroPython バージョンのファームウェア
     でしか動作しない。バージョンが異なると該当モジュールの `import` だけが失敗する
     （ビルド・書き込み自体は成功するため気付きにくい）。
  3. ファームウェアを異なる MicroPython バージョンで再ビルドした場合は、`.mpy` も同じ
     `mpy-cross` で再コンパイルしてアップロードし直す必要がある。
  4. `main.py`/`boot.py` は `.mpy` 化できない。RP2 ポートの起動処理はこれらをモジュール名
     ではなくファイル名で直接チェックしているため、`main.py` が存在しないと `main.mpy`
     があっても起動時に実行されない。
  トラブルシューティングにも該当する `ImportError` の症状を追記。

---

## 記法について

このファイルは以後、まとまった変更があるたびに新しい日付見出しを先頭に追記していく想定です。
`git` のコミット単位の詳細な差分ではなく、**利用者から見て「前回リリース（実際に配布・
案内した版）との間で何が変わったか」が分かる情報だけ**を記載してください。

- **記載するもの**: 実際にリリースされた版から見て、機能・挙動・ドキュメントが変わった点
  （新機能、修正された不具合、ドキュメントの誤りの訂正等）。
- **記載しないもの**: 同じ開発セッション・同じ未リリース期間内で発生し、そのまま同期間内で
  解消した不具合や、リリースされたことのない内部実装（調査用のデバッグログ等）の追加・削除。
  これらは利用者が一度も体験していないため、「前回リリースとの差分」として意味を持たない。
  作業ログとして残したい場合はコミットメッセージ等、別の場所に記載する。
