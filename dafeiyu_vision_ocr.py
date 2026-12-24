"""Build vision/OCR request payloads from local images (stdlib; Pillow optional)."""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
from pathlib import Path

DEFAULT_PROMPT = "请描述这张图片的内容；如果图中有文字，请进行 OCR 并保留原文。"


def guess_mime(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0]
    return mime or "image/png"


def prepare_image_bytes(path: str | Path, max_side: int = 1024) -> tuple[bytes, str, dict]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    mime = guess_mime(p)
    meta = {"source": str(p), "max_side": max_side, "resized": False}
    try:
        from PIL import Image  # optional
        import io
        im = Image.open(p)
        meta["width"], meta["height"] = im.size
        if max(im.size) > max_side:
            im = im.copy()
            im.thumbnail((max_side, max_side))
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            meta.update(width=im.width, height=im.height, resized=True, mime="image/png")
            return buf.getvalue(), "image/png", meta
    except ImportError:
        pass
    return p.read_bytes(), mime, meta


def build_vision_request(image_path: str | Path | None = None, prompt: str = DEFAULT_PROMPT,
                         image_url: str | None = None, max_side: int = 1024) -> dict:
    if image_path:
        data, mime, meta = prepare_image_bytes(image_path, max_side)
        url = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
    elif image_url:
        url, meta = image_url, {"source": image_url}
    else:
        raise ValueError("image_path or image_url is required")
    return {"messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
                                                       {"type": "image_url", "image_url": {"url": url}}]}],
            "meta": meta}


def ocr_with_tesseract(image_path: str | Path) -> str:
    try:
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore
    except ImportError as e:
        raise RuntimeError("OCR 需要安装 pillow 与 pytesseract（以及系统 tesseract）") from e
    return pytesseract.image_to_string(Image.open(image_path), lang="chi_sim+eng")


def _tiny_png() -> bytes:
    return base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2n1sAAAAASUVORK5CYII=")


def demo() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "sample.png"
        p.write_bytes(_tiny_png())
        req = build_vision_request(p, prompt="图里有什么？", max_side=64)
        content = req["messages"][0]["content"]
        print("prompt:", content[0]["text"])
        print("image prefix:", content[1]["image_url"]["url"][:30])
        print("meta:", req["meta"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="dafeiyu vision/OCR payload builder")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("pack"); p.add_argument("image"); p.add_argument("--prompt", default=DEFAULT_PROMPT); p.add_argument("--max-side", type=int, default=1024)
    o = sub.add_parser("ocr"); o.add_argument("image")
    sub.add_parser("demo")
    args = ap.parse_args(argv)
    if args.cmd == "pack":
        req = build_vision_request(args.image, args.prompt, max_side=args.max_side)
        print(json.dumps({"meta": req["meta"], "prompt": req["messages"][0]["content"][0]["text"]}, ensure_ascii=False, indent=2))
    elif args.cmd == "ocr":
        print(ocr_with_tesseract(args.image))
    else:
        demo()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
