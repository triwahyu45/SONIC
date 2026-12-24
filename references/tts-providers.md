# TTS Providers Configuration & Customization

This guide details how to configure and call the three supported TTS engines.

---

## 1. Google Gemini API TTS (Default Free Tier)

Gemini 3.8 Flash TTS provides expressive speech synthesis with zero subscription cost via Google AI Studio API key (`GEMINI_API_KEY`).

**Choose TTS for fixed narration; Gemini Live is a separate real-time conversation API.** For a scripted VO, send the verbatim transcript to Gemini TTS through the `v1beta` Interactions API (or a Google GenAI client pinned to `v1beta`), pass `GEMINI_API_KEY` in the API-key header, and request audio output. Put delivery, pacing, and emotion in `speech_metadata.style`, not in the spoken transcript. When the script fits one request, synthesize it as one turn to avoid cadence changes and splice artifacts from separately generated sentence files. Confirm the returned transcript with local ASR and inspect waveform, duration, loudness, and peaks; do not post-stretch the voice.

### Supported Pre-set Voices
- `Puck`: Energetic, vibrant, youthful male voice (ideal for sports/tech host).
- `Kore`: Clear, professional, warm female voice (ideal for analyst/explainer).
- `Fenrir`: Deep, authoritative male voice.
- `Aoede`: Expressive, storytelling female voice.
- `Charon`: Serious, calm male voice.
- `Zephyr`: Bright, modern voice.

When the production locks a Gemini Live voice, quote the spoken text separately from acting direction. In the session instruction, ask Live to read the quoted text verbatim and stop after the final word. Check each take against the exact dialogue with local ASR. Regenerate turns that introduce extra words before assembling the mix.

### Shell Execution via `gemini-api` CLI
```bash
# Single Speaker with Acting Style
gemini-api tts "Selamat datang di Kontes Robot Indonesia!" \
  --voice Puck \
  --style "energetic sports host shouting excitedly" \
  --language id-ID \
  --out dimas_line.wav

# Two-Speaker Dialogue
gemini-api tts "Dimas [excited]: Robot KRSBI berhasil mencetak gol! Sarah: Tendangan terarah yang luar biasa!" \
  --multi-speaker "Dimas=Puck,Sarah=Kore" \
  --language id-ID \
  --out dialogue.wav
```

---

## 2. Fish Audio API (Optional Ultra-Realistic Voice)

Fish Audio (`fish.audio`) provides state-of-the-art zero-shot voice cloning and emotional Indonesian/multilingual speech synthesis.

- **Free Voice Clone Upload Cap:** strictly `<= 90s` (`> 90s` requires upgrade); target `35–85s` (cap `<= 88s` with safety margin, `-16 LUFS`, `0` clipping).

### API Integration (Python)
```python
import requests

url = "https://api.fish.audio/v1/tts"
headers = {
    "Authorization": f"Bearer {FISH_AUDIO_API_KEY}",
    "Content-Type": "application/json"
}
payload = {
    "text": "Robot soccer KRSBI melesat dengan roda omni!",
    "reference_id": "<model_or_clone_id>",
    "format": "wav",
    "mp3_bitrate": 192,
    "latency": "normal"
}

res = requests.post(url, json=payload, headers=headers)
with open("fish_voice.wav", "wb") as f:
    f.write(res.content)
```

---

## 3. Microsoft Edge-TTS Neural (Zero-Key Fast Fallback)

Used whenever an API key is not supplied. Generates neural speech locally without rate limits.

### High-Energy Tweaked Settings
```bash
# Energetic Male Host (+15% rate, +2Hz pitch)
uvx edge-tts --voice "id-ID-ArdiNeural" --rate="+15%" --pitch="+2Hz" --text "..." --write-media out1.mp3

# Crisp Female Analyst (+10% rate)
uvx edge-tts --voice "id-ID-GadisNeural" --rate="+10%" --pitch="+1Hz" --text "..." --write-media out2.mp3
```

---

## 4. Free-Tier Voice Clone & Browser Speech Options

- **Minimax Audio (`speech-2.8-hd` / Playground & API)**: Strong Indonesian fluency when `language_boost: "Indonesian"` is enabled, with inline parenthetical sound tags `(laughs)`, `(chuckle)`, `(sighs)`, `(gasp)`, `(hissing)` and pause tags `<#0.4#>`. Never write raw consonant onomatopoeia like `"Ssst"` (MiniMax spells it out letter-by-letter — use `(hissing)` instead), write `"loh"` rather than `"lho"`, and export lossless `.wav` when collecting synthetic training datasets.
- **HeyGen v3 Audio TTS (`POST https://api.heygen.com/v3/models/audio/tts`, header `X-Api-Key: $HEYGEN_API_KEY`)**: Supports `model: "heygen-voice-1-turbo-free"` (free promotional tier until Nov 30, 2026; capped at **200,000 free Turbo characters/day** per workspace before returning HTTP `429 rate_limit_exceeded` `"for today"`; returns `data.audio_url` pointing to a 44.1 kHz mono WAV; use `heygen-voice-1` for paid tier). With `language: "id"` (e.g., Indonesian female voice `Aina Venara`), Indonesian pronunciation is native and verified inline Audio Tags (`[happy]`, `[laughs]`, `[sighs]`, `[sad]`, `[angry]`, `[excited]`, `[whispers]`, `[slowly]`) are acted naturally without being spoken aloud. Indonesian spelling fix: avoid `"kecapekan"` (often read `"kecapek-kan"`) — normalize to `"kecapean"` (most fluid) or `"kecapek-an"`.
- **Windows Credential Discovery & ElevenLabs Free-Tier Pitfall**: On Windows, check `HKCU:\Environment` variable names (never print secret values) for pre-configured `$HEYGEN_API_KEY`, `$ELEVENLABS_API_KEY`, `$MINIMAX_API_KEY`, or `$FISH_AUDIO_API_KEY` before asking the user to configure a new key. On ElevenLabs free tier, `category: "professional"` library voices return `HTTP 402 Payment Required` over the API — use `premade` voices or switch to HeyGen v3 (`language: "id"`) for natural Indonesian narration.
- **Google AI Studio Generate Speech**: Free browser-based speech synthesis (`aistudio.google.com/generate-speech`, `Gemini 3.8 Flash TTS`) with directable speaking style via a standard Google account. Useful Indonesian defaults: `Charon` (informative male), `Rami` (warm conversational male), and `Sulafat` (warm female). **Lock `temperature` around `0.40–0.45`** (higher values like `0.75` drift voice character across episodes). Place literal `<short pause>` markers between scenes when you want clean pause gaps for scene cuts, prefer spoken Indonesian phrasing (`menggunakan` → `pakai`, `tidak perlu` → `gak perlu`, `simpanlah` → `simpen`, `apabila` → `kalau`), and **download directly as `.wav` (never re-encode to MP3)** before alignment/muxing.
- **VoiceStudio (`debpalash/VoiceStudio`) Native OmniVoice GGUF CLI (100% Local, Vulkan 4 GB VRAM-Safe)**:
  - Bundled binary after installing VoiceStudio desktop: `%LOCALAPPDATA%\Programs\VoiceStudio\resources\bin\omnivoice-tts-windows-x86_64.exe` (uses `ggml-vulkan.dll`, fits in ~945 MB VRAM with `Q8_0` from `Serveurperso/OmniVoice-GGUF`: `omnivoice-base-Q8_0.gguf` + `omnivoice-tokenizer-Q8_0.gguf`, CC-BY-NC weights).
  - Supports 600+ languages (`--lang id` for Indonesian) and whitelist `--instruct` tags (`male|female`, `teenager|young adult|middle-aged`, `low pitch|moderate pitch|high pitch`).
  - **Multi-Scene Voice Lock Pattern**: Synthesize Scene 1 with `--instruct "male, young adult, moderate pitch" --seed 42`, then pass `--ref-wav scene_01.wav --ref-text scene_01.txt` for Scenes 2..N so voice identity stays 100% consistent across the full video.
- **VoxCPM2 (`openbmb/VoxCPM2`, Apache 2.0, 48 kHz Native Indonesian + Emotion-Bank Control)**:
  - Runs 100% locally on 4 GB VRAM CUDA (`bfloat16`) via `VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, local_files_only=True, lora_config=..., lora_weights_path=...)` + `torch.cuda.empty_cache()` between beats.
  - Pair with per-beat emotion reference WAVs via `reference_wav_path` (e.g., `playful.wav` for hook/payoff, `warm.wav` for neutral explanation, `happy.wav` for energetic steps) for authentic emotional shifts without risking parenthetical tags being read aloud.
  - **Phonetic `tts_text` vs Canonical `text` Split (Indonesian Tech Acronyms)**: Keep two fields per beat—synthesize from phonetic `tts_text` using merged Indonesian syllables (`"elidi"`, `"set elidi"` — NEVER spaced `"el i di"` which VoxCPM2 reads as English `"el Ai di"`, plus `"el ka es"`, `"milis"`, `"dilei"`, `"dua ribu dua puluh enam"`) while generating `vo_words.json` captions from canonical `text` (`"LED"`, `"LKS"`, `"setLED"`, `"2026"`).
  - **VoxCPM2 Anti-Stretch & 4 GB VRAM Length Window**: Keep every VoxCPM2 prompt strictly **`7–18 words`** (`inference_timesteps=8`, `optimize=False`) — prompts `< 5 words` get rhythm-stretched to match the reference clip, while prompts `> 24 words` spill KV cache into PCIe RAM on 4 GB VRAM. Keep 1 consistent `reference_wav_path` (e.g., `happy.wav`) across adjacent sentences and stitch with `0.45–0.56s` natural breathing pauses for relaxed `45–55s` Indonesian explainers.
  - **VoxCPM2 Voice Design + Controllable Cloning (Default Local Expressive Male/Custom Voice)**: For expressive local Indonesian narration without a custom LoRA (preferred over OmniVoice or cloud Gemini 3 RPM free tier), generate an anchor clip in Voice Design mode (`text=f"({control}){speech_text}"`, `reference_wav_path=None`), then pass `reference_wav_path=anchor_wav` + per-sentence `({control})` expression prefixes on subsequent beats (official `voxcpm/cli.py` pattern). Always run `faster-whisper` ASR audit on outputs to catch rare per-beat hallucinations and re-roll only affected beats via `--only <seg_id>`.

---

## 5. Dry VO Tuning & Canonical Original-Script Ground-Truth

- **Dry VO Preparation & Breathable Short-Form Pacing**: Always export **Dry VO (zero background music)** for accurate lip-sync and forced alignment. For 45–55s Indonesian educational explainers, keep scripts concise (**~95–110 words** — never cram 150+ words), synthesize per-thought segments, and stitch with **`0.35s` intra-scene** and **`0.60–0.65s` inter-scene** natural breathing pauses (avoid aggressive `silenceremove` that makes narration feel rushed). Pre-level Dry VO (`highpass=f=75,loudnorm=I=-14:TP=-1.5:LRA=5`) before mixing so voice loudness stays uniform across scenes.
- **Canonical Original-Script Ground-Truth**: Never trust raw Whisper/ASR/CapCut `.srt` spelling blindly (ASR regularly mishears domain terms, e.g., `"si AI"` -> `"CIA"`). Always align ASR word timestamps against the **user's canonical original script** so rendered captions and B-roll keywords are 100% typo-free.
