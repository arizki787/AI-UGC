"""Credit-safe CLI to generate speech-to-video UGC clips via Kie.ai."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import mimetypes
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) KieUGCClient/1.0"
CREDIT_URL = "https://api.kie.ai/api/v1/chat/credit"
UPLOAD_URL = "https://kieai.redpandaai.co/api/file-stream-upload"
CREATE_TASK_URL = "https://api.kie.ai/api/v1/jobs/createTask"
RECORD_INFO_URL = "https://api.kie.ai/api/v1/jobs/recordInfo"

DEFAULT_PROMPT = (
    "A young male tech creator with wire-rimmed glasses sitting at a desk, "
    "holding a small wireless lavalier microphone near his chin and a pen in "
    "his other hand, speaking with a clear, composed, conversational delivery, "
    "natural facial expressions, accurate lip sync, subtle head nods, and "
    "steady handheld-style UGC framing."
)

CREDIT_RATES: dict[str, dict[str, float]] = {
    "infinitalk/from-audio": {"480p": 3.0, "720p": 12.0},
    "longcat/avatar-1-6": {"480p": 6.0, "720p": 12.0},
    "kling/ai-avatar-standard": {"480p": 10.1, "720p": 10.1},
    "omnihuman-2-0": {"720p": 14.0},
    "wan/2-2-a14b-speech-to-video-turbo": {"480p": 12.0, "580p": 18.0, "720p": 24.0},
}


def load_api_key(env_path: Path) -> str:
    """Load KIE_API_KEY from .env without printing or logging it."""
    if not env_path.exists():
        raise RuntimeError(f".env file not found at {env_path}")
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == "KIE_API_KEY":
            cleaned = value.strip()
            if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
                cleaned = cleaned[1:-1]
            if not cleaned:
                raise RuntimeError("KIE_API_KEY is empty in .env")
            return cleaned
    raise RuntimeError("KIE_API_KEY not found in .env")


def probe_audio_duration(audio_path: Path) -> float:
    """Return audio duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {audio_path}: {proc.stderr.strip()}")
    try:
        return float(proc.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"Unexpected ffprobe duration output: {proc.stdout!r}") from exc


def http_json(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: int = 60,
) -> dict:
    """Perform an HTTP request with User-Agent and decode JSON."""
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error calling {url}: {exc.reason}") from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON from {url}: {raw[:300]}") from exc


def get_credits(api_key: str) -> float:
    """Fetch remaining Kie.ai credit balance."""
    resp = http_json(
        CREDIT_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        },
    )
    if resp.get("code") != 200 or resp.get("data") is None:
        raise RuntimeError(f"Credit check failed: {resp}")
    return float(resp["data"])


def guess_mime(file_path: Path) -> str:
    """Determine explicit MIME type for common image/audio inputs."""
    ext = file_path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    if ext == ".mp3":
        return "audio/mpeg"
    if ext == ".wav":
        return "audio/wav"
    guessed, _ = mimetypes.guess_type(str(file_path))
    return guessed or "application/octet-stream"


def upload_file(api_key: str, file_path: Path, upload_path: str = "ugc/inputs") -> str:
    """Upload a local media file via multipart/form-data and return downloadUrl."""
    boundary = f"----KieBoundary{uuid.uuid4().hex}"
    mime_type = guess_mime(file_path)
    file_bytes = file_path.read_bytes()

    parts: list[bytes] = []
    for name, value in (("uploadPath", upload_path), ("fileName", file_path.name)):
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )

    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8")
        + file_bytes
        + f"\r\n--{boundary}--\r\n".encode("utf-8")
    )
    payload = b"".join(parts)

    resp = http_json(
        UPLOAD_URL,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        body=payload,
        timeout=120,
    )
    if resp.get("code") != 200 and not resp.get("success"):
        raise RuntimeError(f"Upload failed for {file_path.name}: {resp}")

    data = resp.get("data") or {}
    url = data.get("downloadUrl") or data.get("fileUrl")
    if not url:
        raise RuntimeError(f"Upload response missing downloadUrl: {resp}")
    return str(url)


def save_manifest(job_file: Path, manifest: dict) -> None:
    """Persist job manifest to disk."""
    job_file.parent.mkdir(parents=True, exist_ok=True)
    job_file.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def create_task(
    api_key: str,
    model: str,
    resolution: str,
    image_url: str,
    audio_url: str,
    prompt: str,
) -> str:
    """Submit a speech-to-video task and return its taskId."""
    if model == "kling/ai-avatar-standard":
        input_obj = {
            "image_url": image_url,
            "audio_url": audio_url,
            "prompt": prompt,
        }
    elif model == "omnihuman-2-0":
        input_obj = {
            "image_urls": [image_url],
            "audio_url": audio_url,
            "prompt": prompt,
        }
    else:
        input_obj = {
            "image_url": image_url,
            "audio_url": audio_url,
            "prompt": prompt,
            "resolution": resolution,
        }

    payload = json.dumps({"model": model, "input": input_obj}).encode("utf-8")
    resp = http_json(
        CREATE_TASK_URL,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        body=payload,
    )
    if resp.get("code") != 200:
        raise RuntimeError(f"createTask failed: {resp}")
    task_id = (resp.get("data") or {}).get("taskId")
    if not task_id:
        raise RuntimeError(f"createTask response missing taskId: {resp}")
    return str(task_id)


def download_binary(url: str, dest: Path) -> None:
    """Download a binary file using the required User-Agent header."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=180) as resp, dest.open("wb") as fh:
        shutil.copyfileobj(resp, fh)


def poll_until_done(
    api_key: str,
    task_id: str,
    job_file: Path,
    manifest: dict,
    *,
    poll_interval: int = 5,
    max_wait: int = 600,
) -> str:
    """Poll recordInfo until success or fail, updating the manifest on terminal states."""
    deadline = time.monotonic() + max_wait
    last_state = None
    query_url = f"{RECORD_INFO_URL}?{urllib.parse.urlencode({'taskId': task_id})}"

    while time.monotonic() < deadline:
        resp = http_json(
            query_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
            },
        )
        if resp.get("code") != 200:
            raise RuntimeError(f"recordInfo error: {resp}")

        data = resp.get("data") or {}
        state = str(data.get("state", "")).lower()
        if state != last_state:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Task {task_id} state: {state}")
            last_state = state

        if state == "success":
            raw_result = data.get("resultJson")
            if isinstance(raw_result, str):
                result_obj = json.loads(raw_result)
            elif isinstance(raw_result, dict):
                result_obj = raw_result
            else:
                raise RuntimeError(f"Unexpected resultJson format: {raw_result!r}")

            urls = result_obj.get("resultUrls") or []
            if not urls:
                raise RuntimeError(f"No resultUrls in task result: {result_obj}")
            video_url = str(urls[0])
            manifest["state"] = "success"
            manifest["result_url"] = video_url
            manifest["completed_at"] = datetime.now(timezone.utc).isoformat()
            save_manifest(job_file, manifest)
            return video_url

        if state == "fail":
            manifest["state"] = "fail"
            manifest["failCode"] = data.get("failCode")
            manifest["failMsg"] = data.get("failMsg")
            manifest["completed_at"] = datetime.now(timezone.utc).isoformat()
            save_manifest(job_file, manifest)
            raise RuntimeError(
                f"Task {task_id} failed (failCode={data.get('failCode')}, "
                f"failMsg={data.get('failMsg')})"
            )

        time.sleep(poll_interval)

    raise TimeoutError(f"Task {task_id} did not finish within {max_wait}s")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate speech-to-video UGC via Kie.ai")
    parser.add_argument("--image", default="practice-video-1/avatar-still.jpg")
    parser.add_argument("--audio", default="practice-video-1/hook-audio.mp3")
    parser.add_argument(
        "--model",
        default="infinitalk/from-audio",
        choices=list(CREDIT_RATES.keys()),
    )
    parser.add_argument("--resolution", default="480p", choices=["480p", "580p", "720p"])
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--output", default="practice-video-1/hook-talking-head-480p.mp4")
    parser.add_argument("--backup", default="AGC-vid-res/practice-video-1-hook-480p.mp4")
    parser.add_argument("--job-file", default="practice-video-1/kie-job-hook-480p.json")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force-new", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(__file__).resolve().parent.parent
    image_path = (workspace / args.image).resolve()
    audio_path = (workspace / args.audio).resolve()
    output_path = (workspace / args.output).resolve()
    backup_path = (workspace / args.backup).resolve() if args.backup else None
    job_file = (workspace / args.job_file).resolve()

    if not image_path.exists():
        print(f"ERROR: Image file not found: {image_path}", file=sys.stderr)
        return 1
    if not audio_path.exists():
        print(f"ERROR: Audio file not found: {audio_path}", file=sys.stderr)
        return 1

    model_rates = CREDIT_RATES[args.model]
    if args.resolution not in model_rates:
        print(
            f"ERROR: Resolution {args.resolution} is not supported for {args.model} "
            f"(supported: {list(model_rates.keys())})",
            file=sys.stderr,
        )
        return 1

    duration_sec = probe_audio_duration(audio_path)
    if args.model == "infinitalk/from-audio" and duration_sec > 15.0:
        print(
            f"ERROR: Audio duration {duration_sec:.3f}s exceeds infinitalk/from-audio 15.0s limit.",
            file=sys.stderr,
        )
        return 1

    rate = model_rates[args.resolution]
    estimated_credits = round(math.ceil(duration_sec) * rate, 2)

    api_key = load_api_key(workspace / ".env")
    credits_before = get_credits(api_key)

    print(f"Model:             {args.model} ({args.resolution})")
    print(f"Image:             {image_path.name}")
    print(f"Audio:             {audio_path.name} ({duration_sec:.3f}s)")
    print(f"Estimated credits: ~{estimated_credits}")
    print(f"Credits available: {credits_before}")

    if credits_before < estimated_credits:
        print(
            f"ERROR: Insufficient credits ({credits_before} < {estimated_credits}).",
            file=sys.stderr,
        )
        return 1

    if args.dry_run:
        print("Dry-run complete. No files uploaded and 0 credits spent.")
        return 0

    manifest: dict = {}
    task_id: str | None = None
    if job_file.exists() and not args.force_new:
        existing = json.loads(job_file.read_text(encoding="utf-8"))
        if existing.get("taskId") and str(existing.get("state", "")).lower() != "fail":
            manifest = existing
            task_id = str(existing["taskId"])
            print(f"Resuming existing taskId from {job_file.name}: {task_id}")

    if not task_id:
        print("Uploading image and audio to Kie.ai temporary storage...")
        image_url = upload_file(api_key, image_path)
        audio_url = upload_file(api_key, audio_path)
        print("Submitting speech-to-video task...")
        task_id = create_task(
            api_key,
            args.model,
            args.resolution,
            image_url,
            audio_url,
            args.prompt,
        )
        manifest = {
            "taskId": task_id,
            "model": args.model,
            "resolution": args.resolution,
            "image_url": image_url,
            "audio_url": audio_url,
            "prompt": args.prompt,
            "credits_before": credits_before,
            "state": "submitted",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_manifest(job_file, manifest)
        print(f"Task submitted and saved to {job_file.name}: {task_id}")

    try:
        video_url = poll_until_done(api_key, task_id, job_file, manifest)
    except Exception as exc:
        credits_after = get_credits(api_key)
        print(f"ERROR: {exc}", file=sys.stderr)
        print(f"Credits remaining: {credits_after}")
        return 1

    print(f"Downloading video to {output_path}...")
    download_binary(video_url, output_path)
    if backup_path:
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output_path, backup_path)
        print(f"Backup copied to {backup_path}")

    credits_after = get_credits(api_key)
    ref_before = float(manifest.get("credits_before", credits_before))
    credits_spent = round(ref_before - credits_after, 2)
    manifest["credits_after"] = credits_after
    manifest["credits_spent"] = credits_spent
    save_manifest(job_file, manifest)

    print(f"Done! Output: {output_path}")
    print(f"Credits spent: {credits_spent} | Remaining: {credits_after}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
