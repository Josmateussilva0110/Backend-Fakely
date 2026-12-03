from pathlib import Path

from app.ml import entailment_model


def test_downloads_config_tokenizer_and_model_at_pinned_revision(monkeypatch, tmp_path):
    calls = []

    def fake_download(repo, filename, revision, cache_dir):
        calls.append((repo, filename, revision, cache_dir))
        return str(tmp_path / filename)

    monkeypatch.setattr(entailment_model, "hf_hub_download", fake_download)
    files = entailment_model.download_model_files("org/model", "abc123", "onnx/model.onnx", tmp_path)

    assert set(files) == {"config.json", "tokenizer.json", "onnx/model.onnx"}
    assert files["onnx/model.onnx"] == Path(tmp_path / "onnx/model.onnx")
    assert {(repo, revision) for repo, _, revision, _ in calls} == {("org/model", "abc123")}
