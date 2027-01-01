"""Canonical Cosmic Conflict & Sunday Pay pronunciation, homograph, and studio EQ core."""

from __future__ import annotations

import math
import re
import numpy as np
from scipy import signal


def expand_text_guards(text: str) -> str:
    """Normalize UTF-8 punctuation and expand abbreviations BEFORE sentence splitting."""
    s = (text
         .replace("\u2014", ", ")
         .replace("\u2013", ", ")
         .replace("\u2019", "'")
         .replace("\u2018", "'")
         .replace("\u201c", '"')
         .replace("\u201d", '"'))
    s = re.sub(r"\bDr\.\s+", "Doctor ", s)
    return s


def prepare_kokoro_text(text: str) -> str:
    """Expand compounds, acronyms, and UK spellings before espeak-ng phonemization."""
    s = expand_text_guards(text)
    s = (s.replace("0600", "oh six hundred")
          .replace("USV Aegis-4", "U S V Aegis Four")
          .replace("Aegis-4", "Aegis Four")
          .replace("Ilex-7", "Ilex Seven")
          .replace("Vespera-9", "Vespera Nine")
          .replace("33 Ceti", "Thirty-Three Ceti")
          .replace("jump-coordinates", "jump coordinates")
          .replace("flight-pads", "flight pads")
          .replace("carrier-wave", "carrier wave")
          .replace("voice-print", "voice print")
          .replace("tight-beam", "tight beam")
          .replace("dark-space", "dark space")
          .replace("outer-rim", "outer rim")
          .replace("kill-box", "kill box")
          .replace("blight-resistant", "blight resistant")
          .replace("Bore-Mech", "Bore Mek")
          .replace("Xylo-Mire", "Xylo Mire")
          .replace("Cryo-Vex", "Cryo Vex")
          .replace("Cryo-Carrier", "Cryo Carrier")
          .replace("Bio-Titan", "Bio Titan"))
    s = re.sub(r"\bUESS\b", "U E S S", s)
    s = re.sub(r"\bUSV\b", "U S V", s)
    s = re.sub(r"\bEMP\b", "E M P", s)
    s = re.sub(r"\btonnes\b", "tons", s, flags=re.IGNORECASE)
    s = re.sub(r"\btonne\b", "ton", s, flags=re.IGNORECASE)
    return s


def kokoro_phonemes(tokenizer, text: str, *, lark: bool = False, british: bool = False) -> str:
    """Convert English dialogue to verified Kokoro v1.0 IPA tokens with Miriam Bible fixes."""
    spoken = prepare_kokoro_text(text)
    use_gb = bool(lark or british)
    if spoken.strip() in ("Spotless.", "Spotless"):
        return "spˈɒtlɪs" if use_gb else "spˈɑːtlɪs"

    phones = tokenizer.phonemize(spoken, lang="en-gb" if use_gb else "en-us")

    # Universal proper-noun, tech, and homograph IPA fixes
    kharon_ipa = "kˈɑːɹɒn" if use_gb else "kˈɑːɹɑːn"
    for bad_kh in ("kˈɑːɹɹən", "kˈɑːɹən", "kˈɛɹən", "kˈæɹən", "kˈaːɹən"):
        phones = phones.replace(bad_kh, kharon_ipa)

    phones = (phones
              .replace("θalˈasəɹ", "θəlˈæsə,")
              .replace("θalˈasə", "θəlˈæsə")
              .replace("θælˈæsə", "θəlˈæsə")
              .replace("ɑː wˈɒɹənti", "ˈaʊə wˈɒɹənti")
              .replace("ˌaʊə wˈɒɹənti", "ˈaʊə wˈɒɹənti")
              .replace("dˈəʊsɪz", "dˈoʊsɪz")
              .replace("ɐbˈɔːd", "əbˈɔːd")
              .replace("ɹˈiːdz əbˈɔːd", "ɹˈiːɪdz əbˈɔːd")
              .replace("ˈastɹə, tʃˈeɪndʒ ðat", "ˈæstɹə; tʃˈeɪndʒ, ðat")
              .replace("ˈæstɹə, tʃˈeɪndʒ ðæt", "ˈæstɹə; tʃˈeɪndʒ, ðæt")
              .replace("hˈaɪdɹə.", "hˈaɪdɹɐ")
              .replace("ˈæftɚ ðə ɡɹˈæfts", "ˈæftɚ ðə ɡɹˈæftz")
              .replace("mˈɑːɹkt pˈæd", "mˈɑːɹkt, pˈæd")
              .replace("mˈɑːkt pˈad", "mˈɑːkt, pˈad")
              .replace("sˈuːt bˈiːkən", "sˈuːt, bˈiːkən")
              .replace("lˈɪft bᵻtwˌiːn stˈeɪnz.", "lˈɪft bɪtwˈiːn stˈeɪnz")
              .replace("lˈɪft bɪtwˌiːn stˈeɪnz.", "lˈɪft bɪtwˈiːn stˈeɪnz")
              .replace("lˈɪft bᵻtwˌiːn stˈeɪnz", "lˈɪft bɪtwˈiːn stˈeɪnz")
              .replace("lˈɪft bɪtwˌiːn stˈeɪnz", "lˈɪft bɪtwˈiːn stˈeɪnz")
              .replace("dˌaʊn ɪnðə tɹˈɔf.", "dˌaʊn ɪnðə tɹˈɔːf")
              .replace("dˌaʊn ɪnðə tɹˈɔf", "dˌaʊn ɪnðə tɹˈɔːf")
              .replace("ænd ðə tˈoʊ fˈiː?", "ænd ðə tˈoʊ, fˈiː?")
              .replace("ɪɡniz", "ˈɪɡnɪs")
              .replace("ˈɪɡnɪz", "ˈɪɡnɪs")
              .replace("mˈɛtʃ", "mˈɛk")
              .replace("tˈakɪən", "tˈækɪɒn" if use_gb else "tˈækiɑːn")
              .replace("tˈækɪən", "tˈækɪɒn" if use_gb else "tˈækiɑːn")
              .replace("saɪˈan", "sˈaɪən")
              .replace("saɪˈæn", "sˈaɪən")
              .replace("ˈʌˈoʊ", "ˈʌ, ˈoʊ")
              .replace("ˌʌˈoʊ", "ˈʌ, ˈoʊ")
              .replace("ˌeɪtʃˌɛsjˈuː", "ʃˈuː")
              .replace("ˌɛɪtʃˌɛsjˈuː", "ʃˈuː")
              .replace("ˈeɪknɑːɹ", "ˈækənɑːɹ")
              .replace("ˈeɪknɑː", "ˈækənɑː")
              .replace("ˈælkɚ", "ˈælkɔːɹ")
              .replace("ˈalkə", "ˈælkɔː")
              .replace("kˈaf", "kˈæf")
              .replace("ɹᵻvˈæ", "ɹˈiːvə")
              .replace("ɹɪvˈæ", "ɹˈiːvə")
              .replace("sˈɛɾi", "sˈiːtaɪ")
              .replace("sˈɛti", "sˈiːtaɪ")
              .replace("oʊmˈeɪɡə sˈɛfeɪ", "oʊmˈɛɡə sˈɛfiaɪ")
              .replace("əʊmˈeɪɡə sˈɛfeɪ", "əʊmˈɛɡə sˈɛfiaɪ")
              .replace("aɪɹˈɪdiəm", "ɪɹˈɪdiəm")
              .replace("pɹˈɑːfɪt lˈaɪvz", "pɹˈɑːfɪt lˈɪvz")
              .replace("pɹˈɒfɪt lˈaɪvz", "pɹˈɒfɪt lˈɪvz")
              .replace("klˈoʊs ðə nˈɛt", "klˈoʊz ðə nˈɛt")
              .replace("klˈəʊs ðə nˈɛt", "klˈəʊz ðə nˈɛt")
              .replace("ˈɛskɔːɹt ðæt", "ɪskˈɔːɹt ðæt")
              .replace("ˈɛskɔːt ðæt", "ɪskˈɔːt ðæt"))

    # Guard ASCII 'g' -> IPA script-g (U+0261) and absent 'ʉ' -> 'ʊ'
    phones = phones.replace("g", "\u0261").replace("ʉ", "ʊ")

    if lark:
        # Non-rhotic Australian/Southern-Hemisphere FACE, PRICE, MOUTH ONLY!
        # NEVER shift ɑː -> aː or ɒ -> ɔ or əʊ -> ɐʉ (Call Sheet Section 3 Fix #2).
        phones = (phones
                  .replace("eɪ", "ɛɪ")
                  .replace("aɪ", "ɑɪ")
                  .replace("aʊ", "æʊ")
                  .replace("hˈɑɪdɹə.", "hˈɑɪdɹɐ")
                  .replace("ʃˈɔːt əvə mˈæʊnt", "ʃˈɔːt ʌv ˈeɪ mˈæʊnt")
                  .replace("təʊmˈɑːs", "tˈɒməs")
                  .replace("təʊmˈæs", "tˈɒməs")
                  .replace("ɡˈiːzəz", "ɡˈɑɪzəz")
                  .replace("ɹˈɛɪdɑː", "ɹˈeɪdɑː")
                  .replace("vˈɛspəɹə", "vˈɛspəɹˌə")
                  .replace("kˈɑːɹən", "kˈɑːɹɒn"))
        if "complimentary" in text.lower() and "kˌɒmplɪmˈɛntəɹi" not in phones:
            raise ValueError(f"Check the stressed MEN syllable: {phones}")
    else:
        phones = phones.replace("toʊmˈɑːs", "tˈɑːməs").replace("təʊmˈɑːs", "tˈɒməs")

    if not phones or set(phones) - set(tokenizer.vocab.keys()):
        bad = sorted(set(phones) - set(tokenizer.vocab.keys()))
        raise ValueError(f"Unrenderable phonemes for {text!r}: {phones!r} (bad={bad})")
    return phones


def spoken_form(text: str) -> str:
    """Canonical Chatterbox-Turbo text normalization & phonetic respelling."""
    s = expand_text_guards(text)
    s = (s.replace("0600", "oh six hundred")
          .replace("USV Aegis-4", "U S V Ee-jis Four")
          .replace("Aegis-4", "Ee-jis Four")
          .replace("Aegis Four", "Ee-jis Four")
          .replace("Aegis Titan", "Ee-jis Titan")
          .replace("Ilex-7", "Eye-lex Seven")
          .replace("Ilex Seven", "Eye-lex Seven")
          .replace("Vespera-9", "Vesperuh Nine")
          .replace("Bore-Mech", "Bore Mek")
          .replace("Cryo-Vex", "Cry-oh Vex")
          .replace("Cryo-Carrier", "Cry-oh Carrier")
          .replace("Xylo-Mire", "Zy-loh Mire")
          .replace("is free, you know.", "is free. You know?")
          .replace("They used your credentials, Lark, not your intent.",
                   "They used your credentials, Lark. Not your intent."))
    s = re.sub(r"\bUESS\b", "U E S S", s)
    s = re.sub(r"\bUSV\b", "U S V", s)
    s = re.sub(r"\bEMP\b", "E M P", s)
    s = re.sub(r"\bTachyon\b", "Tack-ee-on", s, flags=re.IGNORECASE)
    s = re.sub(r"\bcyan\b", "sigh-an", s, flags=re.IGNORECASE)
    s = re.sub(r"\bIgnis\b", "Igniss", s)
    s = re.sub(r"\bKharon's\b", "Kah-ron's", s)
    s = re.sub(r"\bKharon\b", "Kah-ron", s)
    s = re.sub(r"\bVespera\b", "Vesperuh", s)
    s = re.sub(r"\bXylo\b", "Zy-loh", s)
    s = re.sub(r"\bXylar\b", "Zy-lar", s)
    s = re.sub(r"\bThalassa\b", "Thuh-lassa", s)
    s = re.sub(r"\bCryo\b", "Cry-oh", s)
    s = re.sub(r"\bCaph\b", "Kaff", s)
    s = re.sub(r"\bAlcor\b", "Al-kor", s)
    s = re.sub(r"\bAchenar\b", "Ak-uh-nar", s)
    s = re.sub(r"\bTomas\b", "Tommus", s)
    s = re.sub(r"\bNyx\b", "Niks", s)
    s = re.sub(r"\bVolt Hsu\b", "Volt Shoo", s)
    s = re.sub(r"\bMoss Ivo\b", "Moss Ee-voh", s)
    s = re.sub(r"\bReva\b", "Ree-va", s)
    s = re.sub(r"\btonnes\b", "tons", s, flags=re.IGNORECASE)
    s = re.sub(r"\btonne\b", "ton", s, flags=re.IGNORECASE)
    s = re.sub(r"\bclose the net\b", "cloze the net", s, flags=re.IGNORECASE)
    s = re.sub(r"\bThe wire is live\.", "The wire is live!", s)
    s = re.sub(r"\blead your targets\b", "leed your targets", s, flags=re.IGNORECASE)
    s = re.sub(r"\bBack row first\b", "Back roh first", s)
    return s


def clause_has_sibilant_end(text: str) -> bool:
    """Return True if the final lexical word of `text` ends in a sibilant or affricate."""
    cleaned = prepare_kokoro_text(text)
    words = re.findall(r"[A-Za-z0-9']+", cleaned)
    if not words:
        return False
    last = words[-1].lower().strip("'")
    if last.endswith("'s"):
        return True
    return last.endswith(("s", "z", "x", "sh", "ch", "ce", "se", "ze", "ge"))


def clean_kokoro_clause_tail(
    seg: np.ndarray,
    sr: int = 24000,
    *,
    sibilant_end: bool = False,
    pre_s: float = 0.025,
    post_s: float = 0.040,
    extra_cut_ms: float = 0.0,
) -> np.ndarray:
    """Strip Kokoro detached post-punctuation breath clicks and de-ess non-sibilant clause tails."""
    out = seg.astype(np.float32, copy=True)
    act_lo = np.flatnonzero(np.abs(out) > 0.008)
    if not len(act_lo):
        return out

    # 1. Strip detached post-clause breath/sibilant click islands (>45ms gap, <200ms island, <0.75x RMS)
    for _ in range(2):
        if len(act_lo) <= 100:
            break
        gaps = np.flatnonzero(np.diff(act_lo) > int(sr * 0.045))
        if not len(gaps):
            break
        g = int(gaps[-1])
        main_s, main_e = int(act_lo[0]), int(act_lo[g])
        tail_s, tail_e = int(act_lo[g + 1]), int(act_lo[-1])
        if (tail_e - tail_s) < int(sr * 0.20) and (main_e - main_s) > int(sr * 0.16):
            rms_main = float(np.sqrt(np.mean(out[main_s:main_e + 1] ** 2) + 1e-12))
            rms_tail = float(np.sqrt(np.mean(out[tail_s:tail_e + 1] ** 2) + 1e-12))
            if rms_tail < 0.75 * rms_main:
                act_lo = act_lo[:g + 1]
                continue
        break

    start_idx = max(0, int(act_lo[0]) - int(sr * pre_s))
    bounded = out[:int(act_lo[-1]) + 1]
    if not sibilant_end or extra_cut_ms > 0.0:
        act_hi = np.flatnonzero(np.abs(bounded) > 0.018)
        last_act = int(act_hi[-1]) if len(act_hi) else int(act_lo[-1])
        cut_s = (extra_cut_ms / 1000.0) if extra_cut_ms > 0.0 else 0.025
        eff_end = max(int(act_lo[0]) + int(sr * 0.075), last_act - int(sr * cut_s))
        end_idx = min(len(out), eff_end + int(sr * 0.010) + 1)
    else:
        end_idx = min(len(out), int(act_lo[-1]) + int(sr * post_s) + 1)

    clipped = out[start_idx:end_idx].copy()
    if not sibilant_end and len(clipped) > int(sr * 0.10):
        lp = signal.sosfilt(
            signal.butter(2, 1950.0, fs=sr, btype="low", output="sos"),
            clipped,
        ).astype(np.float32)
        xf_len = min(int(sr * 0.100), len(clipped) // 2)
        alpha = np.linspace(0.0, 1.0, xf_len, dtype=np.float32)
        clipped[-xf_len:] = clipped[-xf_len:] * (1.0 - alpha) + lp[-xf_len:] * alpha
    elif extra_cut_ms > 0.0 and len(clipped) > int(sr * 0.10):
        lp = signal.sosfilt(
            signal.butter(2, 3100.0, fs=sr, btype="low", output="sos"),
            clipped,
        ).astype(np.float32)
        xf_len = min(int(sr * 0.095), len(clipped) // 2)
        alpha = np.linspace(0.0, 1.0, xf_len, dtype=np.float32)
        clipped[-xf_len:] = clipped[-xf_len:] * (1.0 - alpha) + lp[-xf_len:] * alpha

    ramp = np.linspace(0.0, 1.0, min(180, max(1, len(clipped) // 4)), dtype=np.float32)
    clipped[:len(ramp)] *= ramp
    clipped[-len(ramp):] *= ramp[::-1]
    return clipped


def peaking_eq_sos(fc: float, gain_db: float, q: float, fs: int = 24000) -> np.ndarray:
    """Standard RBJ peaking parametric EQ biquad formatted as a 1x6 SOS row."""
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / fs
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    b0 = 1.0 + alpha * a
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a
    a0 = 1.0 + alpha / a
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def high_shelf_sos(fc: float, gain_db: float, q: float = 0.707, fs: int = 24000) -> np.ndarray:
    """Standard RBJ high-shelf EQ biquad formatted as a 1x6 SOS row."""
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / fs
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    two_sqrt_a_alpha = 2.0 * math.sqrt(a) * alpha
    b0 = a * ((a + 1.0) + (a - 1.0) * cos_w0 + two_sqrt_a_alpha)
    b1 = -2.0 * a * ((a - 1.0) + (a + 1.0) * cos_w0)
    b2 = a * ((a + 1.0) + (a - 1.0) * cos_w0 - two_sqrt_a_alpha)
    a0 = (a + 1.0) - (a - 1.0) * cos_w0 + two_sqrt_a_alpha
    a1 = 2.0 * ((a - 1.0) - (a + 1.0) * cos_w0)
    a2 = (a + 1.0) - (a - 1.0) * cos_w0 - two_sqrt_a_alpha
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def kokoro_studio_eq(pcm: np.ndarray, fs: int = 24000, *, mud_cut_db: float = -2.5,
                     presence_db: float = 3.0) -> np.ndarray:
    """Apply Wave 2 Kokoro presence mastering: -2.5 dB @ 250 Hz (Q=1.1) + +3.0 dB @ 3.2 kHz (Q=0.7)."""
    sos_list = []
    if abs(mud_cut_db) > 0.05:
        sos_list.append(peaking_eq_sos(250.0, mud_cut_db, 1.1, fs))
    if abs(presence_db) > 0.05:
        sos_list.append(high_shelf_sos(3200.0, presence_db, 0.7, fs))
    if not sos_list:
        return pcm.astype(np.float32)
    sos = np.vstack(sos_list)
    return signal.sosfilt(sos, pcm).astype(np.float32)


def enforce_true_peak(pcm: np.ndarray, ceiling_dbtp: float = -1.08) -> np.ndarray:
    """Guarantee 4x-oversampled intersample true peak <= ceiling_dbtp (strictly <= -1.0 dBFS)."""
    out = pcm.astype(np.float32, copy=True)
    ceiling = 10.0 ** (ceiling_dbtp / 20.0)
    oversampled = signal.resample_poly(out, 4, 1, window=("kaiser", 9.0))
    tp = float(np.max(np.abs(oversampled))) if len(oversampled) else 0.0
    sample_pk = float(np.max(np.abs(out))) if len(out) else 0.0
    peak = max(tp, sample_pk)
    if peak > ceiling and peak > 1e-9:
        out *= (ceiling / peak)
    return out
