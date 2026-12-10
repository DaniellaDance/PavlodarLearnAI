import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bench import report


class ModelReportTests(unittest.TestCase):
    def test_hf_report_identifies_merged_model_without_claiming_base_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            model_dir = Path(directory) / "qwen35-tutor-merged"
            model_dir.mkdir()
            (model_dir / "config.json").write_text("{}", encoding="utf-8")
            (model_dir / "model.safetensors").write_bytes(b"weights")

            with patch.dict(os.environ, {
                "TUTOR_BACKEND": "hf",
                "MODEL_ID": str(model_dir),
            }), patch.object(report, "MODEL", model_dir / "model.gguf"):
                lines = report.model_info(None)

        joined = "\n".join(lines)
        self.assertIn("Загруженная HF-модель", joined)
        self.assertIn("HF-файлы весов", joined)
        self.assertIn("config.json присутствует", joined)
        self.assertIn("это не означает, что HF-бенч использовал базовую модель", joined)
        self.assertNotIn("контейнер использует базовую модель из образа", joined)

    def test_llamacpp_without_team_gguf_reports_container_fallback(self):
        with patch.dict(os.environ, {"TUTOR_BACKEND": "llamacpp"}, clear=True), \
             patch.object(report, "MODEL", Path("/definitely/missing/model.gguf")):
            lines = report.model_info(None)

        self.assertIn(
            "| GGUF для Docker | нет `models/model.gguf`; контейнер использует базовую модель из образа |",
            lines,
        )

    def test_rule_backend_does_not_claim_a_model_was_loaded(self):
        with patch.dict(os.environ, {"TUTOR_BACKEND": "rule"}, clear=True), \
             patch.object(report, "MODEL", Path("/definitely/missing/model.gguf")):
            lines = report.model_info(None)

        self.assertIn(
            "| GGUF для Docker | отсутствует; выбранный режим не подтверждает использование GGUF |",
            lines,
        )


if __name__ == "__main__":
    unittest.main()
