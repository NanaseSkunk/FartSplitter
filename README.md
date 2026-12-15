# FartSplitter

動画・音声ファイルから環境音を除去し、音の区間ごとに自動で分割する Windows 向けツールです。

## 使い方

1. 配布 zip を展開し、`FartSplitter.exe` を起動します。
2. ファイルをドラッグ＆ドロップするか、入力欄をクリックして選びます。複数ファイルに対応しています。
3. 必要に応じて設定を変更し、「解析」を押します。
4. 解析結果で保存したい区間にチェックを入れ、波形をクリックしてプレビュー再生で確認できます。
5. 保存形式を選び、「選択した項目を保存」を押します。出力先フォルダの初期値は、exe と同じ階層の `output` フォルダです。

## 主な設定

- **自動調整**: ファイルごとに音量を解析して設定を自動で決めます。
- **出力音量を統一**: 区間ごとの音量差をそろえます。
- **左右から同じ音が聞こえるようにする**
- **複数ファイルの書き出しを1つのフォルダにまとめる**: ファイル別フォルダを作らず、同じフォルダへ直接保存します。
- **言語**: 日本語／English を切り替えられます。

## 保存形式

- 音声: WAV / MP3 / FLAC / OGG / M4A
- 動画: MP4 / MKV / MOV / WebM（動画ファイルの場合のみ）

## ライセンス

- 本体: [LICENSE](LICENSE) 参照
- 同梱する第三者コンポーネント: [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) 参照

## 注意

- 本ツールは屁動画・屁音声の処理を想定しています。それ以外の用途での動作は保証しません。
- 二次配布は禁止します。配布は公式の配布ページから行ってください。
- 本ツールの使用により生じた損害について、作者は責任を負いません。自己責任で使用してください。
- 処理はすべてローカルで行われます。通信・テレメトリ・自動更新はありません。
- exe はコード署名されていないため、初回起動時に Windows SmartScreen の警告が表示される場合があります。

---

# FartSplitter

A Windows tool that removes ambient noise from video/audio files and automatically splits them into sound segments.

## Usage

1. Extract the release zip and run `FartSplitter.exe`.
2. Drag and drop files, or click the input area to select them. Multiple files are supported.
3. Adjust settings if needed and click "Analyze".
4. Check the segments you want to save. Click a waveform to preview it.
5. Choose save formats and click "Save selected". The default output folder is `output` next to the exe.

## Main settings

- **Auto adjust**: analyzes each file's volume and sets parameters.
- **Normalize output volume**: evens out volume differences between segments.
- **Make left and right channels identical**
- **Put exports from multiple files into one folder**
- **Language**: switch between Japanese and English.

## Save formats

- Audio: WAV / MP3 / FLAC / OGG / M4A
- Video: MP4 / MKV / MOV / WebM (video inputs only)

## License

- This software: see [LICENSE](LICENSE)
- Bundled third-party components: see [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt)

## Notes

- This tool is intended for fart videos and fart audio. Operation for other purposes is not guaranteed.
- Redistribution is prohibited. Please obtain it from the official distribution page.
- The author is not responsible for any damage caused by using this tool. Use at your own risk.
- All processing is local. No network, telemetry, or auto-updates.
- The exe is not code-signed, so Windows SmartScreen may warn on first run.
