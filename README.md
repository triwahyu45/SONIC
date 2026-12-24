# SONIC — Local Audio, Voiceover, SFX & Mastering Studio

![SONIC preview](social-preview.jpg)

AI Agent Skill for **Antigravity**, **Claude Code**, and **OpenAI Codex**. End-to-end local audio engineering: multi-provider TTS (`edge-tts`, Gemini TTS, Fish Audio, Minimax), local `earshot` MCP foley/SFX, `opus-sound-layer` CC0 & Openverse zero-key audio, NumPy procedural BGM, FFmpeg ducking, and `-14 LUFS` mastering.

---

## Quick Install (Claude Code / Codex / Antigravity)

Clone this skill into your agent's global or project skills directory:

| Agent | Global Install Path | Project-Local Path |
| :--- | :--- | :--- |
| **Antigravity** | Global Antigravity skills dir | `.agents/skills/SONIC` |
| **Claude Code** | `~/.claude/skills/SONIC` | `.claude/skills/SONIC` |
| **OpenAI Codex** | `~/.codex/skills/SONIC` | `.agents/skills/SONIC` |

```bash
# Example (Antigravity / Claude Code / Codex — pick your path):
git clone https://github.com/triwahyu45/SONIC.git ~/.claude/skills/SONIC
```

---

## Requirements & Dependencies (For Agents)

- **Runtime / Tools**: **Python 3.10+**, **FFmpeg 6.1+**, **SciPy / NumPy** (optional for procedural BGM)
- **MCP Servers**: Optional: `earshot` (local 922-design + 252-film-SFX foley MCP), `edge-tts-mcp` (zero-key TTS), `ffmpeg-skill`
- **Related Skills**: Pairs with [`STUDIO`](https://github.com/triwahyu45/STUDIO), [`DIRECTOR`](https://github.com/triwahyu45/DIRECTOR), [`SAMURAI`](https://github.com/triwahyu45/SAMURAI), & [`NOVA`](https://github.com/triwahyu45/NOVA) (cloud GPT-SoVITS)
- **API Keys / Secrets**: None for local mode (`earshot`, `edge-tts`, `Openverse`, `FFmpeg`). Optional: `$GEMINI_API_KEY` or `$FISH_AUDIO_API_KEY` for cloud TTS.

```json
{
  "mcpServers": {
    "earshot": {
      "command": "earshot",
      "args": ["mcp"]
    },
    "edge-tts-mcp": {
      "command": "uvx",
      "args": ["--with", "mcp[cli]<2", "--from", "edge-tts-mcp==0.1.1", "edge_tts_mcp"]
    }
  }
}
```

---

## Included Files

- `SKILL.md` — Audio routing matrix, `-14 LUFS` rules, & Self-Audit Gate
- `references/tts-providers.md` — Gemini TTS, Fish Audio, Edge-TTS, Minimax, & Dry VO tuning
- `references/sfx-ducking-and-mastering.md` — FFmpeg ducking, NumPy BGM, `earshot`/Openverse/`opus-sound-layer`, Real SFX frame-accurate spotting & anti-doubling, & `-14 LUFS` mastering

## When to Trigger / Search Keywords

`sonic`, `audio`, `voiceover`, `tts`, `edge-tts`, `earshot`, `sfx`, `real-sfx`, `frame-accurate sfx`, `foley`, `bgm ducking`, `lufs`, `loudnorm`, `openverse`, `opus-sound-layer`

## Optional Support (Global & Indonesia)

All ARSENAL skills are **100% free & open source (MIT License)**. If this skill saved you time or helped your project, any optional tip genuinely helps keep it maintained and free for everyone!

| Platform | Best For | Payment Methods |
| :--- | :--- | :--- |
| **Direct QRIS** | **Indonesia · 0% Fee (Scan below)** | All m-Banking & E-Wallets (GoPay · DANA · OVO · ShopeePay) |
| [**SociaBuzz TRIBE**](https://sociabuzz.com/triwahyu45/tribe) | **Global / International** | PayPal · Visa · Mastercard · Amex · UnionPay · Apple Pay · Google Pay |
| [**Trakteer**](https://trakteer.id/triwahyu45) | **Indonesia** | QRIS · GoPay · DANA · OVO · Bank Transfer |
| [**Saweria**](https://saweria.co/triwahyu45) | **Indonesia** | QRIS · GoPay · DANA · OVO · ShopeePay · Virtual Account |

<p align="center">
  <img src="https://raw.githubusercontent.com/triwahyu45/ARSENAL/main/docs/assets/qris-detronics.png" width="220" alt="Direct QRIS DETRONICS ID - ELECTRONICS NMID ID1026581652942" /><br />
  <sub><b>DETRONICS ID - ELECTRONICS</b> · NMID: <code>ID1026581652942</code> · <a href="https://raw.githubusercontent.com/triwahyu45/ARSENAL/main/docs/assets/qris-detronics.png">Download QRIS</a></sub>
</p>

More skills, live demos & audio: [**ARSENAL Launcher**](https://triwahyu45.github.io/ARSENAL/#support-hub) · [**GitHub Hub**](https://github.com/triwahyu45/ARSENAL)
