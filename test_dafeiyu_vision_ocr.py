import base64
import tempfile
import unittest
from pathlib import Path
import dafeiyu_vision_ocr as mod


class VisionOcrTest(unittest.TestCase):
    def test_build_request_data_url(self):
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2n1sAAAAASUVORK5CYII=")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.png"
            p.write_bytes(png)
            req = mod.build_vision_request(p, prompt="看图", max_side=64)
            url = req["messages"][0]["content"][1]["image_url"]["url"]
            self.assertTrue(url.startswith("data:image/png;base64,"))
            self.assertEqual(req["meta"]["source"], str(p))

    def test_requires_image(self):
        with self.assertRaises(ValueError):
            mod.build_vision_request()

    def test_url_input(self):
        req = mod.build_vision_request(image_url="https://example.com/a.png")
        self.assertEqual(req["messages"][0]["content"][1]["image_url"]["url"], "https://example.com/a.png")


if __name__ == "__main__":
    unittest.main()
