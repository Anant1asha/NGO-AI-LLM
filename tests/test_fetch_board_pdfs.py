import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fetch_board_pdfs as fbp  # noqa: E402


class _FakeResponse:
    def __init__(self, payload: bytes):
        self._buf = io.BytesIO(payload)

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class TestFetchBoardPdfs(unittest.TestCase):
    def test_ncert_fallback_validates_pdf_header_and_rejects_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "pdfs"
            bad_opener = lambda req, timeout=20: _FakeResponse(b"<html>503 Service Unavailable</html>")
            res_bad = fbp.resolve_or_fetch_pdfs(
                [dest], dest, enable_drive=False, enable_ncert_fallback=True, max_ncert_fetch=1, opener=bad_opener
            )
            self.assertEqual(res_bad["pdf_count"], 0)

            good_opener = lambda req, timeout=20: _FakeResponse(b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n")
            res_good = fbp.resolve_or_fetch_pdfs(
                [dest], dest, enable_drive=False, enable_ncert_fallback=True, max_ncert_fetch=2, opener=good_opener
            )
            self.assertEqual(res_good["pdf_count"], 2)
            self.assertEqual(len(res_good["ncert_fetched"]), 2)
            self.assertTrue(Path(res_good["pdfs"][0]).exists())
            self.assertEqual(fbp.DEFAULT_DRIVE_FOLDER_ID, "1MLTXRMSxMdnODuNwbZ0TVZzmnwGV13it")

    def test_safe_extract_pdf_zip_flattens_nested_dirs_and_blocks_zipslip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nested_zip = tmp_path / "cemm1dd.zip"
            with zipfile.ZipFile(nested_zip, "w") as zf:
                zf.writestr("cemm1dd/cemm101.pdf", b"%PDF-1.4\n%%EOF\n")
                zf.writestr("cemm1dd/readme.txt", b"ignore me")
            out_dir = tmp_path / "cemm1dd"
            fbp._safe_extract_pdf_zip(nested_zip, out_dir)
            self.assertTrue((out_dir / "cemm101.pdf").exists())
            self.assertFalse((out_dir / "cemm1dd" / "cemm101.pdf").exists())
            self.assertFalse((out_dir / "readme.txt").exists())

            evil_zip = tmp_path / "evil.zip"
            with zipfile.ZipFile(evil_zip, "w") as zf:
                zf.writestr("../../evil.pdf", b"%PDF-1.4\n%%EOF\n")
            with self.assertRaises(ValueError):
                fbp._safe_extract_pdf_zip(evil_zip, tmp_path / "evil_out")


if __name__ == "__main__":
    unittest.main()
