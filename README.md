# FartSplitter

動画・音声ファイルから環境音を除去し、音の区間ごとに自動で分割する Windows 向けツールです。

## 使い方

1. 配布 zip を展開し、`FartSplitter.exe` を起動します。
2. ファイルをドラッグ＆ドロップするか、入力欄をクリックして選びます。複数ファイルに対応しています。
3. 必要に応じて設定を変更し、「解析」を押します。
4. 解析結果で保存したい区間にチェックを入れ、波形をクリックしてプレビュー再生で確認できます。
5. 保存形式を選び、「選択した項目を保存」を押します。出力先フォルダの初期値は、exe と同じ階層の `output` フォルダです。
6. 分割せずにノイズ除去だけしたい場合は、「全体のノイズ除去済みファイルだけを保存する」にチェックを入れます。「解析」ボタンが「分割せずにノイズ除去して保存」に変わるので、保存形式を選んで押してください。全体の除去済みファイルが `fart_<元のファイル名>_full` という名前で、選択した形式で保存されます。「全体のノイズ除去済みファイルも保存する」とは同時に選べません。

## 主な設定

- **自動調整**: ファイルごとに音量を解析して設定を自動で決めます。
- **出力音量を統一**: 区間ごとの音量差をそろえます。
- **左右から同じ音が聞こえるようにする**
- **すべて同じフォルダに保存する**
- **こもり除去**: こもった音の輪郭を出します。自動調整の対象です。
- **結果の並び替え**: デフォルト／長さ／音の大きさで、昇順・降順に並び替えられます。
- **言語**: 日本語／English／한국어 を切り替えられます。
- **デフォルトに戻す**: すべての設定を初期値に戻します（言語と入力ファイルはそのままです）。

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
6. To remove noise without splitting, check "Save only the full denoised file". The "Analyze" button changes to "Denoise only and save"; choose save formats and click it. The full denoised file is saved as `fart_<original file name>_full` in the selected formats. It cannot be combined with "Also save the full denoised file".

## Main settings

- **Auto adjust**: analyzes each file's volume and sets parameters.
- **Normalize output volume**: evens out volume differences between segments.
- **Make left and right channels identical**
- **Save everything into one folder**
- **Reduce muffled sound**: brings out the definition of muffled sound. Included in auto adjust.
- **Sort results**: by default order, length, or loudness, ascending or descending.
- **Language**: switch between Japanese, English, and Korean.
- **Reset to defaults**: resets all settings to their defaults (language and input files are kept).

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

---

# FartSplitter

동영상·오디오 파일에서 환경음을 제거하고, 소리 구간별로 자동 분할하는 Windows용 도구입니다.

## 사용법

1. 배포 zip을 압축 해제하고 `FartSplitter.exe`를 실행합니다.
2. 파일을 드래그 앤 드롭하거나 입력란을 클릭해 선택합니다. 여러 파일에 대응합니다.
3. 필요에 따라 설정을 바꾸고 "분석"을 누릅니다.
4. 분석 결과에서 저장할 구간에 체크하고, 파형을 클릭해 미리보기 재생으로 확인할 수 있습니다.
5. 저장 형식을 고르고 "선택한 항목 저장"을 누릅니다. 출력 폴더의 기본값은 exe와 같은 위치의 `output` 폴더입니다.
6. 분할 없이 노이즈만 제거하려면 "전체 노이즈 제거 파일만 저장하기"에 체크합니다. "분석" 버튼이 "분할 없이 노이즈 제거 저장"으로 바뀌므로, 저장 형식을 고르고 누르세요. 전체 노이즈 제거 파일이 `fart_<원본 파일명>_full` 이름으로 선택한 형식으로 저장됩니다. "전체 노이즈 제거 파일도 저장하기"와는 동시에 선택할 수 없습니다.

## 주요 설정

- **자동 조정**: 파일별로 음량을 분석해 설정을 자동으로 정합니다.
- **출력 음량 통일**: 구간별 음량 차이를 맞춥니다.
- **왼쪽과 오른쪽에서 같은 소리가 나게 하기**
- **모두 같은 폴더에 저장하기**
- **먹먹함 제거**: 먹먹한 소리의 윤곽을 살립니다. 자동 조정에 포함됩니다.
- **결과 정렬**: 기본값／길이／소리 크기로 오름차순·내림차순 정렬할 수 있습니다.
- **언어**: 日本語／English／한국어 를 전환할 수 있습니다.
- **기본값으로 되돌리기**: 모든 설정을 기본값으로 되돌립니다(언어와 입력 파일은 그대로입니다).

## 저장 형식

- 오디오: WAV / MP3 / FLAC / OGG / M4A
- 동영상: MP4 / MKV / MOV / WebM (동영상 파일인 경우에만)

## 라이선스

- 본체: [LICENSE](LICENSE) 참조
- 동봉된 제3자 컴포넌트: [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) 참조

## 주의

- 본 도구는 방귀 동영상·방귀 오디오 처리를 상정합니다. 그 외 용도에서의 동작은 보장하지 않습니다.
- 재배포는 금지합니다. 배포는 공식 배포 페이지에서 해 주세요.
- 본 도구 사용으로 발생한 손해에 대해 제작자는 책임지지 않습니다. 자기 책임으로 사용해 주세요.
- 처리는 모두 로컬에서 이루어집니다. 통신·텔레메트리·자동 업데이트는 없습니다.
- exe는 코드 서명되어 있지 않아 첫 실행 시 Windows SmartScreen 경고가 표시될 수 있습니다.
