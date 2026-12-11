#!/usr/bin/env python3
"""Paired off/on ASR evaluation. Dry-run by default; never writes to the service DB."""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from terminology_rag import term_pattern


def normalized(text: str, *, characters: bool):
    text = re.sub(r"\[(?:확인 필요|Review needed|要確認)\s+\d+:\d+(?::\d+)?\]", "", text)
    text = unicodedata.normalize("NFKC", text).casefold()
    tokens = re.findall(r"[^\W_]+", text)
    return list("".join(tokens)) if characters else tokens


def edit_counts(reference, hypothesis) -> dict:
    # Rolling rows retain deterministic substitution/deletion/insertion counts.
    previous = [(j, 0, 0, j) for j in range(len(hypothesis) + 1)]
    for i, expected in enumerate(reference, 1):
        current = [(i, 0, i, 0)]
        for j, actual in enumerate(hypothesis, 1):
            if expected == actual:
                current.append(previous[j - 1])
                continue
            cost, sub, delete, insert = previous[j - 1]
            substitution = (cost + 1, sub + 1, delete, insert)
            cost, sub, delete, insert = previous[j]
            deletion = (cost + 1, sub, delete + 1, insert)
            cost, sub, delete, insert = current[-1]
            insertion = (cost + 1, sub, delete, insert + 1)
            current.append(min((substitution, deletion, insertion), key=lambda item: item[0]))
        previous = current
    distance, sub, delete, insert = previous[-1]
    return {"reference_units": len(reference), "substitutions": sub, "deletions": delete,
            "insertions": insert, "distance": distance,
            "error_rate": distance / len(reference) if reference else None}


def score(reference: str, hypothesis: str, terms: list[str]) -> dict:
    if not normalized(reference, characters=True):
        raise ValueError("Verified reference must not be empty")
    terminology = {}
    for term in terms:
        pattern = term_pattern(term)
        expected = len(re.findall(pattern, reference, re.IGNORECASE))
        actual = len(re.findall(pattern, hypothesis, re.IGNORECASE))
        terminology[term] = {"reference_mentions": expected, "hypothesis_mentions": actual,
                             "missing_mentions": max(0, expected - actual),
                             "excess_mentions": max(0, actual - expected)}
    return {"cer": edit_counts(normalized(reference, characters=True), normalized(hypothesis, characters=True)),
            "wer": edit_counts(normalized(reference, characters=False), normalized(hypothesis, characters=False)),
            "term_mention_counts": terminology}


def load_cases(path: Path, max_seconds: float) -> list[dict]:
    cases, seen = [], set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        case_id = row.get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", case_id) or case_id in seen:
            raise ValueError("Each case needs a unique ASCII id (letters, digits, _ or -)")
        seen.add(case_id)
        start, duration = float(row.get("start_seconds", 0)), float(row["duration_seconds"])
        if not all(math.isfinite(v) for v in (start, duration)) or start < 0 or duration <= 0:
            raise ValueError("Invalid audio interval")
        audio = (path.parent / row["audio"]).resolve()
        if not audio.is_file():
            raise ValueError(f"Audio missing for {case_id}")
        case = {**row, "audio": audio, "start_seconds": start, "duration_seconds": duration}
        # Unreviewed text is not even read: it cannot leak into retrieval or scoring.
        case["reference_text"] = None
        if row.get("reference_verified") is True:
            reference = (path.parent / row["reference"]).resolve().read_text(encoding="utf-8")
            if not normalized(reference, characters=True):
                raise ValueError(f"Empty verified reference for {case_id}")
            case["reference_text"] = reference
        case["glossary"] = []
        if row.get("glossary"):
            glossary = json.loads((path.parent / row["glossary"]).resolve().read_text(encoding="utf-8"))
            if not isinstance(glossary, list) or not all(isinstance(item, dict) for item in glossary):
                raise ValueError("Glossary must be a JSON list of term/aliases/contexts objects")
            case["glossary"] = glossary
        cases.append(case)
    if not cases or sum(case["duration_seconds"] for case in cases) > max_seconds:
        raise ValueError("No cases or total audio exceeds --max-audio-seconds")
    return cases


def crop(case: dict, destination: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(case["audio"]), "-ss", str(case["start_seconds"]),
                    "-t", str(case["duration_seconds"]), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(destination)],
                   check=True, capture_output=True, timeout=120)
    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "default=noprint_wrappers=1:nokey=1", str(destination)], timeout=15))
    if abs(duration - case["duration_seconds"]) > 0.1:
        raise ValueError(f"Requested interval exceeds available audio for {case['id']}")


def run_case(api, case: dict, mode: str, audio: Path, output: Path, max_calls: int) -> dict:
    events, calls, usage = [], [], []
    call_lock = threading.Lock()
    original_create = api.openai_client.audio.transcriptions.create

    def create(**kwargs):
        record = {"model": kwargs.get("model"), "status": "started"}
        with call_lock:
            if len(calls) >= max_calls:
                raise RuntimeError("Evaluation API call cap reached")
            calls.append(record)
        started = time.perf_counter()
        try:
            result = original_create(**kwargs)
            record["status"] = "succeeded"
            return result
        except Exception as exc:
            record.update(status="failed", error_type=type(exc).__name__, status_code=getattr(exc, "status_code", None))
            raise
        finally:
            record["elapsed_seconds"] = round(time.perf_counter() - started, 3)

    def record_usage(_task, _response, **kwargs):
        usage.append({key: kwargs.get(key) for key in ("model", "operation", "processed_seconds")})

    started = time.perf_counter()
    report = {"mode": mode, "status": "failed", "scores": None}
    # Suppress SDK exception bodies, credentials and transcript logs. The structured report is sufficient.
    with contextlib.redirect_stdout(io.StringIO()), patch.object(api.openai_client.audio.transcriptions, "create", create), \
            patch.object(api, "_record_openai_api_usage", record_usage):
        try:
            text = api.whisper_transcribe(str(audio), language=case.get("language", "ko"),
                transcription_type=case.get("type", "sermon"),
                custom_terms=api._glossary_entries_to_prompt_terms(case["glossary"]),
                glossary_entries=case["glossary"], rag_mode=mode,
                progress_callback=lambda stage, data: events.append((stage, copy.deepcopy(data))))
            (output / f"{case['id']}.{mode}.txt").write_text(text, encoding="utf-8")
            report.update(status="succeeded", characters=len(text), review_markers=text.count("[확인 필요"))
            if case["reference_text"] is not None:
                report["scores"] = score(case["reference_text"], text, case.get("terms_of_interest", []))
            report["chunk_manifest"] = next((data["chunk_manifest"] for _, data in reversed(events) if "chunk_manifest" in data), [])
        except Exception as exc:
            report["error_type"] = type(exc).__name__
    report.update(elapsed_seconds=round(time.perf_counter() - started, 3), api_calls=calls,
                  successful_operations=usage, successful_audio_seconds=sum(float(item["processed_seconds"] or 0) for item in usage))
    return report


def run_evaluation(cases: list[dict], output: Path, max_calls: int) -> dict:
    from dotenv import dotenv_values
    settings = {**dotenv_values(BACKEND / ".env"), **os.environ}
    if not settings.get("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is required for --run")
    settings.update(SUPABASE_URL="", SUPABASE_KEY="", SUPABASE_SERVICE_ROLE_KEY="", GEMINI_API_KEY="")
    # Same explicit retry limit for both arms. No server job is created or stored.
    settings["WHISPER_CHUNK_MAX_RETRIES"] = "1"
    with patch.dict(os.environ, {k: str(v) for k, v in settings.items() if v is not None}, clear=True), \
            patch("dotenv.load_dotenv", return_value=False), contextlib.redirect_stdout(io.StringIO()):
        import main as api
    api.openai_client = api.openai_client.with_options(max_retries=0)
    output.mkdir(parents=True, exist_ok=False)
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "cases": [],
              "verified_reference_count": sum(case["reference_text"] is not None for case in cases),
              "accuracy_available": False,
              "limits": {"max_calls_per_arm": max_calls, "sdk_max_retries": 0, "chunk_max_retries": 1},
              "scope": "ASR only, before document correction; independent provider runs may vary",
              "scoring": "NFKC + casefold; punctuation ignored; CER excludes spaces; WER is whitespace-tokenized; term counts are not alignment accuracy"}
    with patch.object(api, "_get_supabase_client", side_effect=RuntimeError("Evaluation prohibits database access")):
        for position, case in enumerate(cases):
            item = {"id": case["id"], "start_seconds": case["start_seconds"], "duration_seconds": case["duration_seconds"],
                    "reference_verified": case["reference_text"] is not None, "runs": {}}
            with tempfile.TemporaryDirectory(prefix="mallog-rag-eval-") as directory:
                audio = Path(directory) / "clip.wav"
                crop(case, audio)
                item["clip_sha256"] = hashlib.sha256(audio.read_bytes()).hexdigest()
                # Alternate order to reduce systematic warmup bias.
                for mode in (("off", "on") if position % 2 == 0 else ("on", "off")):
                    item["runs"][mode] = run_case(api, case, mode, audio, output, max_calls)
                    print(f"{case['id']} {mode}: {item['runs'][mode]['status']}", flush=True)
            before, after = item["runs"]["off"], item["runs"]["on"]
            item["cer_delta"] = after["scores"]["cer"]["error_rate"] - before["scores"]["cer"]["error_rate"] if before["scores"] and after["scores"] else None
            report["cases"].append(item)
            report["accuracy_available"] = len(report["cases"]) == len(cases) and all(
                run["scores"] is not None for entry in report["cases"] for run in entry["runs"].values()
            )
            (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSONL cases; all paths relative to the manifest")
    parser.add_argument("--run", action="store_true", help="Send the selected audio intervals to the configured OpenAI API (billable)")
    parser.add_argument("--output", type=Path, default=BACKEND / "rag_evaluations" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S"))
    parser.add_argument("--max-audio-seconds", type=float, default=120)
    parser.add_argument("--max-calls-per-arm", type=int, default=12)
    args = parser.parse_args()
    if not math.isfinite(args.max_audio_seconds) or args.max_audio_seconds <= 0 or args.max_calls_per_arm < 1:
        parser.error("Evaluation budgets must be positive")
    cases = load_cases(args.manifest.resolve(), args.max_audio_seconds)
    print(json.dumps({"cases": len(cases), "unique_audio_seconds": sum(c["duration_seconds"] for c in cases),
                      "verified_references": sum(c["reference_text"] is not None for c in cases), "run": args.run}))
    if args.run:
        report = run_evaluation(cases, args.output.resolve(), args.max_calls_per_arm)
        print(f"Report: {args.output.resolve() / 'report.json'}")
        if any(run["status"] != "succeeded" for case in report["cases"] for run in case["runs"].values()):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
