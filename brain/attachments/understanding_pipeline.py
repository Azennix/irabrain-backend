import base64
import hashlib
from uuid import uuid4

from brain.vision.models import VisionRequest


class AttachmentUnderstandingPipeline:
    """Turns image attachments into text. Calls vision_service.understand()."""

    def __init__(self, vision_service, cache=None, max_images: int = 3):
        self.vision_service = vision_service
        self.cache = cache
        self.max_images = max_images

    def _hash(self, image_bytes: bytes) -> str:
        return hashlib.sha256(image_bytes).hexdigest()[:32]

    def _to_bytes(self, content) -> bytes:
        if isinstance(content, bytes):
            return content
        if isinstance(content, str):
            if content.startswith("data:") and "," in content:
                content = content.split(",", 1)[1]
            try:
                return base64.b64decode(content)
            except Exception:
                return b""
        return b""

    def process(self, attachments, query: str = "", user_id: str = "",
                brain_tier: str = "", user_query: str = ""):
        if not attachments:
            return attachments

        final_query = query or user_query
        image_count = 0

        for att in attachments:
            if not isinstance(att, dict):
                continue

            att_type = str(att.get("type") or "")
            mime = str(att.get("mime_type") or "")
            name = str(att.get("name") or "").lower()

            is_image = (
                att_type == "image"
                or mime.startswith("image/")
                or name.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif"))
            )
            if not is_image:
                continue
            att.pop("thumbnail", None)   # never send the thumbnail to the LLM prompt

            raw = att.get("image_base64") or att.get("content")
            if not raw:
                print(f"[UNDERSTANDING SKIP] {name} - no image data")
                continue

            image_count += 1
            if image_count > self.max_images:
                att.pop("image_base64", None)
                att["content"] = "[Too many images - only the first ones were understood]"
                att["type"] = "text"
                continue

            image_bytes = self._to_bytes(raw)
            if not image_bytes:
                att.pop("image_base64", None)
                att["content"] = "[This image could not be read.]"
                att["type"] = "text"
                continue

            key = self._hash(image_bytes)
            if self.cache:
                cached = self.cache.get(key)
                if cached:
                    att.pop("image_base64", None)
                    att["content"] = cached
                    att["type"] = "text"
                    continue

            try:
                result = self.vision_service.understand(
                    VisionRequest(
                        user_id=str(user_id),
                        brain_tier=str(brain_tier),
                        image_bytes=image_bytes,
                        mime_type=att.get("mime_type") or "image/jpeg",
                        prompt=final_query,
                        request_id=str(uuid4()),
                    )
                )
                desc = result.text
            except PermissionError:
                att.pop("image_base64", None)
                att["content"] = "[Image understanding isn't included in your Brain tier.]"
                att["type"] = "text"
                continue
            except Exception as exc:
                print(f"[VISION ERROR] {type(exc).__name__}: {exc}")
                att["content"] = "[This image could not be analyzed.]"
                att["type"] = "text"
                continue

            text = f"[IMAGE UNDERSTOOD]:\n{desc}"
            if self.cache:
                self.cache.set(key, text)

            att.pop("image_base64", None)
            att["content"] = text
            att["type"] = "text"

        return attachments