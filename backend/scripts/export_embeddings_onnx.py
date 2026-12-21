"""Export the pinned embeddings model to an int8 ONNX file for the API (I-16.12). Build stage only: needs torch,
transformers, onnx and onnxruntime (requirements-onnx-export.lock) and the model files from fetch_embeddings_model.py.

    python backend/scripts/export_embeddings_onnx.py MODEL_DIR OUT_DIR

The graph includes mean pooling and L2 normalisation, so the API gets unit vectors straight from onnxruntime. Weights
are quantised per channel (dynamic int8): 118 MB instead of 470 MB, mean cosine 0.995 to the torch vectors, and the
I-03.18 mapping sample keeps its top-1/top-3 (numbers in plans, I-16.12). OUT_DIR gets model.int8.onnx and sentencepiece.bpe.model (the API tokenises with sentencepiece).
"""
import os
import shutil
import sys
import tempfile


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    model_dir, out_dir = argv
    import torch
    from onnxruntime.quantization import QuantType, quantize_dynamic
    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    model = AutoModel.from_pretrained(model_dir, local_files_only=True).eval()

    class Pooled(torch.nn.Module):
        def __init__(self, inner):
            super().__init__()
            self.inner = inner

        def forward(self, input_ids, attention_mask):
            tokens = self.inner(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            mask = attention_mask.unsqueeze(-1).to(tokens.dtype)
            pooled = (tokens * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
            return torch.nn.functional.normalize(pooled, p=2, dim=1)

    sample = tokenizer(["hello world", "привет, как дела"], padding=True, return_tensors="pt")
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        fp32 = os.path.join(tmp, "model.onnx")
        torch.onnx.export(Pooled(model), (sample["input_ids"], sample["attention_mask"]), fp32,
                          input_names=["input_ids", "attention_mask"], output_names=["embedding"],
                          dynamic_axes={"input_ids": {0: "batch", 1: "seq"}, "attention_mask": {0: "batch", 1: "seq"},
                                        "embedding": {0: "batch"}}, opset_version=17, dynamo=False)
        quantize_dynamic(fp32, os.path.join(out_dir, "model.int8.onnx"), weight_type=QuantType.QInt8, per_channel=True)
    shutil.copy(os.path.join(model_dir, "sentencepiece.bpe.model"), os.path.join(out_dir, "sentencepiece.bpe.model"))
    print(f"{model_dir} → {out_dir}/model.int8.onnx")
    return 0


if __name__ == "__main__":
    sys.exit(main())
