import base64
import importlib.util
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("upload", ROOT / "lambda/upload.py")
upload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upload)
SAMPLE = (ROOT / "examples/vendas.csv").read_bytes()


class UploadTests(unittest.TestCase):
    @patch.dict(os.environ, {"RAW_BUCKET": "bucket-ficticio"})
    def test_storage_preserves_original_bytes(self):
        for is_base64, body in [
            (False, SAMPLE.decode()),
            (True, base64.b64encode(SAMPLE).decode()),
        ]:
            with self.subTest(is_base64=is_base64), patch.object(upload, "_send_to_s3") as put:
                result = upload.lambda_handler({"body": body, "isBase64Encoded": is_base64}, None)
                self.assertEqual(result["statusCode"], 201)
                data = json.loads(result["body"])
                self.assertEqual(data["linhas"], 3)
                self.assertRegex(data["key"], r"^raw/vendas/\d{4}/\d{2}/\d{2}/[a-f0-9]{32}\.csv$")
                put.assert_called_once_with("bucket-ficticio", data["key"], SAMPLE)

    def test_invalid_files_never_reach_storage(self):
        for body in [
            "", "nome,quantidade,valor\nCaneta,1,2",
            "produto,quantidade,valor\n",
            "produto,quantidade,valor\nCaneta,1,NaN",
            "produto,quantidade,valor\nCaneta,0,2",
            "produto,quantidade,valor\nCaneta,abc,2",
        ]:
            with self.subTest(body=body), patch.object(upload, "_send_to_s3") as put:
                self.assertEqual(upload.lambda_handler({"body": body}, None)["statusCode"], 400)
                put.assert_not_called()

    def test_invalid_base64(self):
        self.assertEqual(upload.lambda_handler({"body": "*", "isBase64Encoded": True}, None)["statusCode"], 400)

    def test_size_limit(self):
        self.assertEqual(upload.lambda_handler({"body": "a" * (upload.MAX_BYTES + 1)}, None)["statusCode"], 413)

    @patch.dict(os.environ, {"RAW_BUCKET": "bucket-ficticio"})
    def test_storage_failure_does_not_expose_details(self):
        with patch.object(upload, "_send_to_s3", side_effect=RuntimeError("mock detail")), self.assertLogs(upload.LOGGER):
            result = upload.lambda_handler({"body": SAMPLE.decode()}, None)
        self.assertEqual(result["statusCode"], 500)
        self.assertNotIn("mock detail", result["body"])


if __name__ == "__main__":
    unittest.main()
