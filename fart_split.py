
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
NPERSEG = 2048
HOP = 512
BAND_LO, BAND_HI = 200, 2500
TOTAL_LO, TOTAL_HI = 40, 8000

def _find_tool(name: str) -> str:
    exe = name + (".exe" if os.name == "nt" else "")
    candidates = []
    if getattr(sys, "_MEIPASS", None):
        candidates.append(Path(sys._MEIPASS) / exe)
    candidates.append(Path(sys.argv[0]).resolve().parent / exe)
    candidates.append(Path(__file__).resolve().parent / exe)
    candidates.append(Path(__file__).resolve().parent / "vendor" / exe)
    for c in candidates:
        if c.exists():
            return str(c)
    return shutil.which(name) or name

MESSAGES = {
    "ja": {
        "load_error": "ファイルを読み込めませんでした。対応していない形式か、"
                      "ファイルが破損している可能性があります。",
        "audio_load_error": "音声を読み込めませんでした。対応していない形式か、"
                            "ファイルが破損している可能性があります。",
        "not_found": "入力ファイルが見つかりません: {path}",
        "no_audio": "音声トラックが含まれていません。",
        "auto": "自動調整: 感度 {sens:+.0f}dB / ノイズ除去 {denoise:.1f} / "
                "区間外減衰 {outside:.0f}dB (SNR {snr}dB)",
        "auto_demuffle": "自動調整: こもり除去 {demuffle:.1f}",
        "summary": "長さ {dur:.1f}秒 / ノイズフロア {floor}dB / "
                   "検出区間 {count}件",
        "segment": "  #{i:02d} {a:6.2f}-{b:6.2f}秒 ({d:5.2f}秒) "
                   "ピーク {peak:.1f}dB",
        "ambient": "環境音 {ab} -> {aa}dB / 区間内 {sb} -> {sa}dB",
        "ambient_only": "環境音 {ab} -> {aa}dB",
        "saved": "保存: {name} ({formats})",
        "none": "なし",
        "output": "出力先: {outdir}",
        "loading": "読み込み中", "volume": "音量解析中",
        "detecting": "区間検出中", "denoising": "ノイズ除去中",
        "finishing": "解析仕上げ中", "analyzed": "解析完了",
        "saving": "保存中", "saved_done": "保存完了",
    },
    "en": {
        "load_error": "Could not load the file. The format may be "
                      "unsupported or the file may be corrupted.",
        "audio_load_error": "Could not load the audio. The format may be "
                            "unsupported or the file may be corrupted.",
        "not_found": "Input file not found: {path}",
        "no_audio": "The file contains no audio track.",
        "auto": "Auto adjust: sensitivity {sens:+.0f}dB / "
                "denoise {denoise:.1f} / outside attenuation "
                "{outside:.0f}dB (SNR {snr}dB)",
        "auto_demuffle": "Auto adjust: muffle reduction {demuffle:.1f}",
        "summary": "Duration {dur:.1f}s / noise floor {floor}dB / "
                   "segments {count}",
        "segment": "  #{i:02d} {a:6.2f}-{b:6.2f}s ({d:5.2f}s) "
                   "peak {peak:.1f}dB",
        "ambient": "Ambient {ab} -> {aa}dB / in-segment {sb} -> {sa}dB",
        "ambient_only": "Ambient {ab} -> {aa}dB",
        "saved": "Saved: {name} ({formats})",
        "none": "none",
        "output": "Output: {outdir}",
        "loading": "Loading", "volume": "Analyzing volume",
        "detecting": "Detecting segments", "denoising": "Removing noise",
        "finishing": "Finishing analysis", "analyzed": "Analysis complete",
        "saving": "Saving", "saved_done": "Save complete",
    },
    "ko": {
        "load_error": "파일을 불러오지 못했습니다. 지원하지 않는 형식이거나 "
                      "파일이 손상되었을 수 있습니다.",
        "audio_load_error": "오디오를 불러오지 못했습니다. 지원하지 않는 "
                            "형식이거나 파일이 손상되었을 수 있습니다.",
        "not_found": "입력 파일을 찾을 수 없습니다: {path}",
        "no_audio": "오디오 트랙이 포함되어 있지 않습니다.",
        "auto": "자동 조정: 감도 {sens:+.0f}dB / 노이즈 제거 {denoise:.1f} / "
                "구간 바깥 감쇠 {outside:.0f}dB (SNR {snr}dB)",
        "auto_demuffle": "자동 조정: 먹먹함 제거 {demuffle:.1f}",
        "summary": "길이 {dur:.1f}초 / 노이즈 플로어 {floor}dB / "
                   "감지 구간 {count}개",
        "segment": "  #{i:02d} {a:6.2f}-{b:6.2f}초 ({d:5.2f}초) "
                   "피크 {peak:.1f}dB",
        "ambient": "환경음 {ab} -> {aa}dB / 구간 안 {sb} -> {sa}dB",
        "ambient_only": "환경음 {ab} -> {aa}dB",
        "saved": "저장: {name} ({formats})",
        "none": "없음",
        "output": "출력 위치: {outdir}",
        "loading": "불러오는 중", "volume": "음량 분석 중",
        "detecting": "구간 감지 중", "denoising": "노이즈 제거 중",
        "finishing": "분석 마무리 중", "analyzed": "분석 완료",
        "saving": "저장 중", "saved_done": "저장 완료",
    },
}

def msg(lang, key, **kw):
    return MESSAGES.get(lang, MESSAGES["ja"])[key].format(**kw)

FFMPEG = _find_tool("ffmpeg")
FFPROBE = _find_tool("ffprobe")
MAX_DURATION_SEC = 2 * 60 * 60
FFMPEG_INPUT_ARGS = ["-nostdin", "-protocol_whitelist", "file"]
NO_WINDOW = ({"creationflags": 0x08000000} if os.name == "nt" else {})


def _safe_input_path(path) -> Path:
    resolved = Path(path).expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(str(path))
    return resolved


def _safe_stem(stem: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", stem).strip(" .")
    return (cleaned or "audio")[:80]

def probe(path: Path, lang="ja") -> dict:
    path = _safe_input_path(path)
    try:
        out = subprocess.check_output(
            [FFPROBE, "-v", "error", "-protocol_whitelist", "file",
             "-show_streams", "-show_format",
             "-of", "json", str(path)], text=True, encoding="utf-8",
             errors="replace", stdin=subprocess.DEVNULL,
             stderr=subprocess.DEVNULL, timeout=60, **NO_WINDOW)
    except (subprocess.CalledProcessError, OSError,
            UnicodeDecodeError, subprocess.TimeoutExpired):
        raise ValueError(msg(lang, "load_error")) from None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        raise ValueError(msg(lang, "load_error")) from None

def decode_audio(path: Path, lang="ja") -> np.ndarray:
    path = _safe_input_path(path)
    try:
        raw = subprocess.check_output(
            [FFMPEG, "-v", "error"] + FFMPEG_INPUT_ARGS
            + ["-i", str(path), "-t", str(MAX_DURATION_SEC),
               "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=1800, **NO_WINDOW)
    except (subprocess.CalledProcessError, OSError,
            UnicodeDecodeError, subprocess.TimeoutExpired):
        raise ValueError(msg(lang, "audio_load_error")) from None
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if len(x) % 2:
        x = x[:-1]
    return x.reshape(-1, 2).T.copy()

def write_wav(path: Path, x: np.ndarray) -> None:
    pcm = (np.clip(x, -1.0, 1.0).T * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(x.shape[0])
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)

AUDIO_FORMATS = {
    "wav": None,
    "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"],
    "flac": ["-c:a", "flac"],
    "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
    "m4a": ["-c:a", "aac", "-b:a", "192k"],
}
VIDEO_FORMATS = {
    "mp4": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"],
    "mkv": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"],
    "mov": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"],
    "webm": ["-c:v", "libvpx-vp9", "-b:v", "2M", "-deadline", "realtime",
             "-cpu-used", "4", "-c:a", "libopus", "-b:a", "128k"],
}

def write_audio(path: Path, x: np.ndarray, fmt: str) -> None:
    if fmt == "wav":
        write_wav(path, x)
        return
    pcm = np.clip(x, -1.0, 1.0).T.astype(np.float32).tobytes()
    out_format = {"mp3": "mp3", "flac": "flac", "ogg": "ogg",
                  "m4a": "ipod"}[fmt]
    subprocess.run(
        [FFMPEG, "-v", "error", "-nostdin", "-y", "-f", "f32le",
         "-ar", str(SR), "-ac", str(x.shape[0]), "-i", "-"]
        + AUDIO_FORMATS[fmt]
        + ["-f", out_format, str(Path(path).resolve())],
        input=pcm, check=True, stderr=subprocess.DEVNULL, timeout=1800, **NO_WINDOW)

def apply_fades(audio: np.ndarray, fade_in: float,
                fade_out: float) -> np.ndarray:
    n = audio.shape[1]
    if n == 0:
        return audio
    fi = min(int(fade_in * SR), n // 2)
    fo = min(int(fade_out * SR), n // 2)
    if fi > 0:
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi))
        audio[:, :fi] *= ramp
    if fo > 0:
        ramp = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))
        audio[:, -fo:] *= ramp
    return audio

_WINDOW = np.hanning(NPERSEG).astype(np.float64)

def stft_np(x: np.ndarray):
    pad = NPERSEG // 2
    xp = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    n_frames = 1 + max(0, (len(xp) - NPERSEG) // HOP)
    idx = (np.arange(NPERSEG)[None, :]
           + HOP * np.arange(n_frames)[:, None])
    frames = xp[idx] * _WINDOW
    Z = np.fft.rfft(frames, axis=1).T / np.sqrt((_WINDOW ** 2).sum())
    f = np.fft.rfftfreq(NPERSEG, 1.0 / SR)
    t = np.arange(n_frames) * HOP / SR
    return f, t, Z

def istft_np(Z: np.ndarray, length: int) -> np.ndarray:
    frames = (np.fft.irfft(Z.T, n=NPERSEG, axis=1)
              * np.sqrt((_WINDOW ** 2).sum()) * _WINDOW)
    pad = NPERSEG // 2
    total = pad * 2 + length
    y = np.zeros(total + NPERSEG)
    norm = np.zeros(total + NPERSEG)
    win_sq = _WINDOW ** 2
    idx = (np.arange(NPERSEG)[None, :]
           + HOP * np.arange(frames.shape[0])[:, None])
    np.add.at(y, idx, frames)
    np.add.at(norm, idx, np.broadcast_to(win_sq, frames.shape))
    norm[norm < 1e-10] = 1.0
    y /= norm
    return y[pad:pad + length]

def median_filter5(x: np.ndarray) -> np.ndarray:
    xp = np.pad(x, 2, mode="edge")
    windows = np.lib.stride_tricks.sliding_window_view(xp, 5)
    return np.median(windows, axis=1)

def box_blur(a: np.ndarray, size=(3, 5)) -> np.ndarray:
    out = a
    for axis, k in enumerate(size):
        pad = k // 2
        padded = np.pad(out, [(pad, pad) if i == axis else (0, 0)
                               for i in range(out.ndim)], mode="edge")
        csum = np.cumsum(padded, axis=axis)
        csum = np.pad(csum, [(1, 0) if i == axis else (0, 0)
                              for i in range(out.ndim)])
        hi = [slice(None)] * out.ndim
        lo = [slice(None)] * out.ndim
        hi[axis] = slice(k, k + out.shape[axis])
        lo[axis] = slice(0, out.shape[axis])
        out = (csum[tuple(hi)] - csum[tuple(lo)]) / k
    return out

def frame_features(mono: np.ndarray):
    f, t, Z = stft_np(mono)
    power = np.abs(Z) ** 2
    band = power[(f >= BAND_LO) & (f < BAND_HI)].sum(axis=0)
    total = power[(f >= TOTAL_LO) & (f < TOTAL_HI)].sum(axis=0)
    band_db = 10 * np.log10(band + 1e-20)
    ratio = band / (total + 1e-20)
    band_db_s = median_filter5(band_db)
    ratio_s = median_filter5(ratio)
    return t, band_db_s, ratio_s

def detect(t, band_db, ratio, sensitivity=0.0, merge_gap=0.45,
           min_duration=0.15):
    floor = float(np.percentile(band_db, 2))
    start_thr = floor + 15 - sensitivity
    cont_thr = floor + 9 - sensitivity
    peak_thr = floor + 38 - sensitivity

    active = np.zeros(len(t), dtype=bool)
    on = False
    for i in range(len(t)):
        if not on:
            if band_db[i] >= start_thr and ratio[i] > 0.30:
                on = True
        else:
            if band_db[i] < cont_thr or ratio[i] <= 0.22:
                on = False
        active[i] = on

    segs = []
    i = 0
    frame_dt = HOP / SR
    while i < len(t):
        if active[i]:
            j = i
            while j + 1 < len(t) and active[j + 1]:
                j += 1
            segs.append([t[i] - frame_dt / 2, t[j] + frame_dt / 2,
                         float(band_db[i:j + 1].max())])
            i = j + 1
        else:
            i += 1

    cores = [s for s in segs
             if s[1] - s[0] >= min_duration and s[2] >= peak_thr]
    merged = []
    for s in cores:
        if merged and s[0] - merged[-1][1] <= merge_gap:
            merged[-1][1] = s[1]
            merged[-1][2] = max(merged[-1][2], s[2])
        else:
            merged.append(list(s))
    kept = merged
    info = {"noise_floor_band_db": round(floor, 1),
            "start_threshold_db": round(start_thr, 1),
            "peak_threshold_db": round(peak_thr, 1),
            "raw_segments": len(segs), "merged_segments": len(merged)}
    return kept, info

def denoise(stereo: np.ndarray, segments, duration: float,
            strength: float = 1.0, progress=None) -> np.ndarray:
    out = np.zeros_like(stereo)
    for ch in range(stereo.shape[0]):
        f, t, Z = stft_np(stereo[ch])
        mag = np.abs(Z)

        noise_mask = np.ones(len(t), dtype=bool)
        for a, b, _ in segments:
            noise_mask &= ~((t >= a - 0.35) & (t <= b + 0.35))
        if noise_mask.sum() < 30:
            energy = (mag ** 2).sum(axis=0)
            k = max(10, int(0.02 * len(t)))
            noise_mask = np.zeros(len(t), dtype=bool)
            noise_mask[np.argsort(energy)[:k]] = True

        noise_mag = np.median(mag[:, noise_mask], axis=1, keepdims=True)
        floor_gain = 0.07
        gain = np.sqrt(np.clip(
            1.0 - strength * (noise_mag / (mag + 1e-12)) ** 2,
            floor_gain ** 2, 1.0))
        gain[f < 35, :] *= 0.1
        gain = box_blur(gain, size=(3, 5))
        gain = np.clip(gain, floor_gain, 1.0)

        n = stereo.shape[1]
        out[ch] = istft_np(Z * gain, n)
        if progress:
            progress((ch + 1) / stereo.shape[0])
    return out

def attenuate_outside(x: np.ndarray, segments, pad: float,
                      attenuation_db: float) -> np.ndarray:
    if attenuation_db <= 0 or not segments:
        return x
    n = x.shape[1]
    target = np.full(n, 10 ** (-attenuation_db / 20.0))
    for a, b, *_ in segments:
        lo = max(0, int((a - pad) * SR))
        hi = min(n, int((b + pad) * SR))
        target[lo:hi] = 1.0
    ramp = int(0.15 * SR)
    env = target
    for _ in range(2):
        padded = np.pad(env, ramp, mode="edge")
        csum = np.concatenate([[0.0], np.cumsum(padded)])
        env = (csum[2 * ramp + 1:] - csum[:-(2 * ramp + 1)]) / (2 * ramp + 1)
    env = env[:n]
    return x * env

def rms_db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12))

def region_mask(n: int, segments, pad: float, inside: bool) -> np.ndarray:
    mask = np.zeros(n, dtype=bool)
    for a, b, *_ in segments:
        lo = max(0, int((a - pad) * SR))
        hi = min(n, int((b + pad) * SR))
        mask[lo:hi] = True
    return mask if inside else ~mask


def auto_adjust(band_db: np.ndarray) -> dict:
    floor = float(np.percentile(band_db, 2))
    peak = float(np.percentile(band_db, 99.5))
    snr = peak - floor
    if snr >= 55:
        sensitivity = -2.0
    elif snr >= 45:
        sensitivity = -1.0
    elif snr >= 35:
        sensitivity = 0.0
    elif snr >= 28:
        sensitivity = 4.0
    else:
        sensitivity = 8.0
    if floor > -31:
        denoise_strength = 1.4
    elif floor > -46:
        denoise_strength = 1.2
    else:
        denoise_strength = 1.0
    outside_attenuation_db = 10.0 if snr >= 30 else 6.0
    return {"sensitivity": sensitivity,
            "denoise_strength": denoise_strength,
            "outside_attenuation_db": outside_attenuation_db,
            "noise_floor_band_db": round(floor, 1),
            "peak_band_db": round(peak, 1),
            "snr_db": round(snr, 1)}

def auto_demuffle(cleaned: np.ndarray, segments) -> float:
    if not segments or cleaned.shape[1] == 0:
        return 1.0
    mono = cleaned.mean(axis=0)
    mask = np.zeros(len(mono), dtype=bool)
    for a, b, _pk in segments:
        mask[int(a * SR):int(b * SR)] = True
    seg = mono[mask]
    if len(seg) < SR // 10:
        return 1.0
    freqs = np.fft.rfftfreq(len(seg), 1 / SR)
    power = np.abs(np.fft.rfft(seg)) ** 2
    mud = power[(freqs >= 250) & (freqs < 500)].sum()
    presence = power[(freqs >= 2000) & (freqs < 6000)].sum()
    if mud <= 0:
        return 0.0
    ratio_db = 10 * np.log10(max(presence, 1e-20) / mud)
    return float(np.clip((-ratio_db - 2) / 10, 0.0, 2.0))


def analyze_file(input_path, pad=0.25, merge_gap=0.45, min_duration=0.15,
                 sensitivity=0.0, denoise_strength=1.0,
                 outside_attenuation_db=10.0, no_denoise=False,
                 auto_adjust_enabled=False, log=print,
                 progress=None, lang="ja") -> dict:
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(msg(lang, "not_found", path=input_path))

    info = probe(input_path, lang=lang)
    streams = info.get("streams", [])
    has_video = any(s.get("codec_type") == "video" for s in streams)
    if not any(s.get("codec_type") == "audio" for s in streams):
        raise ValueError(msg(lang, "no_audio"))
    duration = float(info["format"]["duration"])
    if not (0 < duration <= MAX_DURATION_SEC):
        raise ValueError(msg(lang, "load_error"))

    if progress:
        progress(0.05, msg(lang, "loading"))
    stereo = decode_audio(input_path, lang=lang)
    if progress:
        progress(0.20, msg(lang, "volume"))
    mono = stereo.mean(axis=0)
    t, band_db, ratio = frame_features(mono)
    if progress:
        progress(0.35, msg(lang, "detecting"))

    auto_info = None
    if auto_adjust_enabled:
        auto_info = auto_adjust(band_db)
        sensitivity = auto_info["sensitivity"]
        denoise_strength = auto_info["denoise_strength"]
        outside_attenuation_db = auto_info["outside_attenuation_db"]
        log(msg(lang, "auto", sens=sensitivity,
                denoise=denoise_strength,
                outside=outside_attenuation_db, snr=auto_info["snr_db"]))

    segments, det_info = detect(t, band_db, ratio,
                                sensitivity=sensitivity,
                                merge_gap=merge_gap,
                                min_duration=min_duration)
    retry = 0
    while not segments and retry < 3:
        retry += 1
        segments, det_info = detect(
            t, band_db, ratio,
            sensitivity=sensitivity + 6 * retry,
            merge_gap=merge_gap, min_duration=min_duration)
    if retry:
        det_info["auto_sensitivity_bonus_db"] = 6 * retry

    log(msg(lang, "summary", dur=duration,
            floor=det_info["noise_floor_band_db"], count=len(segments)))
    for i, (a, b, peak) in enumerate(segments, 1):
        log(msg(lang, "segment", i=i, a=a, b=b, d=b - a, peak=peak))

    if progress:
        progress(0.45, msg(lang, "denoising"))
    if no_denoise:
        cleaned = stereo.copy()
    else:
        cleaned = denoise(
            stereo, segments, duration, strength=denoise_strength,
            progress=(lambda f: progress(0.45 + 0.40 * f, msg(lang, "denoising")))
            if progress else None)
        cleaned = attenuate_outside(cleaned, segments, pad,
                                    outside_attenuation_db)
    peak = np.abs(cleaned).max() if cleaned.size else 0.0
    gain_note = None
    if peak > 0.89:
        cleaned *= 0.89 / peak
        gain_note = (f"ピークが上限を超えたため全体を"
                     f"{20 * np.log10(0.89 / peak):.1f}dB下げました")

    n = stereo.shape[1]
    out_mask = region_mask(n, segments, 0.35, inside=False)
    in_mask = region_mask(n, segments, 0.0, inside=True)
    measure = {}
    if out_mask.sum() > SR // 2:
        measure["ambient_before_db"] = round(rms_db(stereo[:, out_mask]), 1)
        measure["ambient_after_db"] = round(rms_db(cleaned[:, out_mask]), 1)
    if in_mask.sum() > SR // 2:
        measure["segment_before_db"] = round(rms_db(stereo[:, in_mask]), 1)
        measure["segment_after_db"] = round(rms_db(cleaned[:, in_mask]), 1)
    if progress:
        progress(0.95, msg(lang, "finishing"))
    if "ambient_before_db" in measure:
        if "segment_before_db" in measure:
            log(msg(lang, "ambient", ab=measure["ambient_before_db"],
                    aa=measure["ambient_after_db"],
                    sb=measure["segment_before_db"],
                    sa=measure["segment_after_db"]))
        else:
            log(msg(lang, "ambient_only",
                    ab=measure["ambient_before_db"],
                    aa=measure["ambient_after_db"]))

    if auto_info is not None:
        auto_info["demuffle"] = round(auto_demuffle(cleaned, segments), 2)
        log(msg(lang, "auto_demuffle", demuffle=auto_info["demuffle"]))
    if progress:
        progress(1.0, msg(lang, "analyzed"))
    return {"input_path": input_path, "duration": duration,
            "has_video": has_video, "segments": segments,
            "cleaned": cleaned.astype(np.float32),
            "detection": det_info, "measure": measure,
            "gain_note": gain_note, "auto_adjust": auto_info,
            "params": {"pad": pad, "merge_gap": merge_gap,
                       "min_duration": min_duration,
                       "sensitivity": sensitivity,
                       "denoise_strength": denoise_strength,
                       "outside_attenuation_db": outside_attenuation_db,
                       "auto_adjust": auto_adjust_enabled}}

def waveform_peaks(audio: np.ndarray, points: int = 220) -> list:
    if audio.shape[1] == 0:
        return [0.0] * points
    mono = np.abs(audio).max(axis=0)
    chunks = np.array_split(mono, points)
    peaks = [float(c.max()) if len(c) else 0.0 for c in chunks]
    top = max(peaks) or 1.0
    return [float((p / top) ** 0.4) for p in peaks]

def segment_audio(analysis: dict, index: int, pad: float = None):
    a, b, _pk = analysis["segments"][index]
    if pad is None:
        pad = analysis["params"]["pad"]
    ca = max(0.0, a - pad)
    cb = min(analysis["duration"], b + pad)
    audio = analysis["cleaned"][:, int(ca * SR):int(cb * SR)].copy()
    return audio, ca, cb

def balance_stereo(audio: np.ndarray,
                   core_slice: slice = None) -> np.ndarray:
    if audio.shape[0] != 2 or audio.shape[1] == 0:
        return audio
    mono = audio.mean(axis=0, keepdims=True)
    mixed = np.repeat(mono, 2, axis=0)
    peak = float(np.abs(mixed).max())
    if peak > 0.89:
        mixed = mixed * (0.89 / peak)
    return mixed


def demuffle_audio(audio: np.ndarray, amount: float = 1.0) -> np.ndarray:
    if amount <= 0 or audio.shape[1] == 0:
        return audio
    amount = float(np.clip(amount, 0.0, 2.0))
    out = np.zeros_like(audio)
    for ch in range(audio.shape[0]):
        f, _t, Z = stft_np(audio[ch])
        lf = np.log2(np.maximum(f, 1.0))
        gain = np.ones(len(f))
        gain *= 10 ** (-5 * amount / 20
                       * np.exp(-((lf - np.log2(350)) ** 2) / 0.7))
        gain *= 10 ** (7 * amount / 20
                       * np.exp(-((lf - np.log2(3000)) ** 2) / 1.0))
        gain *= 10 ** (6 * amount / 20
                       * (1 / (1 + (6000 / np.maximum(f, 1.0)) ** 2)))
        gain *= 1 / (1 + (45 / np.maximum(f, 1.0)) ** 4) ** 0.5
        out[ch] = istft_np(Z * gain[:, None], audio.shape[1])
    peak = float(np.abs(out).max()) if out.size else 0.0
    if peak > 0.89:
        out = out * (0.89 / peak)
    return out


def normalize_gain_db(audio: np.ndarray, core_slice: slice,
                      target_rms_db: float = -18.0) -> float:
    core = audio[:, core_slice]
    if core.size == 0:
        return 0.0
    current = rms_db(core)
    gain = float(np.clip(target_rms_db - current, -12.0, 18.0))
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    if peak > 0:
        max_gain = 20 * np.log10(0.89 / peak)
        gain = min(gain, max_gain)
    return gain

def _export_one(analysis, outdir, name, audio, ca, cb, formats):
    input_path = analysis["input_path"]
    saved = []
    for fmt in formats:
        target = (outdir / f"{name}.{fmt}").resolve()
        if target == _safe_input_path(input_path):
            continue
        if fmt in AUDIO_FORMATS:
            write_audio(target, audio, fmt)
            saved.append(fmt)
        elif fmt in VIDEO_FORMATS:
            if not analysis["has_video"]:
                continue
            tmp_wav = outdir / f".{name}.tmp.wav"
            write_wav(tmp_wav, audio)
            try:
                subprocess.run(
                    [FFMPEG, "-v", "error"] + FFMPEG_INPUT_ARGS
                    + ["-y", "-ss", f"{ca:.3f}", "-to", f"{cb:.3f}",
                       "-i", str(_safe_input_path(input_path)),
                       "-i", str(tmp_wav.resolve()),
                       "-map", "0:v:0", "-map", "1:a:0"]
                    + VIDEO_FORMATS[fmt]
                    + ["-shortest", str(target)],
                    check=True, stdin=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=1800, **NO_WINDOW)
            finally:
                tmp_wav.unlink(missing_ok=True)
            saved.append(fmt)
    return saved


def _full_audio(analysis, normalize, balance, demuffle,
                normalize_target_db=-18.0):
    cleaned = analysis["cleaned"]
    full = balance_stereo(cleaned.copy()) if balance else cleaned.copy()
    full = demuffle_audio(full, demuffle)
    if normalize and analysis["segments"]:
        mask = region_mask(full.shape[1], analysis["segments"],
                           0.0, inside=True)
        if mask.sum() > SR // 10:
            gain = float(np.clip(
                normalize_target_db - rms_db(full[:, mask]),
                -12.0, 18.0))
            peak = float(np.abs(full).max()) or 1.0
            gain = min(gain, 20 * np.log10(0.89 / peak))
            full = full * (10 ** (gain / 20.0))
    return full


def export_full(analysis: dict, outdir=None, formats=("wav",),
                normalize=False, balance=False,
                normalize_target_db=-18.0, demuffle=0.0, log=print,
                progress=None, lang="ja") -> None:
    input_path = analysis["input_path"]
    outdir = (Path(outdir) if outdir
              else input_path.parent / (input_path.stem + "_farts"))
    outdir.mkdir(parents=True, exist_ok=True)
    if progress:
        progress(0.0, msg(lang, "saving"))
    full = _full_audio(analysis, normalize, balance, demuffle,
                       normalize_target_db)
    name = f"fart_{_safe_stem(input_path.stem)}_full"
    saved = _export_one(analysis, outdir, name, full, 0.0,
                        analysis["duration"], formats)
    log(msg(lang, "saved", name=name,
            formats=", ".join(saved) if saved else msg(lang, "none")))
    if progress:
        progress(1.0, msg(lang, "saved_done"))
    log(msg(lang, "output", outdir=outdir))


def export_segments(analysis: dict, indices, outdir=None,
                    formats=("wav",), normalize=False, balance=False,
                    normalize_target_db=-18.0, include_full=True,
                    fade_in=0.05, fade_out=0.30, demuffle=0.0, log=print,
                    progress=None, lang="ja") -> None:
    input_path = analysis["input_path"]
    duration = analysis["duration"]
    outdir = (Path(outdir) if outdir
              else input_path.parent / (input_path.stem + "_farts"))
    outdir.mkdir(parents=True, exist_ok=True)
    stem = _safe_stem(input_path.stem)

    if include_full:
        full = _full_audio(analysis, normalize, balance, demuffle,
                           normalize_target_db)
        full_name = f"fart_{stem}_full"
        saved_full = _export_one(analysis, outdir, full_name, full,
                                 0.0, duration, formats)
        log(msg(lang, "saved", name=full_name,
                formats=", ".join(saved_full)
                if saved_full else msg(lang, "none")))

    indices = list(indices)
    for pos, index in enumerate(indices):
        if progress:
            progress(pos / max(1, len(indices)), msg(lang, "saving"))
        a, b, pk = analysis["segments"][index]
        i = index + 1
        audio, ca, cb = segment_audio(analysis, index)
        gain_db = 0.0
        if balance:
            core = slice(int((a - ca) * SR), int((b - ca) * SR))
            audio = balance_stereo(audio, core)
        audio = demuffle_audio(audio, demuffle)
        if normalize:
            core = slice(int((a - ca) * SR), int((b - ca) * SR))
            gain_db = normalize_gain_db(audio, core, normalize_target_db)
            audio = audio * (10 ** (gain_db / 20.0))
        audio = apply_fades(audio, fade_in, fade_out)
        name = f"fart_{stem}_{i:03d}"
        saved = _export_one(analysis, outdir, name, audio, ca, cb,
                            formats)
        log(msg(lang, "saved", name=name,
                formats=", ".join(saved) if saved else msg(lang, "none")))

    if progress:
        progress(1.0, msg(lang, "saved_done"))
    log(msg(lang, "output", outdir=outdir))

def _processed_segment(analysis, index, normalize, target_db,
                       fade_in, fade_out, balance=False, demuffle=0.0):
    a, b, _pk = analysis["segments"][index]
    audio, ca, cb = segment_audio(analysis, index)
    if balance:
        core = slice(int((a - ca) * SR), int((b - ca) * SR))
        audio = balance_stereo(audio, core)
    audio = demuffle_audio(audio, demuffle)
    if normalize:
        core = slice(int((a - ca) * SR), int((b - ca) * SR))
        gain = normalize_gain_db(audio, core, target_db)
        audio = audio * (10 ** (gain / 20.0))
    return apply_fades(audio, fade_in, fade_out), ca, cb

def export_merged(items, outdir, formats=("wav",), normalize=False,
                  normalize_target_db=-18.0, balance=False,
                  fade_in=0.05,
                  fade_out=0.30, demuffle=0.0, log=print, progress=None,
                  lang="ja") -> None:
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    audios = []
    video_parts = []
    total = max(1, sum(len(idx) for _a, idx in items))
    done = 0
    for analysis, indices in items:
        for index in indices:
            if progress:
                progress(done / total * 0.8, msg(lang, "saving"))
            audio, ca, cb = _processed_segment(
                analysis, index, normalize, normalize_target_db,
                fade_in, fade_out, balance, demuffle=demuffle)
            audios.append(audio)
            if analysis["has_video"]:
                video_parts.append((analysis["input_path"], ca, cb, audio))
            a, b, pk = analysis["segments"][index]
            done += 1
    merged = np.concatenate(audios, axis=1) if audios else np.zeros((2, 0))
    name = "fart_merged"
    saved = []
    for fmt in formats:
        if fmt in AUDIO_FORMATS:
            write_audio(outdir / f"{name}.{fmt}", merged, fmt)
            saved.append(fmt)
        elif fmt in VIDEO_FORMATS and video_parts:
            _export_merged_video(video_parts, outdir / f"{name}.{fmt}", fmt)
            saved.append(fmt)
    log(msg(lang, "saved", name=name,
            formats=", ".join(saved) if saved else msg(lang, "none")))
    if progress:
        progress(1.0, msg(lang, "saved_done"))
    log(msg(lang, "output", outdir=outdir))

def _export_merged_video(parts, out_path, fmt):
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        list_file = tmp / "list.txt"
        lines = []
        for i, (input_path, ca, cb, audio) in enumerate(parts):
            wav = tmp / f"part{i}.wav"
            write_wav(wav, audio)
            part = tmp / f"part{i}.mp4"
            subprocess.run(
                [FFMPEG, "-v", "error"] + FFMPEG_INPUT_ARGS
                + ["-y", "-ss", f"{ca:.3f}", "-to", f"{cb:.3f}",
                   "-i", str(_safe_input_path(input_path)),
                   "-i", str(wav.resolve()),
                 "-map", "0:v:0", "-map", "1:a:0",
                 "-vf", "scale=1280:720:force_original_aspect_ratio="
                        "decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
                        "fps=30,setsar=1"]
                + VIDEO_FORMATS["mp4"] + ["-shortest", str(part)],
                check=True, stdin=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, timeout=1800, **NO_WINDOW)
            lines.append("file '"
                         + str(part).replace("'", "'\\''") + "'")
        list_file.write_text("\n".join(lines), encoding="utf-8")
        subprocess.run(
            [FFMPEG, "-v", "error", "-nostdin", "-y",
             "-protocol_whitelist", "file", "-f", "concat",
             "-safe", "0", "-i", str(list_file.resolve())]
            + VIDEO_FORMATS[fmt] + [str(Path(out_path).resolve())],
            check=True, stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=1800, **NO_WINDOW)

def process_file(input_path, outdir=None, pad=0.25, merge_gap=0.45,
                 min_duration=0.15, sensitivity=0.0, denoise_strength=1.0,
                 outside_attenuation_db=10.0, no_denoise=False,
                 audio_only=False, auto_adjust_enabled=False,
                 normalize=False, formats=None, fade_in=0.05,
                 fade_out=0.30, denoise_only=False, balance=False,
                 demuffle=0.0, log=print, lang="ja") -> dict:
    analysis = analyze_file(
        input_path, pad=pad, merge_gap=merge_gap,
        min_duration=min_duration, sensitivity=sensitivity,
        denoise_strength=denoise_strength,
        outside_attenuation_db=outside_attenuation_db,
        no_denoise=no_denoise, auto_adjust_enabled=auto_adjust_enabled,
        log=log, lang=lang)
    if formats is None:
        formats = ("wav",) if audio_only else ("wav", "mp4")
    if denoise_only:
        return export_full(analysis, outdir=outdir, formats=formats,
                           normalize=normalize, balance=balance,
                           demuffle=demuffle, log=log, lang=lang)
    return export_segments(analysis, range(len(analysis["segments"])),
                           outdir=outdir, formats=formats,
                           normalize=normalize, balance=balance,
                           fade_in=fade_in, fade_out=fade_out,
                           demuffle=demuffle, log=log, lang=lang)

def main() -> int:
    ap = argparse.ArgumentParser(
        description="屁動画・音声のノイズ除去と自動分割")
    ap.add_argument("input", type=Path, nargs="+",
                    help="入力ファイル（複数指定可。ffmpeg対応形式全般）")
    ap.add_argument("-o", "--outdir", type=Path, default=None,
                    help="出力先（複数ファイル時は各ファイルの隣）")
    ap.add_argument("--pad", type=float, default=0.25, help="前後の余白(秒)")
    ap.add_argument("--merge-gap", type=float, default=0.45,
                    help="この秒数以内の間隔は同じ区間にまとめる")
    ap.add_argument("--min-duration", type=float, default=0.15)
    ap.add_argument("--sensitivity", type=float, default=0.0,
                    help="+で小さい音も拾う / -で誤検出を減らす (dB)")
    ap.add_argument("--denoise-strength", type=float, default=1.0)
    ap.add_argument("--outside-attenuation-db", type=float, default=10.0,
                    help="区間の外側を下げる量。0で無効")
    ap.add_argument("--auto-adjust", action="store_true",
                    help="ファイルごとに音量を解析して調整を自動設定する")
    ap.add_argument("--normalize", action="store_true",
                    help="出力音量を統一する（区間RMS -18dB目安）")
    ap.add_argument("--no-denoise", action="store_true")
    ap.add_argument("--denoise-only", action="store_true",
                    help="分割せず、全体のノイズ除去済みファイルだけを"
                         "保存する")
    ap.add_argument("--balance", action="store_true",
                    help="左右から同じ音が聞こえるようにする")
    ap.add_argument("--demuffle", type=float, default=0.0,
                    help="こもり除去の強さ (0-2.0、0で無効)")
    ap.add_argument("--audio-only", action="store_true",
                    help="動画形式を出さず音声形式だけ出す")
    ap.add_argument("--formats", default="wav",
                    help="保存形式をカンマ区切りで指定 "
                         "(wav,mp3,flac,ogg,m4a,mp4,mkv,mov,webm)")
    ap.add_argument("--fade-in", type=float, default=0.05,
                    help="フェードイン(秒)")
    ap.add_argument("--fade-out", type=float, default=0.30,
                    help="フェードアウト(秒)")
    ap.add_argument("--lang", choices=["ja", "en", "ko"], default="ja",
                    help="表示言語 / display language")
    args = ap.parse_args()
    status = 0
    for path in args.input:
        try:
            process_file(path,
                         outdir=args.outdir if len(args.input) == 1 else None,
                         pad=args.pad, merge_gap=args.merge_gap,
                         min_duration=args.min_duration,
                         sensitivity=args.sensitivity,
                         denoise_strength=args.denoise_strength,
                         outside_attenuation_db=args.outside_attenuation_db,
                         no_denoise=args.no_denoise,
                         audio_only=args.audio_only,
                         auto_adjust_enabled=args.auto_adjust,
                         normalize=args.normalize,
                         formats=tuple(f.strip().lower() for f in
                                       args.formats.split(",") if f.strip()),
                         fade_in=args.fade_in, fade_out=args.fade_out,
                         denoise_only=args.denoise_only,
                         balance=args.balance, demuffle=args.demuffle,
                         lang=args.lang)
        except (FileNotFoundError, ValueError) as e:
            print(e, file=sys.stderr)
            status = 1
    return status

if __name__ == "__main__":
    sys.exit(main())
