"""Download V-JEPA 2 (1.5 GB, MIT licence, by Meta), which hiding detection needs."""
from huggingface_hub import snapshot_download

from action_model import VIDEO_MODEL

if __name__ == "__main__":
    print("Downloading V-JEPA 2 (1.5 GB) to", VIDEO_MODEL)
    snapshot_download("facebook/vjepa2-vitl-fpc16-256-ssv2", local_dir=VIDEO_MODEL,
                      revision="main", allow_patterns=["*.json", "*.safetensors", "README.md"])
    print("Done.")
