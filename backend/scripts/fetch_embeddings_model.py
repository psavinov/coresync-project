"""Download the pinned embeddings model (I-03.18) into a directory: used by the worker image build, and locally for
backend/scripts/eval_custom_value_mapping.py. This is the only step that touches the network; the worker loads the
files with `local_files_only=True` and runs with HF_HUB_OFFLINE=1.

    python backend/scripts/fetch_embeddings_model.py /opt/models/paraphrase-multilingual-MiniLM-L12-v2
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestions.embeddings import MODEL_FILES, MODEL_NAME, MODEL_REVISION  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    from huggingface_hub import snapshot_download
    path = snapshot_download(MODEL_NAME, revision=MODEL_REVISION, allow_patterns=list(MODEL_FILES), local_dir=argv[0])
    missing = [f for f in MODEL_FILES if not (Path(path) / f).is_file()]
    if missing:
        print(f"missing after download: {missing}", file=sys.stderr)
        return 1
    print(f"{MODEL_NAME}@{MODEL_REVISION} → {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
