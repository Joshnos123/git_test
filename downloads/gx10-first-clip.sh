#!/usr/bin/env bash
# Standalone local inference check for the home GX10.
set -Eeuo pipefail
trap 'echo "STOPPED: see the error immediately above." >&2' ERR
root="$HOME/Videos/Private-AI-Studio"
image=nvcr.io/nvidia/pytorch:25.11-py3
profile=preview
case "${1:-}" in
    "") ;;
    --quality) profile=quality ;;
    --ski-reference)
        profile=reference
        reference=${2:-}
        if [[ -z "$reference" ]]; then
            if command -v zenity >/dev/null; then
                reference="$(zenity --file-selection --title='Choose a still of the fox on skis' --file-filter='Images | *.jpg *.jpeg *.png *.webp *.JPG *.JPEG *.PNG *.WEBP')" || { echo "No image selected."; exit 0; }
            else
                read -erp "Path to your skiing fox image: " reference
            fi
        fi
        [[ -f "$reference" && -r "$reference" ]] || { echo "STOPPED: image cannot be read."; exit 1; }
        ;;
    *) echo "Usage: gx10-first-clip.sh [--quality | --ski-reference [IMAGE]]" >&2; exit 2 ;;
esac
mkdir -p "$root"
exec 9>"$root/.wan-test.lock"
flock -n 9 || { echo "STOPPED: another test is running."; exit 1; }
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "STOPPED: ffmpeg and ffprobe are required."; exit 1; }
docker_cmd=(docker)
if ! docker info >/dev/null 2>&1; then docker_cmd=(sudo docker); fi
image_id="$("${docker_cmd[@]}" image inspect "$image" --format '{{.Id}}')"
run=("${docker_cmd[@]}" run --rm --gpus all --user "$(id -u):$(id -g)" -e HOME=/work -e HF_HOME=/work/cache -e HF_HUB_DISABLE_TELEMETRY=1 -v "$root:/work" -w /work)
echo "Wan 2.2 TI2V-5B local render test. Model license: Apache 2.0."
if [[ -s "$root/wan5b-receipt.json" && -f "$root/wan5b-env/pyvenv.cfg" ]]; then
    echo "Retrying with your existing runtime and model. Checking the saved file hashes locally."
    python3 - "$root" <<'PYVERIFY'
from hashlib import file_digest
from pathlib import Path
import json
import sys

root = Path(sys.argv[1])
receipt = json.loads((root / "wan5b-receipt.json").read_text())
if (receipt["repo"] != "Wan-AI/Wan2.2-TI2V-5B-Diffusers" or
        receipt["revision"] != "b8fff7315c768468a5333511427288870b2e9635" or
        "model_index.json" not in receipt["sha256"]):
    raise ValueError("The saved model receipt does not match this test.")
for name, expected in receipt["sha256"].items():
    with (root / "wan5b-model" / name).open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Model verification failed: {name}")
PYVERIFY
else
echo "The model repository is about 34 GB. The first run also installs Python dependencies in the test folder."
read -rp "Download verified model files and render a silent preview? [y/N] " answer
[[ "$answer" == [Yy] ]] || { echo "Canceled."; exit 0; }
"${run[@]}" --entrypoint bash "$image_id" -ec '
python -m venv --system-site-packages /work/wan5b-env
/work/wan5b-env/bin/python -m pip install --disable-pip-version-check diffusers==0.35.2 transformers==4.55.4 accelerate==1.10.1 huggingface-hub==0.34.4 sentencepiece==0.2.1 ftfy==6.3.1 protobuf==5.29.5
'
"${run[@]}" -i --entrypoint /work/wan5b-env/bin/python "$image_id" -u - <<'PY'
from hashlib import sha1, sha256
from pathlib import Path
from shutil import disk_usage
from huggingface_hub import HfApi, hf_hub_download
import json

repo = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
revision = "b8fff7315c768468a5333511427288870b2e9635"
info = HfApi().model_info(repo, revision=revision, files_metadata=True)
if info.sha != revision:
    raise ValueError("Unexpected model revision")
folders = {"scheduler", "text_encoder", "tokenizer", "transformer", "vae"}
entries = [f for f in info.siblings if f.rfilename == "model_index.json" or
           (f.rfilename.split("/")[0] in folders and f.rfilename.endswith((".json", ".model", ".safetensors", ".txt")))]
if not entries or not any(f.rfilename.endswith(".safetensors") for f in entries):
    raise ValueError("Incomplete model metadata")
dest = Path("/work/wan5b-model")
dest.mkdir(exist_ok=True)
needed = sum(f.size for f in entries if not (dest / f.rfilename).is_file())
if disk_usage(dest).free < needed * 1.2 + 2**30:
    raise OSError("Insufficient space for download and working files")
print(f"Verifying {len(entries)} model files ({sum(f.size for f in entries)/1e9:.1f} GB)")
receipt = {}
for f in entries:
    if f.rfilename.endswith(".safetensors") and not (f.lfs and f.lfs.sha256):
        raise ValueError("Missing published weight SHA-256")
    path = Path(hf_hub_download(repo, f.rfilename, revision=revision, local_dir=dest))
    if path.stat().st_size != f.size:
        raise ValueError(f"Size mismatch: {f.rfilename}")
    digest = sha256()
    git = sha1(f"blob {f.size}\0".encode()) if not f.lfs else None
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 << 20), b""):
            digest.update(block)
            if git: git.update(block)
    if (f.lfs and digest.hexdigest() != f.lfs.sha256) or (git and git.hexdigest() != f.blob_id):
        raise ValueError(f"Hash mismatch: {f.rfilename}")
    receipt[f.rfilename] = digest.hexdigest()
Path("/work/wan5b-receipt.json").write_text(json.dumps({"repo":repo,"revision":revision,"sha256":receipt}, indent=2))
PY
fi
prefix=wan-test
expected_frames=25
if [[ "$profile" != preview ]]; then
    prefix=wan-quality
    expected_frames=121
    echo "Quality comparison: 1280x704, 121 frames, 24 fps, 50 sampling steps."
fi
[[ "$profile" != reference ]] || prefix=wan-reference
work="$(mktemp -d "$root/$prefix-XXXXXXXX")"
if [[ "$profile" == reference ]]; then
    cp -- "$reference" "$work/reference-image"
fi
name="$(basename "$work")"
"${run[@]}" --network none -e HF_HUB_OFFLINE=1 -e "SHOT=$name" -e "PROFILE=$profile" -i --entrypoint /work/wan5b-env/bin/python "$image_id" -u - <<'PY'
from pathlib import Path
import os
import torch
from diffusers import AutoencoderKLWan, WanPipeline
model = "/work/wan5b-model"
print("Rendering on", torch.cuda.get_device_name())
vae = AutoencoderKLWan.from_pretrained(model, subfolder="vae", torch_dtype=torch.float32)
# In Diffusers 0.35.2 the tiled path omits first_chunk for the first latent.
# Use the default full-frame decoder for both profiles.
if vae.use_tiling:
    raise RuntimeError("This preview requires full-frame decoding.")
profile = os.environ["PROFILE"]
width, height, count, steps = (640, 352, 25, 16) if profile == "preview" else (1280, 704, 121, 50)
options = {}
prompt = "A small red fox skiing downhill in fresh snow, side view, smooth tracking shot, morning light."
if profile == "reference":
    from PIL import Image, ImageOps
    from diffusers import WanImageToVideoPipeline

    with Image.open(Path(os.environ["SHOT"]) / "reference-image") as source:
        frame = ImageOps.exif_transpose(source).convert("RGB")
    # Keep both ski tips and tails in frame; align dimensions to the model's 32-pixel grid.
    scale = (width * height / (frame.width * frame.height)) ** 0.5
    width = max(32, round(frame.width * scale / 32) * 32)
    height = max(32, round(frame.height * scale / 32) * 32)
    options["image"] = ImageOps.fit(frame, (width, height), method=Image.Resampling.LANCZOS)
    pipe = WanImageToVideoPipeline.from_pretrained(
        model, vae=vae, image_encoder=None, image_processor=None, expand_timesteps=True,
        torch_dtype=torch.bfloat16, local_files_only=True,
    )
    prompt = ("One continuous full-body tracking shot. The fox from the first frame glides downhill "
              "with knees flexed, both boots fixed to parallel skis. The fox leans onto the ski edges "
              "and carves one wide turn. A small fan of powder trails the tails. The camera tracks "
              "alongside, keeping the fox and both skis visible throughout.")
    options["negative_prompt"] = "running gait, galloping on four paws, stepping out of bindings, extra limbs, disappearing skis"
else:
    pipe = WanPipeline.from_pretrained(model, vae=vae, torch_dtype=torch.bfloat16)
pipe.to("cuda")
frames = pipe(prompt=prompt, **options,
              width=width, height=height, num_frames=count, num_inference_steps=steps, guidance_scale=5.0,
              generator=torch.Generator("cpu").manual_seed(42), output_type="pil").frames[0]
if len(frames) != count: raise ValueError("Unexpected frame count")
for i, frame in enumerate(frames):
    frame.save(Path(os.environ["SHOT"]) / f"{i:03}.png")
PY
output="$work/preview.mp4"
codec=(-c:v libx264 -pix_fmt yuv420p -movflags +faststart)
if [[ "$profile" != preview ]]; then
    output="$work/quality.webm"
    codec=(-c:v libvpx-vp9 -pix_fmt yuv420p -crf 15 -b:v 0 -row-mt 1)
fi
ffmpeg -v error -framerate 24 -i "$work/%03d.png" -frames:v "$expected_frames" "${codec[@]}" "$output"
frames="$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$output")"
[[ "$frames" == "$expected_frames" ]] || { echo "STOPPED: preview frame count check failed."; exit 1; }
echo "PASS: $output"
if [[ "$profile" != preview ]] && command -v firefox >/dev/null; then
    firefox --new-tab "$output" >/dev/null 2>&1 || true
    exit 0
fi
if command -v xdg-open >/dev/null; then xdg-open "$output" >/dev/null 2>&1 || true; fi
