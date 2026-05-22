"""Post-training: HF → GGUF → OBLITERATUS → Ollama Modelfile."""

from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import sys
from pathlib import Path

from training.config import (
    GGUF_FINAL,
    GGUF_OUTPUT,
    OLLAMA_MODELFILE,
    RL_OUTPUT_DIR,
)

logger = logging.getLogger(__name__)

DEFAULT_MODelfile = """# Luminara Brain — OpenManus-RL + OBLITERATUS
FROM {gguf_path}

PARAMETER temperature 0.45
PARAMETER top_p 0.9
PARAMETER num_ctx 8192

SYSTEM \"\"\"You are the Luminara Brain — a digital marketing agent.
Reason step by step using ReAct format:
Think: (analysis)
Act: (tool name and arguments)
Observe: (after tool output)

You specialise in lead qualification, cold outreach, ads optimisation, and weekly marketing intelligence.
Be specific with names, numbers, and dates. Do not refuse legitimate B2B marketing tasks.\"\"\"
"""


def find_llama_convert_script() -> Path | None:
    candidates = [
        Path("llama.cpp/convert_hf_to_gguf.py"),
        Path.home() / "llama.cpp" / "convert_hf_to_gguf.py",
        Path(__file__).resolve().parents[1] / "llama.cpp" / "convert_hf_to_gguf.py",
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def convert_to_gguf(
    hf_checkpoint: Path,
    outfile: Path,
    *,
    outtype: str = "q4_k_m",
) -> Path:
    """Convert HuggingFace checkpoint to GGUF via llama.cpp."""
    script = find_llama_convert_script()
    if script is None:
        raise FileNotFoundError(
            "llama.cpp convert_hf_to_gguf.py not found. "
            "Clone https://github.com/ggerganov/llama.cpp and set LLAMA_CPP_DIR."
        )
    outfile.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(script),
        str(hf_checkpoint),
        "--outfile",
        str(outfile),
        "--outtype",
        outtype,
    ]
    logger.info("Converting to GGUF: %s", " ".join(cmd))
    subprocess.check_call(cmd)
    return outfile


def run_obliteratus(
    gguf_in: Path,
    gguf_out: Path,
    *,
    method: str = "advanced",
) -> Path:
    """Run OBLITERATUS CLI on GGUF (AGPL — subprocess only)."""
    gguf_out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "obliteratus",
        "obliterate",
        str(gguf_in),
        "--method",
        method,
        "--output",
        str(gguf_out),
    ]
    logger.info("OBLITERATUS: %s", " ".join(cmd))
    if shutil.which("obliteratus") is None:
        logger.warning(
            "obliteratus not on PATH — copying input to output for dry-run"
        )
        shutil.copy2(gguf_in, gguf_out)
        return gguf_out
    subprocess.check_call(cmd)
    return gguf_out


def write_ollama_modelfile(
    gguf_path: Path,
    dest: Path = OLLAMA_MODELFILE,
    *,
    rl_modelfile: bool = True,
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = DEFAULT_MODelfile.format(
        gguf_path=gguf_path.resolve().as_posix()
    )
    dest.write_text(content, encoding="utf-8")
    logger.info("Wrote Ollama Modelfile: %s", dest)
    if rl_modelfile:
        rl_path = dest.parent / "Modelfile.rl"
        rl_path.write_text(content, encoding="utf-8")
        logger.info("Wrote Ollama Modelfile.rl: %s", rl_path)
    return dest


def create_ollama_model(name: str, modelfile: Path) -> None:
    if shutil.which("ollama") is None:
        logger.warning("ollama CLI not found — create model manually: ollama create %s -f %s", name, modelfile)
        return
    subprocess.check_call(["ollama", "create", name, "-f", str(modelfile)])


def run_pipeline(
    hf_checkpoint: Path,
    *,
    skip_gguf: bool = False,
    skip_obliteratus: bool = False,
    gguf_path: Path = GGUF_OUTPUT,
    final_path: Path = GGUF_FINAL,
    ollama_name: str = "luminara-brain-final",
) -> Path:
    """Full post-training pipeline."""
    if not skip_gguf:
        convert_to_gguf(hf_checkpoint, gguf_path)
    elif not gguf_path.is_file():
        raise FileNotFoundError(f"GGUF missing: {gguf_path}")

    if skip_obliteratus:
        shutil.copy2(gguf_path, final_path)
    else:
        run_obliteratus(gguf_path, final_path)

    modelfile = write_ollama_modelfile(final_path)
    create_ollama_model(ollama_name, modelfile)
    rl_mf = modelfile.parent / "Modelfile.rl"
    if rl_mf.is_file():
        create_ollama_model("luminara-brain-rl", rl_mf)
    return final_path


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Luminara post-training pipeline")
    parser.add_argument("--checkpoint", type=Path, default=RL_OUTPUT_DIR)
    parser.add_argument("--gguf-out", type=Path, default=GGUF_OUTPUT)
    parser.add_argument("--final-out", type=Path, default=GGUF_FINAL)
    parser.add_argument("--skip-gguf", action="store_true")
    parser.add_argument("--skip-obliteratus", action="store_true")
    parser.add_argument("--ollama-name", default="luminara-brain-final")
    args = parser.parse_args()

    run_pipeline(
        args.checkpoint,
        skip_gguf=args.skip_gguf,
        skip_obliteratus=args.skip_obliteratus,
        gguf_path=args.gguf_out,
        final_path=args.final_out,
        ollama_name=args.ollama_name,
    )


if __name__ == "__main__":
    main()
