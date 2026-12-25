
import json
import locale
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path

import numpy as np
from tkinter import filedialog, font as tkfont, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False

if os.name == "nt":
    import winsound

from fart_split import (SR, analyze_file, apply_fades,
                        balance_stereo, demuffle_audio,
                        export_full, export_segments,
                        normalize_gain_db, segment_audio, waveform_peaks,
                        write_wav)

SETTINGS_PATH = Path.home() / ".fart_splitter_settings.json"
NO_WINDOW = ({"creationflags": 0x08000000} if os.name == "nt" else {})
def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        parent = exe_dir.parent
        if (exe_dir.name == "FartSplitter"
                and (parent / "build_windows.bat").exists()):
            return parent
        return exe_dir
    return Path(__file__).resolve().parent


APP_DIR = _app_dir()
DEFAULT_OUTPUT_DIR = APP_DIR / "output"
SETTINGS_VERSION = 4
PREVIEW_DIR = Path(tempfile.mkdtemp(prefix="fart_splitter_"))
WAVE_WIDTH = 260
WAVE_HEIGHT = 34

STRINGS = {
    "ja": {
        "drop": "ここに動画・音声ファイルをドラッグ＆ドロップ\n"
                "（複数ファイル可／クリックで選択）",
        "drop_no_dnd": "クリックして動画・音声ファイルを選択",
        "language": "言語 / Language",
        "input_files": "入力ファイル",
        "add": "追加", "remove": "選択を削除", "clear": "クリア",
        "settings": "解析・出力設定",
        "sensitivity": "感度",
        "denoise_strength": "ノイズ除去の強さ",
        "outside_attenuation_db": "区間外の音を下げる量",
        "merge_gap": "結合間隔",
        "pad": "前後の余白",
        "tip_sensitivity": "区間の検出のしやすさです。上げるほど小さい音も"
                           "区間として拾います。（自動調整対象）",
        "tip_denoise_strength": "環境音をどれだけ強く消すかです。強すぎると"
                                "対象の音も痩せてしまいます。（自動調整対象）",
        "tip_outside_attenuation_db": "区間の外側にある音をどれだけ下げるか"
                                      "です。区間内の音には影響しません。"
                                      "（自動調整対象）",
        "tip_merge_gap": "この秒数以内は同じ区間として扱われます",
        "tip_pad": "保存する区間の前後に付ける余白の長さです。",
        "tip_fade_in": "区間の冒頭をなめらかに立ち上げる長さです。",
        "tip_fade_out": "区間の終わりをなめらかに消していく長さです。",
        "fade_in": "フェードイン", "fade_out": "フェードアウト",
        "demuffle": "こもり除去",
        "tip_demuffle": "こもった音の輪郭を出します。1.0が標準、0で無効です。",
        "sec": "秒",
        "auto_adjust": "ファイルごとに音量を解析して調整を自動設定する",
        "tip_auto_adjust": "ファイルごとに音量を解析して、感度・ノイズ除去・区間外の音・こもり除去を自動で決めます。",
        "normalize": "出力音量を自動で統一する",
        "tip_normalize": "区間ごとの音量差をそろえます。",
        "balance": "左右から同じ音が聞こえるようにする",
        "tip_balance": "左右をミックスして、両方から同じ音が聞こえるようにします。",
        "formats": "保存形式（複数選択可）",
        "audio": "音声:", "video": "動画:",
        "include_full": "全体のノイズ除去済みファイルも保存する",
        "tip_include_full": "区間とは別に、全体の除去済みファイルも選択した形式で保存します。",
        "merge": "すべて同じフォルダに保存する",
        "tip_merge": "ファイル別フォルダを作らず、すべての書き出しを出力先フォルダへ直接保存します。",
        "output_dir": "出力先フォルダ",
        "browse": "参照…",
        "choose_output_title": "出力先フォルダを選択",
        "analyze": "解析", "save_selected": "選択した項目を保存",
        "select_all": "すべて選択", "select_none": "すべて解除",
        "sort": "並び替え", "sort_original": "デフォルト",
        "sort_duration": "長さ", "sort_loudness": "音の大きさ",
"sort_asc": "昇順", "sort_desc": "降順",
        "sort_global": "全体で並べる",
        "open_folder": "出力フォルダを開く",
        "results": "解析結果（保存する区間を選択してください）",
        "progress": "進行状況: {pct:.0f}%（{label}）",
        "empty": "ファイルを追加して「解析」を押してください。",
        "segments_count": "{name}（{count}区間）",
        "no_segments": "区間が検出されませんでした。感度を上げて"
                       "再解析してください。",
        "play": "再生", "stop": "停止",
        "ready": "準備完了。動画・音声ファイルを追加してください。",
        "no_dnd": "tkinterdnd2 が無いため、ドラッグ＆ドロップは無効です。",
        "error": "エラー: {name}: {e}", "error_plain": "エラー: {e}",
        "preview_error": "プレビュー生成エラー: {e}",
        "done": "処理が完了しました。",
        "saving": "=== 保存: {name} ({count}区間) ===",
        "choose_title": "動画・音声ファイルを選択",
        "file_types": "動画・音声ファイル", "all_files": "すべてのファイル",
        "no_selection": "保存する区間が選択されていません。",
        "no_format": "保存形式を選択してください。",
        "reset_defaults": "デフォルトに戻す",
        "tip_reset": "すべての設定をデフォルトに戻します。"
                     "言語と入力ファイルはそのままです。",
        "reset_confirm": "すべての設定をデフォルトに戻しますか？\n"
                         "（言語と入力ファイルはそのままです）",
        "reset_done": "設定をデフォルトに戻しました。",
        "denoise_only": "分割せずにノイズ除去して保存",
        "denoise_only_check": "全体のノイズ除去済みファイルだけを保存する",
        "tip_denoise_only": "区間に分けず、全体のノイズ除去済み"
                            "ファイルを選択した形式で保存します。",
        "denoise_only_saving": "=== ノイズ除去のみ保存: {name} ===",
    },
    "en": {
        "drop": "Drag and drop video / audio files here\n"
                "(multiple files supported / click to select)",
        "drop_no_dnd": "Click to select video / audio files",
        "language": "言語 / Language",
        "input_files": "Input files",
        "add": "Add", "remove": "Remove", "clear": "Clear",
        "settings": "Analysis / output settings",
        "sensitivity": "Sensitivity",
        "denoise_strength": "Noise reduction strength",
        "outside_attenuation_db": "Lower sound outside segments",
        "merge_gap": "Merge gap",
        "pad": "Padding before / after",
        "tip_sensitivity": "How easily segments are detected. Higher "
                           "values pick up quieter sounds. (Auto-adjusted)",
        "tip_denoise_strength": "How strongly ambient noise is removed. "
                                "Too strong and the target sound thins "
                                "out. (Auto-adjusted)",
        "tip_outside_attenuation_db": "How much sound outside segments "
                                      "is lowered. Sound inside segments "
                                      "is not affected. (Auto-adjusted)",
        "tip_merge_gap": "Gaps within this duration are treated as "
                         "the same segment",
        "tip_pad": "Padding added before and after each saved segment.",
        "tip_fade_in": "Length of the fade-in at the start of a segment.",
        "tip_fade_out": "Length of the fade-out at the end of a segment.",
        "fade_in": "Fade in", "fade_out": "Fade out",
        "demuffle": "Reduce muffled sound",
        "tip_demuffle": "Brings out the definition of muffled sound. 1.0 is standard, 0 is off.",
        "sec": "s",
        "auto_adjust": "Analyze volume per file and adjust automatically",
        "tip_auto_adjust": "Analyzes each file's volume and sets sensitivity, noise reduction, outside attenuation and muffle reduction automatically.",
        "normalize": "Normalize output volume automatically",
        "tip_normalize": "Evens out volume differences between segments.",
        "balance": "Make left and right channels identical",
        "tip_balance": "Mixes left and right so both channels play the same sound.",
        "formats": "Save formats (multiple selection)",
        "audio": "Audio:", "video": "Video:",
        "include_full": "Also save the full denoised file",
        "tip_include_full": "Also saves the full denoised file in the selected formats, in addition to the segments.",
        "merge": "Save everything into one folder",
        "tip_merge": "Saves all exports directly into the output folder, without per-file folders.",
        "output_dir": "Output folder",
        "browse": "Browse…",
        "choose_output_title": "Select output folder",
        "analyze": "Analyze", "save_selected": "Save selected",
        "select_all": "Select all", "select_none": "Select none",
        "sort": "Sort", "sort_original": "Default",
        "sort_duration": "Duration", "sort_loudness": "Loudness",
"sort_asc": "Ascending",
        "sort_desc": "Descending",
        "sort_global": "Sort across all files",
        "open_folder": "Open output folder",
        "results": "Results (select segments to save)",
        "progress": "Progress: {pct:.0f}% ({label})",
        "empty": "Add files and press \"Analyze\".",
        "segments_count": "{name} ({count} segments)",
        "no_segments": "No segments detected. Increase sensitivity "
                       "and analyze again.",
        "play": "Play", "stop": "Stop",
        "ready": "Ready. Add video / audio files.",
        "no_dnd": "tkinterdnd2 is not available; drag and drop is disabled.",
        "error": "Error: {name}: {e}", "error_plain": "Error: {e}",
        "preview_error": "Preview generation error: {e}",
        "done": "Processing complete.",
        "saving": "=== Saving: {name} ({count} segments) ===",
        "choose_title": "Select video / audio files",
        "file_types": "Video / audio files", "all_files": "All files",
        "no_selection": "No segments are selected.",
        "no_format": "Select at least one save format.",
        "reset_defaults": "Reset to defaults",
        "tip_reset": "Reset all settings to their defaults. "
                     "Language and input files are kept.",
        "reset_confirm": "Reset all settings to their defaults?\n"
                         "(Language and input files are kept.)",
        "reset_done": "Settings were reset to defaults.",
        "denoise_only": "Denoise only and save",
        "denoise_only_check": "Save only the full denoised file",
        "tip_denoise_only": "Save the full denoised file in the "
                            "selected formats, without splitting "
                            "it into segments.",
        "denoise_only_saving": "=== Denoise only: {name} ===",
    },
    "ko": {
        "drop": "동영상·오디오 파일을 여기에 드래그 앤 드롭\n"
                "(여러 파일 가능 / 클릭하여 선택)",
        "drop_no_dnd": "클릭하여 동영상·오디오 파일 선택",
        "language": "언어 / Language",
        "input_files": "입력 파일",
        "add": "추가", "remove": "선택 삭제", "clear": "지우기",
        "settings": "분석·출력 설정",
        "sensitivity": "감도",
        "denoise_strength": "노이즈 제거 강도",
        "outside_attenuation_db": "구간 밖 소리를 줄이는 양",
        "merge_gap": "병합 간격",
        "pad": "앞뒤 여백",
        "tip_sensitivity": "구간을 얼마나 쉽게 감지할지입니다. 높일수록 "
                           "작은 소리도 구간으로 잡습니다. (자동 조정 대상)",
        "tip_denoise_strength": "환경음을 얼마나 강하게 제거할지입니다. "
                                "너무 강하면 대상 소리도 약해집니다. "
                                "(자동 조정 대상)",
        "tip_outside_attenuation_db": "구간 바깥의 소리를 얼마나 낮출지"
                                      "입니다. 구간 안 소리에는 영향을 주지 "
                                      "않습니다. (자동 조정 대상)",
        "tip_merge_gap": "이 시간 이내의 간격은 같은 구간으로 취급됩니다",
        "tip_pad": "저장할 구간 앞뒤에 붙이는 여백의 길이입니다.",
        "tip_fade_in": "구간 시작을 부드럽게 올리는 길이입니다.",
        "tip_fade_out": "구간 끝을 부드럽게 사라지게 하는 길이입니다.",
        "fade_in": "페이드 인", "fade_out": "페이드 아웃",
        "demuffle": "먹먹함 제거",
        "tip_demuffle": "먹먹한 소리의 윤곽을 살립니다. 1.0이 표준, 0이면 꺼집니다.",
        "sec": "초",
        "auto_adjust": "파일별로 음량을 분석해 설정을 자동 조정",
        "tip_auto_adjust": "파일별로 음량을 분석해 감도·노이즈 제거·구간 밖 소리·먹먹함 제거를 자동으로 정합니다.",
        "normalize": "출력 음량을 자동으로 통일",
        "tip_normalize": "구간별 음량 차이를 맞춥니다.",
        "balance": "왼쪽과 오른쪽에서 같은 소리가 나게 하기",
        "tip_balance": "왼쪽과 오른쪽을 섞어 양쪽에서 같은 소리가 나게 합니다.",
        "formats": "저장 형식 (복수 선택 가능)",
        "audio": "오디오:", "video": "동영상:",
        "include_full": "전체 노이즈 제거 파일도 저장하기",
        "tip_include_full": "구간과 별도로 전체 노이즈 제거 파일도 선택한 형식으로 저장합니다.",
        "merge": "모두 같은 폴더에 저장하기",
        "tip_merge": "파일별 폴더를 만들지 않고 모든 출력을 출력 폴더에 직접 저장합니다.",
        "output_dir": "출력 폴더",
        "browse": "찾아보기…",
        "choose_output_title": "출력 폴더 선택",
        "analyze": "분석", "save_selected": "선택한 항목 저장",
        "select_all": "모두 선택", "select_none": "모두 해제",
        "sort": "정렬", "sort_original": "기본값",
        "sort_duration": "길이", "sort_loudness": "소리 크기",
"sort_asc": "오름차순",
        "sort_desc": "내림차순",
        "sort_global": "전체에서 정렬",
        "open_folder": "출력 폴더 열기",
        "results": "분석 결과 (저장할 구간을 선택하세요)",
        "progress": "진행 상황: {pct:.0f}% ({label})",
        "empty": "파일을 추가하고 \"분석\"을 눌러 주세요.",
        "segments_count": "{name} ({count}개 구간)",
        "no_segments": "구간이 감지되지 않았습니다. 감도를 높여 "
                       "다시 분석해 주세요.",
        "play": "재생", "stop": "정지",
        "ready": "준비 완료. 동영상·오디오 파일을 추가해 주세요.",
        "no_dnd": "tkinterdnd2가 없어 드래그 앤 드롭이 비활성화되어 있습니다.",
        "error": "오류: {name}: {e}", "error_plain": "오류: {e}",
        "preview_error": "미리보기 생성 오류: {e}",
        "done": "처리가 완료되었습니다.",
        "saving": "=== 저장: {name} ({count}개 구간) ===",
        "choose_title": "동영상·오디오 파일 선택",
        "file_types": "동영상·오디오 파일", "all_files": "모든 파일",
        "no_selection": "저장할 구간이 선택되지 않았습니다.",
        "no_format": "저장 형식을 선택해 주세요.",
        "reset_defaults": "기본값으로 되돌리기",
        "tip_reset": "모든 설정을 기본값으로 되돌립니다. "
                     "언어와 입력 파일은 그대로입니다.",
        "reset_confirm": "모든 설정을 기본값으로 되돌릴까요?\n"
                         "(언어와 입력 파일은 그대로입니다)",
        "reset_done": "설정을 기본값으로 되돌렸습니다.",
        "denoise_only": "분할 없이 노이즈 제거 저장",
        "denoise_only_check": "전체 노이즈 제거 파일만 저장하기",
        "tip_denoise_only": "구간으로 나누지 않고, 전체 노이즈 제거 "
                            "파일을 선택한 형식으로 저장합니다.",
        "denoise_only_saving": "=== 노이즈 제거만 저장: {name} ===",
    },
}

SLIDERS = [
    ("sensitivity", -10, 10, 0.0, "{:+.0f} dB"),
    ("denoise_strength", 0.0, 2.0, 1.0, "{:.1f}"),
    ("outside_attenuation_db", 0, 20, 10.0, "{:.0f} dB"),
    ("demuffle", 0.0, 2.0, 1.0, "{:.1f}"),
    ("merge_gap", 0.1, 1.5, 0.45, "{:.2f} {sec}"),
    ("pad", 0.0, 1.0, 0.25, "{:.2f} {sec}"),
    ("fade_in", 0.0, 2.0, 0.05, "{:.2f} {sec}"),
    ("fade_out", 0.0, 2.0, 0.30, "{:.2f} {sec}"),
]
AUTO_KEYS = {"sensitivity", "denoise_strength",
             "outside_attenuation_db", "demuffle"}
ANALYZE_KEYS = ["sensitivity", "denoise_strength",
                "outside_attenuation_db", "merge_gap", "pad"]
AUDIO_FORMATS = ["wav", "mp3", "flac", "ogg", "m4a"]
VIDEO_FORMATS = ["mp4", "mkv", "mov", "webm"]
LANGUAGES = {"日本語": "ja", "English": "en", "한국어": "ko"}

def detect_language():
    candidates = []
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(var):
            candidates.append(os.environ[var])
    try:
        candidates.append(locale.getlocale()[0] or "")
    except Exception:
        pass
    for cand in candidates:
        low = cand.lower()
        if low.startswith("ja") or "japanese" in low:
            return "ja"
        if low.startswith("ko") or "korean" in low:
            return "ko"
        if low:
            return "en"
    return "ja"

class Tooltip:

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        self.after_id = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self.after_id = self.widget.after(400, self._show)

    def _cancel(self):
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None

    def _show(self):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_pointerx() + 16
        y = self.widget.winfo_pointery() + 20
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, bg="#ffffe0", fg="#000000",
                 relief="solid", borderwidth=1, padx=6, pady=3,
                 font=("", 9), wraplength=320, justify="left").pack()

    def _hide(self, _event=None):
        self._cancel()
        if self.tip:
            self.tip.destroy()
            self.tip = None

class App:
    def __init__(self, root):
        self.root = root
        root.title("FartSplitter v1.2.0")
        root.geometry("1220x840")
        root.minsize(980, 660)
        self.lang = detect_language()
        self.files = []
        self.results = []
        self.rows = []
        self.log_queue = queue.Queue()
        self.busy = False
        self.last_outdir = None
        self.vars = {}
        self.scales = {}
        self.format_vars = {}
        self.preview_cache = {}
        self.sort_key = "original"
        self.sort_desc = False
        self.sort_global = False
        self.preview_proc = None
        self.playing = None
        self._mci_open = False
        self._set_window_icon()
        self._load_settings()
        self._apply_font()
        self._build_ui()
        self._apply_auto_state()
        self._apply_conflict_state()
        root.after(80, self._poll_queue)
        root.after(60, self._update_playback)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _ui_font(self, size=9):
        if os.name != "nt":
            return ("", size, "normal")
        family = {"ja": "Yu Gothic UI", "ko": "Malgun Gothic"}.get(
            self.lang, "Segoe UI")
        return (family, size, "normal")

    def _apply_font(self):
        if os.name != "nt":
            return
        family = {"ja": "Yu Gothic UI", "ko": "Malgun Gothic"}.get(
            self.lang, "Segoe UI")
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont",
                     "TkHeadingFont"):
            try:
                tkfont.nametofont(name).configure(family=family, size=9,
                                                  weight="normal")
            except tk.TclError:
                pass
        style = ttk.Style(self.root)
        style.configure(".", font=(family, 9))

    def _set_window_icon(self):
        candidates = []
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass) / "app.ico")
        candidates.append(Path(__file__).resolve().parent / "app.ico")
        for icon in candidates:
            if icon.exists():
                try:
                    self.root.iconbitmap(default=str(icon))
                except Exception:
                    pass
                break
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                    "FartSplitter.App")
            except Exception:
                pass

    def t(self, key, **kw):
        return STRINGS[self.lang][key].format(**kw)

    def _build_ui(self):
        left = tk.Frame(self.root, width=460)
        left.pack(side="left", fill="y", padx=(10, 4), pady=8)
        left.pack_propagate(False)
        right = tk.Frame(self.root)
        right.pack(side="left", fill="both", expand=True,
                   padx=(4, 10), pady=8)
        pad = {"padx": 4, "pady": 4}

        lang_row = tk.Frame(left)
        lang_row.pack(fill="x", **pad)
        ttk.Label(lang_row, text=self.t("language")).pack(side="left")
        self.lang_var = tk.StringVar(
            value=[k for k, v in LANGUAGES.items() if v == self.lang][0])
        lang_box = ttk.Combobox(lang_row, textvariable=self.lang_var,
                                values=list(LANGUAGES.keys()),
                                state="readonly", width=12)
        if os.name == "nt":
            lang_box.config(font=self._ui_font(9))
            lang_box.bind("<Button-1>", lambda _e: self.root.option_add(
                "*TCombobox*Listbox.font", self._ui_font(9)))
        lang_box.pack(side="left", padx=8)
        lang_box.bind("<<ComboboxSelected>>",
                      lambda _e: self.root.after_idle(
                          self._on_language_change))
        self.reset_btn = ttk.Button(
            lang_row, text=self.t("reset_defaults"),
            command=self._reset_defaults)
        self.reset_btn.pack(side="right")
        Tooltip(self.reset_btn, self.t("tip_reset"))

        file_frame = ttk.LabelFrame(left, text=self.t("input_files"))
        file_frame.pack(fill="x", **pad)
        list_container = tk.Frame(file_frame)
        list_container.pack(side="left", fill="both", expand=True,
                            padx=6, pady=6)
        self.file_list = tk.Listbox(list_container, height=4,
                                    selectmode="extended",
                                    font=self._ui_font(9))
        self.file_list.pack(fill="both", expand=True)
        for path in self.files:
            self.file_list.insert("end", str(path))
        self.drop_hint = tk.Label(
            list_container,
            text=self.t("drop" if HAS_DND else "drop_no_dnd"),
            font=self._ui_font(10), cursor="hand2", bg="white", fg="#555555")
        self.drop_hint.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.drop_hint.bind("<Button-1>", lambda e: self._choose_files())
        if HAS_DND:
            for widget in (self.file_list, self.drop_hint, file_frame):
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self._on_drop)
                widget.dnd_bind(
                    "<<DropEnter>>",
                    lambda e: self.drop_hint.config(bg="#e8f0fe"))
                widget.dnd_bind(
                    "<<DropLeave>>",
                    lambda e: self.drop_hint.config(bg="white"))
        self._update_drop_hint()
        file_btns = tk.Frame(file_frame)
        file_btns.pack(side="left", padx=2)
        ttk.Button(file_btns, text=self.t("add"),
                   command=self._choose_files).pack(fill="x", pady=2)
        ttk.Button(file_btns, text=self.t("remove"),
                   command=self._remove_selected_files).pack(fill="x", pady=2)
        ttk.Button(file_btns, text=self.t("clear"),
                   command=self._clear_files).pack(fill="x", pady=2)

        frame = ttk.LabelFrame(left, text=self.t("settings"))
        frame.pack(fill="x", **pad)
        self.value_labels = {}
        saved_values = {k: v[0].get() for k, v in self.vars.items()}
        for row, (key, lo, hi, default, fmt) in enumerate(SLIDERS):
            var = tk.DoubleVar(value=saved_values.get(key, default))
            self.vars[key] = (var, fmt)
            label = ttk.Label(frame, text=self.t(key))
            label.grid(row=row, column=0, sticky="w", padx=6, pady=2)
            scale = ttk.Scale(frame, from_=lo, to=hi, variable=var,
                              command=lambda _v, k=key: self._refresh_value(k))
            scale.grid(row=row, column=1, sticky="ew", padx=6)
            self.scales[key] = scale
            tip = self.t(f"tip_{key}")
            Tooltip(label, tip)
            Tooltip(scale, tip)
            self.value_labels[key] = ttk.Label(frame, width=9)
            self.value_labels[key].grid(row=row, column=2, padx=6)
            self._refresh_value(key)
        frame.columnconfigure(1, weight=1)

        if not hasattr(self, "auto_adjust"):
            self.auto_adjust = tk.BooleanVar(value=True)
            self.normalize = tk.BooleanVar(value=True)
            self.balance = tk.BooleanVar(value=True)
            self.include_full = tk.BooleanVar(value=False)
            for fmt in AUDIO_FORMATS + VIDEO_FORMATS:
                self.format_vars[fmt] = tk.BooleanVar(value=(fmt == "wav"))
        for key, var, command in (
                ("auto_adjust", self.auto_adjust,
                 self._apply_auto_state),
                ("normalize", self.normalize, None),
                ("balance", self.balance, None)):
            check = ttk.Checkbutton(left, text=self.t(key),
                                    variable=var, command=command)
            check.pack(anchor="w", padx=8)
            Tooltip(check, self.t(f"tip_{key}"))

        fmt_frame = ttk.LabelFrame(left, text=self.t("formats"))
        fmt_frame.pack(fill="x", **pad)
        ttk.Label(fmt_frame, text=self.t("audio")).grid(
            row=0, column=0, padx=6, pady=3, sticky="w")
        for col, fmt in enumerate(AUDIO_FORMATS, start=1):
            ttk.Checkbutton(fmt_frame, text=fmt.upper(), width=7,
                            variable=self.format_vars[fmt]).grid(
                                row=0, column=col, padx=3, sticky="w")
        ttk.Label(fmt_frame, text=self.t("video")).grid(
            row=1, column=0, padx=6, pady=3, sticky="w")
        for col, fmt in enumerate(VIDEO_FORMATS, start=1):
            ttk.Checkbutton(fmt_frame, text=fmt.upper(), width=7,
                            variable=self.format_vars[fmt]).grid(
                                row=1, column=col, padx=3, sticky="w")
        for col in range(1, 6):
            fmt_frame.columnconfigure(col, uniform="fmt", weight=1)
        self.include_full_check = ttk.Checkbutton(
            fmt_frame, text=self.t("include_full"),
            variable=self.include_full,
            command=self._apply_conflict_state)
        self.include_full_check.grid(row=2, column=0, columnspan=6,
                                     padx=6, pady=3, sticky="w")
        Tooltip(self.include_full_check, self.t("tip_include_full"))
        if not hasattr(self, "merge"):
            self.merge = tk.BooleanVar(value=False)
            self.denoise_only = tk.BooleanVar(value=False)
            DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            self.output_dir = tk.StringVar(
                value=str(DEFAULT_OUTPUT_DIR))
        merge_check = ttk.Checkbutton(
            fmt_frame, text=self.t("merge"), variable=self.merge)
        merge_check.grid(row=3, column=0, columnspan=6, padx=6,
                         pady=3, sticky="w")
        Tooltip(merge_check, self.t("tip_merge"))
        self.denoise_only_check = ttk.Checkbutton(
            fmt_frame, text=self.t("denoise_only_check"),
            variable=self.denoise_only,
            command=self._on_denoise_only_toggle)
        self.denoise_only_check.grid(row=4, column=0, columnspan=6,
                                     padx=6, pady=3, sticky="w")
        Tooltip(self.denoise_only_check, self.t("tip_denoise_only"))
        ttk.Label(fmt_frame, text=self.t("output_dir")).grid(
            row=5, column=0, columnspan=6, padx=6, pady=(6, 0),
            sticky="w")
        out_row = tk.Frame(fmt_frame)
        out_row.grid(row=6, column=0, columnspan=6, padx=6, pady=3,
                     sticky="ew")
        ttk.Entry(out_row, textvariable=self.output_dir).pack(
            side="left", fill="x", expand=True)
        ttk.Button(out_row, text=self.t("browse"),
                   command=self._choose_output_dir).pack(
                       side="left", padx=(6, 0))

        self.analyze_btn = ttk.Button(
            left,
            text=self.t("denoise_only" if self.denoise_only.get()
                        else "analyze"),
            command=self._start_analyze,
            state="normal" if self.files and not self.busy else "disabled")
        self.analyze_btn.pack(fill="x", padx=7, pady=6)

        log_font = ({"ja": "Yu Gothic UI", "ko": "Malgun Gothic"}.get(self.lang, "Segoe UI"), 9, "normal") if os.name == "nt" \
            else ("", 9, "normal")
        self.log = tk.Text(left, height=7, state="disabled", font=log_font)
        self.log.pack(fill="both", expand=True, **pad)

        self.result_heading = ttk.Label(right, text=self.t("results"))
        self.result_heading.pack(anchor="w", pady=(0, 2))
        sort_row = tk.Frame(right)
        sort_row.pack(fill="x", pady=(0, 4))
        ttk.Label(sort_row, text=self.t("sort")).pack(side="left")
        self.sort_keys = ["original", "duration", "loudness"]
        self.sort_var = tk.StringVar(
            value=self.t("sort_" + self.sort_key))
        sort_box = ttk.Combobox(
            sort_row, textvariable=self.sort_var, state="readonly",
            values=[self.t("sort_" + k) for k in self.sort_keys],
            width=14)
        sort_box.pack(side="left", padx=6)
        sort_box.bind("<<ComboboxSelected>>", self._on_sort_change)
        if os.name == "nt":
            sort_box.config(font=self._ui_font(9))
            sort_box.bind("<Button-1>", lambda _e: self.root.option_add(
                "*TCombobox*Listbox.font", self._ui_font(9)))
        self.sort_order_var = tk.StringVar(
            value=self.t("sort_desc" if self.sort_desc else "sort_asc"))
        order_box = ttk.Combobox(
            sort_row, textvariable=self.sort_order_var, state="readonly",
            values=[self.t("sort_asc"), self.t("sort_desc")], width=10)
        order_box.pack(side="left")
        order_box.bind("<<ComboboxSelected>>", self._on_sort_change)
        if os.name == "nt":
            order_box.config(font=self._ui_font(9))
            order_box.bind("<Button-1>", lambda _e: self.root.option_add(
                "*TCombobox*Listbox.font", self._ui_font(9)))
        self.sort_global_var = tk.BooleanVar(value=self.sort_global)
        ttk.Checkbutton(sort_row, text=self.t("sort_global"),
                        variable=self.sort_global_var,
                        command=self._on_sort_change).pack(
                            side="left", padx=8)
        self.result_frame = tk.Frame(
            right, highlightthickness=1, highlightbackground="#cccccc")
        self.result_frame.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(self.result_frame, highlightthickness=0,
                                bd=0)
        scrollbar = ttk.Scrollbar(self.result_frame, orient="vertical",
                                  command=self.canvas.yview)
        self.rows_frame = tk.Frame(self.canvas)
        self.rows_frame.bind("<Configure>", self._on_rows_configure)
        self.canvas.bind("<Configure>", self._on_rows_configure)
        self.rows_window = self.canvas.create_window(
            (0, 0), window=self.rows_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set,
                              yscrollincrement=24)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.empty_label = None
        if not self.results:
            self.empty_label = ttk.Label(
                self.rows_frame, text=self.t("empty"))
            self.empty_label.pack(anchor="w", padx=10, pady=8)

        result_btns = tk.Frame(right)
        result_btns.pack(fill="x", pady=(6, 0))
        ttk.Button(result_btns, text=self.t("select_all"),
                   command=lambda: self._set_all_rows(True)).grid(
                       row=0, column=0, padx=3, pady=3, sticky="ew")
        ttk.Button(result_btns, text=self.t("select_none"),
                   command=lambda: self._set_all_rows(False)).grid(
                       row=0, column=1, padx=3, pady=3, sticky="ew")
        self.save_btn = ttk.Button(
            result_btns, text=self.t("save_selected"),
            command=self._start_save,
            state="normal" if self.rows and not self.busy else "disabled")
        self.save_btn.grid(row=0, column=2, padx=3, pady=3, sticky="ew")
        self.open_btn = ttk.Button(
            result_btns, text=self.t("open_folder"),
            command=self._open_outdir,
            state="normal" if self.last_outdir else "disabled")
        self.open_btn.grid(row=0, column=3, padx=3, pady=3, sticky="ew")
        for col in range(4):
            result_btns.columnconfigure(col, weight=1)

    def _rebuild_ui(self):
        self._stop_preview()
        log_text = self.log.get("1.0", "end-1c") if hasattr(self, "log") else ""
        results = self.results
        selections = {}
        for row in self.rows:
            selections[(row["result"], row["segment"])] = row["var"].get()
        for child in self.root.winfo_children():
            child.destroy()
        self.results = []
        self.rows = []
        self._build_ui()
        self._apply_auto_state()
        self._apply_conflict_state()
        if log_text:
            self._log(log_text)
        for analysis in results:
            self._add_result_rows(analysis, selections=selections)

    def _on_language_change(self, _event=None):
        new_lang = LANGUAGES.get(self.lang_var.get(), "ja")
        if new_lang != self.lang:
            self.lang = new_lang
            self._apply_font()
            self._rebuild_ui()

    def _on_mousewheel(self, event):
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return
        self._wheel_accum = getattr(self, "_wheel_accum", 0) - delta
        steps = int(self._wheel_accum / 40)
        if steps:
            self._wheel_accum -= steps * 40
            self.canvas.yview_scroll(steps, "units")

    def _refresh_value(self, key):
        var, fmt = self.vars[key]
        self.value_labels[key].config(
            text=fmt.format(var.get(), sec=self.t("sec")))

    def _apply_auto_state(self):
        state = "disabled" if self.auto_adjust.get() else "normal"
        for key in AUTO_KEYS:
            if key in self.scales:
                self.scales[key].config(state=state)

    def _apply_conflict_state(self):
        if self.include_full.get() and self.denoise_only.get():
            self.include_full.set(False)
        self.include_full_check.config(
            state="disabled" if self.denoise_only.get() else "normal")
        self.denoise_only_check.config(
            state="disabled" if self.include_full.get() else "normal")
        fade_state = "disabled" if self.denoise_only.get() else "normal"
        for key in ("fade_in", "fade_out"):
            if key in self.scales:
                self.scales[key].config(state=fade_state)

    def _on_denoise_only_toggle(self):
        self._update_analyze_button_text()
        self._apply_conflict_state()

    def _reset_defaults(self):
        if self.busy:
            return
        if not messagebox.askyesno("FartSplitter",
                                   self.t("reset_confirm")):
            return
        for key, _lo, _hi, default, _fmt in SLIDERS:
            self.vars[key][0].set(default)
            self._refresh_value(key)
        self.auto_adjust.set(True)
        self.normalize.set(True)
        self.balance.set(True)
        self.include_full.set(False)
        self.merge.set(False)
        self.denoise_only.set(False)
        self._update_analyze_button_text()
        for fmt, var in self.format_vars.items():
            var.set(fmt == "wav")
        DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.output_dir.set(str(DEFAULT_OUTPUT_DIR))
        self.sort_key = "original"
        self.sort_desc = False
        self.sort_global = False
        if hasattr(self, "sort_var"):
            self.sort_var.set(self.t("sort_original"))
            self.sort_order_var.set(self.t("sort_asc"))
            self.sort_global_var.set(False)
        self._apply_auto_state()
        self._apply_conflict_state()
        if self.results:
            self._rebuild_rows()
        self._save_settings()
        self._log(self.t("reset_done"))

    def _choose_files(self):
        file_types = [
            (self.t("file_types"),
             "*.mp4 *.mov *.mkv *.webm *.avi *.wmv *.flv *.m4v *.mpg "
             "*.mpeg *.ts *.mts *.3gp *.wav *.mp3 *.m4a *.aac *.flac "
             "*.ogg *.opus *.wma *.aiff *.aif *.amr *.mka"),
            (self.t("all_files"), "*.*")]
        paths = filedialog.askopenfilenames(
            title=self.t("choose_title"), filetypes=file_types)
        if paths:
            self._add_files(list(paths))

    def _update_drop_hint(self):
        if self.files:
            self.drop_hint.place_forget()
        else:
            self.drop_hint.place(relx=0, rely=0, relwidth=1, relheight=1)

    def _choose_output_dir(self):
        path = filedialog.askdirectory(
            title=self.t("choose_output_title"))
        if path:
            self.output_dir.set(path)

    def _on_drop(self, event):
        self.drop_hint.config(bg="white")
        paths = [p for p in self.root.tk.splitlist(event.data)
                 if p and Path(p).is_file()]
        if paths:
            self._add_files(paths)

    def _add_files(self, paths):
        for p in paths:
            path = Path(p)
            if path not in self.files:
                self.files.append(path)
                self.file_list.insert("end", str(path))
        self._update_drop_hint()
        self._update_action_buttons()

    def _update_action_buttons(self):
        state = "normal" if self.files and not self.busy else "disabled"
        self.analyze_btn.config(state=state)

    def _update_analyze_button_text(self):
        self.analyze_btn.config(
            text=self.t("denoise_only" if self.denoise_only.get()
                        else "analyze"))

    def _remove_selected_files(self):
        for i in reversed(self.file_list.curselection()):
            self.file_list.delete(i)
            del self.files[i]
        self._update_drop_hint()
        self._update_action_buttons()

    def _clear_files(self):
        self.files = []
        self.file_list.delete(0, "end")
        self._update_drop_hint()
        self._update_action_buttons()

    def _analyze_params(self):
        return {key: self.vars[key][0].get() for key in ANALYZE_KEYS}

    def _start_analyze(self):
        if self.denoise_only.get():
            self._start_denoise_only()
            return
        if self.busy or not self.files:
            return
        self._stop_preview()
        self._set_busy(True)
        self._clear_rows()
        threading.Thread(
            target=self._analyze_worker,
            args=(list(self.files), self._analyze_params(),
                  self.auto_adjust.get(), self.lang),
            daemon=True).start()

    def _analyze_worker(self, files, params, auto, lang):
        total = max(1, len(files))
        for i, path in enumerate(files):
            self.log_queue.put(("log", f"\n=== {path.name} ==="))

            def progress(frac, label, i=i, path=path):
                pct = (i + frac) / total * 100
                self.log_queue.put(
                    ("progress", (pct, f"{path.name}: {label}")))

            try:
                analysis = analyze_file(
                    path, auto_adjust_enabled=auto,
                    log=lambda m: self.log_queue.put(("log", str(m))),
                    progress=progress, lang=lang, **params)
                self.log_queue.put(("result", analysis))
            except Exception as e:
                self.log_queue.put(
                    ("log", STRINGS[lang]["error"].format(
                        name=path.name, e=e)))
                progress(1.0, {"en": "Error", "ko": "오류"}.get(lang, "エラー"))
        done_label = {"en": "Analysis complete", "ko": "분석 완료"}.get(lang, "解析完了")
        self.log_queue.put(("progress", (100.0, done_label)))
        self.log_queue.put(("done", None))

    def _start_denoise_only(self):
        if self.busy or not self.files:
            return
        formats = tuple(fmt for fmt, var in self.format_vars.items()
                        if var.get())
        if not formats:
            messagebox.showinfo("FartSplitter", self.t("no_format"))
            return
        self._stop_preview()
        self._set_busy(True)
        threading.Thread(
            target=self._denoise_only_worker,
            args=(list(self.files), self._analyze_params(),
                  self.auto_adjust.get(), formats,
                  self.normalize.get(), self.balance.get(),
                  self.vars["demuffle"][0].get(), self.merge.get(),
                  self.output_dir.get().strip(), self.lang),
            daemon=True).start()

    def _denoise_only_worker(self, files, params, auto, formats,
                             normalize, balance, demuffle, merge,
                             output_dir, lang):
        base_outdir = (Path(output_dir) if output_dir
                       else DEFAULT_OUTPUT_DIR)
        base_outdir.mkdir(parents=True, exist_ok=True)
        total = max(1, len(files))
        for i, path in enumerate(files):
            self.log_queue.put(
                ("log", "\n" + STRINGS[lang]["denoise_only_saving"].format(
                    name=path.name)))

            def progress(frac, label, i=i, path=path):
                pct = (i + frac) / total * 100
                self.log_queue.put(
                    ("progress", (pct, f"{path.name}: {label}")))

            try:
                analysis = analyze_file(
                    path, auto_adjust_enabled=auto,
                    log=lambda m: self.log_queue.put(("log", str(m))),
                    progress=lambda frac, label: progress(
                        frac * 0.9, label),
                    lang=lang, **params)
                effective = demuffle
                if auto:
                    info = analysis.get("auto_adjust") or {}
                    if "demuffle" in info:
                        effective = float(info["demuffle"])
                file_outdir = (
                    base_outdir if merge else
                    base_outdir / (path.stem + "_farts"))
                export_full(
                    analysis, outdir=file_outdir, formats=formats,
                    normalize=normalize, balance=balance,
                    demuffle=effective,
                    log=lambda m: self.log_queue.put(("log", str(m))),
                    progress=lambda frac, label: progress(
                        0.9 + frac * 0.1, label),
                    lang=lang)
                self.last_outdir = file_outdir
            except Exception as e:
                self.log_queue.put(
                    ("log", STRINGS[lang]["error"].format(
                        name=path.name, e=e)))
                progress(1.0, {"en": "Error", "ko": "오류"}.get(lang, "エラー"))
        done_label = {"en": "Save complete", "ko": "저장 완료"}.get(lang, "保存完了")
        self.log_queue.put(("progress", (100.0, done_label)))
        self.log_queue.put(("done", None))

    def _clear_rows(self):
        for child in self.rows_frame.winfo_children():
            child.destroy()
        self.results = []
        self.rows = []
        self.preview_cache = {}
        self.save_btn.config(state="disabled")

    def _on_rows_configure(self, event=None):
        height = max(self.rows_frame.winfo_reqheight(),
                     self.canvas.winfo_height())
        width = max(self.rows_frame.winfo_reqwidth(),
                    self.canvas.winfo_width())
        self.canvas.itemconfigure(self.rows_window, height=height,
                                  width=width)
        self.canvas.configure(scrollregion=(0, 0, width, height))

    def _sort_value(self, analysis, seg_index):
        a, b, _pk = analysis["segments"][seg_index]
        if self.sort_key == "duration":
            return b - a
        core = analysis["cleaned"][:, int(a * SR):int(b * SR)]
        return float(20 * np.log10(
            np.sqrt(np.mean(core ** 2)) + 1e-12)) if core.size else -120.0

    def _create_row(self, result_index, seg_index, selections=None,
                    show_name=False):
        analysis = self.results[result_index]
        a, b, pk = analysis["segments"][seg_index]
        sec = self.t("sec")
        row = tk.Frame(self.rows_frame)
        row.pack(fill="x", padx=10, pady=2)
        selected = True
        if selections is not None:
            selected = selections.get((result_index, seg_index), True)
        var = tk.BooleanVar(value=selected)
        ttk.Checkbutton(row, variable=var).pack(side="left")
        label = f"#{seg_index + 1:02d}  {a:.2f}-{b:.2f}{sec} ({b - a:.2f}{sec})"
        if show_name:
            label = f"{analysis['input_path'].name}  {label}"
        ttk.Label(row, width=52 if show_name else 30, anchor="w",
                  text=label).pack(side="left")
        audio, _ca, _cb = segment_audio(analysis, seg_index)
        wave = tk.Canvas(row, width=WAVE_WIDTH, height=WAVE_HEIGHT,
                         bg="white", highlightthickness=1,
                         highlightbackground="#cccccc", cursor="hand2")
        peaks = waveform_peaks(audio, points=WAVE_WIDTH // 2)
        for x, p in enumerate(peaks):
            h = max(1, int(p * (WAVE_HEIGHT // 2 - 2)))
            wave.create_line(x * 2, WAVE_HEIGHT // 2 - h,
                             x * 2, WAVE_HEIGHT // 2 + h, fill="#3366cc")
        playhead = wave.create_line(0, 0, 0, WAVE_HEIGHT, fill="#e03131",
                                    width=2, state="hidden")
        wave.pack(side="left", padx=6)
        wave.bind("<Button-1>",
                  lambda e, r=result_index, s=seg_index:
                  self._waveform_click(r, s, e))
        wave.bind("<B1-Motion>",
                  lambda e, r=result_index, s=seg_index:
                  self._waveform_drag(r, s, e))
        play_btn = ttk.Button(
            row, text=self.t("play"), width=6,
            command=lambda r=result_index, s=seg_index:
            self._toggle_preview(r, s))
        play_btn.pack(side="left")
        self.rows.append({"result": result_index, "segment": seg_index,
                          "var": var, "wave": wave, "playhead": playhead,
                          "play_btn": play_btn})

    def _add_result_rows(self, analysis, selections=None):
        if not self.results:
            self.canvas.yview_moveto(0)
            if getattr(self, "empty_label", None) is not None:
                self.empty_label.destroy()
                self.empty_label = None
        result_index = len(self.results)
        self.results.append(analysis)
        name = analysis["input_path"].name
        ttk.Label(self.rows_frame,
                  text=self.t("segments_count", name=name,
                              count=len(analysis["segments"])),
                  font=("", 10, "bold")).pack(anchor="w", padx=10,
                                              pady=(4, 2))
        if not analysis["segments"]:
            ttk.Label(self.rows_frame, text=self.t("no_segments")).pack(
                anchor="w", padx=24)
            return
        order = list(range(len(analysis["segments"])))
        if self.sort_key != "original" and not self.sort_global:
            order.sort(key=lambda i: self._sort_value(analysis, i),
                       reverse=self.sort_desc)
        elif self.sort_desc and not self.sort_global:
            order.reverse()
        for seg_index in order:
            self._create_row(result_index, seg_index, selections)
        self.save_btn.config(state="normal")
        threading.Thread(target=self._prepare_previews,
                         args=(result_index,), daemon=True).start()
        self.root.after_idle(self._on_rows_configure)
        if self.sort_global:
            self.root.after_idle(self._rebuild_rows)

    def _on_sort_change(self, _event=None):
        labels = {self.t("sort_" + k): k for k in self.sort_keys}
        new_key = labels.get(self.sort_var.get(), "original")
        if new_key != self.sort_key:
            self.sort_key = new_key
            self.sort_order_var.set(self.t(
                "sort_desc" if new_key in ("duration", "loudness")
                else "sort_asc"))
        self.sort_desc = self.sort_order_var.get() == self.t("sort_desc")
        self.sort_global = self.sort_global_var.get()
        if self.results:
            self._rebuild_rows()

    def _rebuild_rows(self):
        self._stop_preview()
        selections = {(row["result"], row["segment"]): row["var"].get()
                      for row in self.rows}
        results = self.results
        for child in self.rows_frame.winfo_children():
            child.destroy()
        self.results = []
        self.rows = []
        self.empty_label = None
        if self.sort_global and results:
            self.results = results
            if getattr(self, "empty_label", None) is not None:
                self.empty_label = None
            pairs = [(r, s) for r, analysis in enumerate(results)
                     for s in range(len(analysis["segments"]))]
            if self.sort_key != "original":
                pairs.sort(key=lambda p: self._sort_value(
                    results[p[0]], p[1]), reverse=self.sort_desc)
            elif self.sort_desc:
                pairs.reverse()
            for r, s in pairs:
                self._create_row(r, s, selections, show_name=True)
            if pairs:
                self.save_btn.config(state="normal")
            for r in range(len(results)):
                threading.Thread(target=self._prepare_previews,
                                 args=(r,), daemon=True).start()
            return
        for analysis in results:
            self._add_result_rows(analysis, selections=selections)

    def _set_all_rows(self, value):
        for row in self.rows:
            row["var"].set(value)

    def _find_row(self, result_index, seg_index):
        for row in self.rows:
            if row["result"] == result_index and row["segment"] == seg_index:
                return row
        return None

    def _effective_demuffle(self, analysis):
        if self.auto_adjust.get():
            info = analysis.get("auto_adjust") or {}
            if "demuffle" in info:
                return float(info["demuffle"])
        return self.vars["demuffle"][0].get()

    def _preview_key(self, result_index, seg_index):
        return (result_index, seg_index, self.normalize.get(),
                self.balance.get(),
                round(self.vars["fade_in"][0].get(), 2),
                round(self.vars["fade_out"][0].get(), 2),
                round(self._effective_demuffle(
                    self.results[result_index]), 2))

    def _segment_duration(self, analysis, seg_index):
        a, b, _pk = analysis["segments"][seg_index]
        pad = analysis["params"]["pad"]
        return min(analysis["duration"], b + pad) - max(0.0, a - pad)

    def _render_preview(self, result_index, seg_index, key):
        _r, _s, normalize, balance, fade_in, fade_out, demuffle = key
        analysis = self.results[result_index]
        audio, ca, _cb = segment_audio(analysis, seg_index)
        if balance:
            a, b, _pk = analysis["segments"][seg_index]
            core = slice(int((a - ca) * SR), int((b - ca) * SR))
            audio = balance_stereo(audio, core)
        audio = demuffle_audio(audio, demuffle)
        if normalize:
            a, b, _pk = analysis["segments"][seg_index]
            core = slice(int((a - ca) * SR), int((b - ca) * SR))
            gain = normalize_gain_db(audio, core)
            audio = audio * (10 ** (gain / 20.0))
        audio = apply_fades(audio, fade_in, fade_out)
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        path = PREVIEW_DIR / (
            f"preview_{result_index}_{seg_index}_"
            f"{int(normalize)}_{int(balance)}_"
            f"{fade_in}_{fade_out}_{demuffle}.wav")
        write_wav(path, audio)
        self.preview_cache[key] = path
        return path

    def _prepare_previews(self, result_index):
        if result_index >= len(self.results):
            return
        analysis = self.results[result_index]
        for seg_index in range(len(analysis["segments"])):
            key = self._preview_key(result_index, seg_index)
            if key not in self.preview_cache:
                try:
                    self._render_preview(result_index, seg_index, key)
                except Exception:
                    pass

    def _toggle_preview(self, result_index, seg_index):
        if (self.playing and self.playing["result"] == result_index
                and self.playing["segment"] == seg_index):
            self._stop_preview()
            return
        self._preview(result_index, seg_index, offset=0.0)

    def _waveform_click(self, result_index, seg_index, event):
        frac = max(0.0, min(1.0, event.x / WAVE_WIDTH))
        analysis = self.results[result_index]
        offset = frac * self._segment_duration(analysis, seg_index)
        if (self.playing and self.playing["result"] == result_index
                and self.playing["segment"] == seg_index):
            self._seek_to(offset)
        else:
            self._preview(result_index, seg_index, offset=offset)

    def _waveform_drag(self, result_index, seg_index, event):
        if (self.playing and self.playing["result"] == result_index
                and self.playing["segment"] == seg_index):
            frac = max(0.0, min(1.0, event.x / WAVE_WIDTH))
            analysis = self.results[result_index]
            self._seek_to(frac * self._segment_duration(analysis, seg_index))

    def _preview(self, result_index, seg_index, offset=0.0):
        self._stop_preview()
        key = self._preview_key(result_index, seg_index)
        analysis = self.results[result_index]
        duration = self._segment_duration(analysis, seg_index)
        path = self.preview_cache.get(key)
        if path is not None and path.exists():
            self._play(path, duration, result_index, seg_index, offset)
            return

        def worker():
            try:
                rendered = self._render_preview(result_index, seg_index, key)
                self.log_queue.put(
                    ("play", (rendered, duration, result_index,
                              seg_index, offset)))
            except Exception as e:
                self.log_queue.put(
                    ("log", self.t("preview_error", e=e)))

        threading.Thread(target=worker, daemon=True).start()

    def _mci(self, command):
        import ctypes
        buf = ctypes.create_unicode_buffer(256)
        ctypes.windll.winmm.mciSendStringW(command, buf, 256, None)
        return buf.value

    def _play(self, path, duration, result_index, seg_index, offset=0.0):
        self.playing = {"path": Path(path), "duration": duration,
                        "result": result_index, "segment": seg_index,
                        "offset": offset, "started": time.monotonic()}
        row = self._find_row(result_index, seg_index)
        if row:
            row["play_btn"].config(text=self.t("stop"))
            row["wave"].itemconfig(row["playhead"], state="normal")
        self._move_playhead(offset)
        if os.name == "nt":
            try:
                if self._mci_open:
                    self._mci("close preview")
                if '"' in str(path):
                    raise ValueError("invalid preview path")
                self._mci(f'open "{path}" type waveaudio alias preview')
                self._mci("set preview time format milliseconds")
                self._mci_open = True
                self._mci(f"play preview from {int(offset * 1000)}")
                return
            except Exception:
                self._mci_open = False
                winsound.PlaySound(str(path), winsound.SND_FILENAME
                                   | winsound.SND_ASYNC)
        else:
            self._start_external_player(path, offset)

    def _start_external_player(self, path, offset):
        if self.preview_proc and self.preview_proc.poll() is None:
            self.preview_proc.terminate()
        self.preview_proc = None
        for cmd in (["ffplay", "-nodisp", "-autoexit", "-loglevel",
                     "quiet", "-ss", f"{offset:.3f}", str(path)],
                    ["aplay", "-q", str(path)]):
            try:
                self.preview_proc = subprocess.Popen(
                    cmd, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, **NO_WINDOW)
                break
            except FileNotFoundError:
                continue

    def _playback_position(self):
        if not self.playing:
            return 0.0
        if os.name == "nt" and self._mci_open:
            try:
                return int(self._mci("status preview position")) / 1000.0
            except Exception:
                pass
        return self.playing["offset"] + (
            time.monotonic() - self.playing["started"])

    def _seek_to(self, seconds):
        if not self.playing:
            return
        seconds = max(0.0, min(seconds, self.playing["duration"]))
        self.playing["offset"] = seconds
        self.playing["started"] = time.monotonic()
        if os.name == "nt" and self._mci_open:
            self._mci(f"play preview from {int(seconds * 1000)}")
        elif os.name != "nt":
            self._start_external_player(self.playing["path"], seconds)
        self._move_playhead(seconds)

    def _move_playhead(self, pos):
        if not self.playing:
            return
        row = self._find_row(self.playing["result"],
                             self.playing["segment"])
        if not row:
            return
        duration = self.playing["duration"] or 1.0
        x = max(0.0, min(1.0, pos / duration)) * WAVE_WIDTH
        row["wave"].coords(row["playhead"], x, 0, x, WAVE_HEIGHT)
        row["wave"].itemconfig(row["playhead"], state="normal")

    def _update_playback(self):
        if self.playing:
            pos = self._playback_position()
            if pos >= self.playing["duration"]:
                self._stop_preview()
            else:
                self._move_playhead(pos)
        self.root.after(60, self._update_playback)

    def _stop_preview(self):
        if os.name == "nt":
            try:
                if self._mci_open:
                    self._mci("stop preview")
                    self._mci("close preview")
                    self._mci_open = False
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        if self.preview_proc and self.preview_proc.poll() is None:
            self.preview_proc.terminate()
        self.preview_proc = None
        if self.playing:
            row = self._find_row(self.playing["result"],
                                 self.playing["segment"])
            if row:
                row["play_btn"].config(text=self.t("play"))
                row["wave"].itemconfig(row["playhead"], state="hidden")
        self.playing = None

    def _start_save(self):
        if self.busy:
            return
        if self.denoise_only.get() and self.results:
            formats = tuple(fmt for fmt, var in self.format_vars.items()
                            if var.get())
            if not formats:
                messagebox.showinfo("FartSplitter", self.t("no_format"))
                return
            self._stop_preview()
            self._set_busy(True)
            threading.Thread(
                target=self._save_full_only_worker,
                args=(list(self.results), formats, self.normalize.get(),
                      self.balance.get(), self.auto_adjust.get(),
                      self.vars["demuffle"][0].get(), self.merge.get(),
                      self.output_dir.get().strip(), self.lang),
                daemon=True).start()
            return
        selected = {}
        for row in self.rows:
            if row["var"].get():
                selected.setdefault(row["result"], []).append(row["segment"])
        if not selected:
            messagebox.showinfo("FartSplitter", self.t("no_selection"))
            return
        formats = tuple(fmt for fmt, var in self.format_vars.items()
                        if var.get())
        if not formats:
            messagebox.showinfo("FartSplitter", self.t("no_format"))
            return
        self._stop_preview()
        self._set_busy(True)
        threading.Thread(
            target=self._save_worker,
            args=(selected, formats, self.normalize.get(),
                  self.include_full.get(),
                  self.vars["fade_in"][0].get(),
                  self.vars["fade_out"][0].get(), self.lang,
                  self.merge.get(),
                  self.output_dir.get().strip()),
            daemon=True).start()

    def _save_full_only_worker(self, results, formats, normalize,
                               balance, auto, demuffle, merge,
                               output_dir, lang):
        base_outdir = (Path(output_dir) if output_dir
                       else DEFAULT_OUTPUT_DIR)
        base_outdir.mkdir(parents=True, exist_ok=True)
        total = max(1, len(results))
        for i, analysis in enumerate(results):
            path = analysis["input_path"]
            self.log_queue.put(
                ("log", "\n" + STRINGS[lang]["denoise_only_saving"].format(
                    name=path.name)))

            def progress(frac, label, i=i):
                self.log_queue.put(
                    ("progress", ((i + frac) / total * 100, label)))

            try:
                effective = demuffle
                if auto:
                    info = analysis.get("auto_adjust") or {}
                    if "demuffle" in info:
                        effective = float(info["demuffle"])
                file_outdir = (
                    base_outdir if merge else
                    base_outdir / (path.stem + "_farts"))
                export_full(
                    analysis, outdir=file_outdir, formats=formats,
                    normalize=normalize, balance=balance,
                    demuffle=effective,
                    log=lambda m: self.log_queue.put(("log", str(m))),
                    progress=progress, lang=lang)
                self.last_outdir = file_outdir
            except Exception as e:
                self.log_queue.put(
                    ("log", STRINGS[lang]["error"].format(
                        name=path.name, e=e)))
        done_label = {"en": "Save complete", "ko": "저장 완료"}.get(lang, "保存完了")
        self.log_queue.put(("progress", (100.0, done_label)))
        self.log_queue.put(("done", None))

    def _save_worker(self, selected, formats, normalize, include_full,
                     fade_in, fade_out, lang,
                     merge=False, output_dir=""):
        base_outdir = (Path(output_dir) if output_dir
                       else DEFAULT_OUTPUT_DIR)
        base_outdir.mkdir(parents=True, exist_ok=True)
        total = max(1, sum(len(v) for v in selected.values()))
        done = 0
        for result_index, indices in selected.items():
            analysis = self.results[result_index]
            self.log_queue.put(
                ("log", "\n" + STRINGS[lang]["saving"].format(
                    name=analysis["input_path"].name,
                    count=len(indices))))
            try:
                def progress(frac, label, done=done, indices=indices):
                    pct = (done + frac * len(indices)) / total * 100
                    self.log_queue.put(("progress", (pct, label)))

                file_outdir = (
                    base_outdir if merge else
                    base_outdir
                    / (analysis["input_path"].stem + "_farts"))
                export_segments(
                    analysis, indices,
                    outdir=file_outdir, formats=formats,
                    normalize=normalize, balance=self.balance.get(),
                    include_full=include_full,
                    fade_in=fade_in, fade_out=fade_out,
                    demuffle=self._effective_demuffle(analysis),
                    log=lambda m: self.log_queue.put(("log", str(m))),
                    progress=progress, lang=lang)
                done += len(indices)
                self.last_outdir = file_outdir
            except Exception as e:
                self.log_queue.put(
                    ("log", STRINGS[lang]["error_plain"].format(e=e)))
        done_label = {"en": "Save complete", "ko": "저장 완료"}.get(lang, "保存完了")
        self.log_queue.put(("progress", (100.0, done_label)))
        self.log_queue.put(("done", None))

    def _set_busy(self, busy):
        self.busy = busy
        self._update_action_buttons()
        self.reset_btn.config(state="disabled" if busy else "normal")
        if not busy and self.rows:
            self.save_btn.config(state="normal")

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.log_queue.get_nowait()
                if kind == "log":
                    self._log(payload)
                elif kind == "result":
                    self._add_result_rows(payload)
                elif kind == "play":
                    path, duration, r, s, offset = payload
                    self._play(path, duration, r, s, offset)
                elif kind == "progress":
                    pct, label = payload
                    self.result_heading.config(
                        text=self.t("results") + "　"
                        + self.t("progress", pct=pct, label=label))
                elif kind == "done":
                    self._set_busy(False)
                    if self.last_outdir:
                        self.open_btn.config(state="normal")
                    self._log(self.t("done"))
        except queue.Empty:
            pass
        self.root.after(80, self._poll_queue)

    def _log(self, msg):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def _open_outdir(self):
        if not self.last_outdir or not Path(self.last_outdir).is_dir():
            return
        if os.name == "nt":
            os.startfile(self.last_outdir)
        elif sys.platform == "darwin":
            subprocess.run(["open", str(self.last_outdir)], **NO_WINDOW)
        else:
            subprocess.run(["xdg-open", str(self.last_outdir)], **NO_WINDOW)

    def _load_settings(self):
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if data.get("settings_version", 1) < 3:
                return
            self.lang = data.get("language", "ja")
            if self.lang not in STRINGS:
                self.lang = detect_language()
            self._pending_slider_values = {
                k: min(max(float(data[k]), lo), hi)
                for k, lo, hi, _d, _f in SLIDERS
                if isinstance(data.get(k), (int, float))}
            self.auto_adjust = tk.BooleanVar(
                value=bool(data.get("auto_adjust", True)))
            self.normalize = tk.BooleanVar(
                value=bool(data.get("normalize", True)))
            self.balance = tk.BooleanVar(
                value=bool(data.get("balance", True)))
            self.include_full = tk.BooleanVar(
                value=bool(data.get("include_full", False)))
            self.merge = tk.BooleanVar(
                value=bool(data.get("merge", False)))
            self.denoise_only = tk.BooleanVar(
                value=bool(data.get("denoise_only", False)))
            output_dir = data.get("output_dir", "")
            DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            self.output_dir = tk.StringVar(
                value=output_dir[:1024]
                if isinstance(output_dir, str) and output_dir
                else str(DEFAULT_OUTPUT_DIR))
            for fmt in AUDIO_FORMATS + VIDEO_FORMATS:
                self.format_vars[fmt] = tk.BooleanVar(
                    value=bool(data.get(f"fmt_{fmt}", fmt == "wav")))
        except Exception:
            pass

    def _save_settings(self):
        try:
            data = {key: var.get() for key, (var, _fmt) in self.vars.items()}
            data.update({"settings_version": SETTINGS_VERSION,
                         "language": self.lang,
                         "auto_adjust": self.auto_adjust.get(),
                         "normalize": self.normalize.get(),
                         "balance": self.balance.get(),
                         "include_full": self.include_full.get(),
                         "merge": self.merge.get(),
                         "denoise_only": self.denoise_only.get(),
                         "output_dir": self.output_dir.get()})
            for fmt, var in self.format_vars.items():
                data[f"fmt_{fmt}"] = var.get()
            SETTINGS_PATH.write_text(json.dumps(data), encoding="utf-8")
        except Exception:
            pass

    def _on_close(self):
        self._stop_preview()
        self._save_settings()
        self.root.destroy()

def main():
    root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
    app = App(root)
    pending = getattr(app, "_pending_slider_values", {})
    for key, value in pending.items():
        if key in app.vars:
            app.vars[key][0].set(value)
            app._refresh_value(key)
    if not HAS_DND:
        app._log(app.t("no_dnd"))
    root.mainloop()

if __name__ == "__main__":
    main()
