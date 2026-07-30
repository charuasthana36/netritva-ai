"""Server-side replacement for the prototype's in-browser file parsing
(mammoth.js for .docx, pdf.js for .pdf, Claude vision for images).

Moving this server-side means WeWeb only ever has to upload the raw file —
it doesn't need to run any parsing library itself.
"""
from __future__ import annotations

import base64
import io

import anthropic

from app.config import settings


def extract_text(filename: str, content: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "txt":
        return content.decode("utf-8", errors="replace")

    if ext == "docx":
        return _extract_docx(content)

    if ext == "doc":
        raise ValueError("Legacy .doc files aren't supported — please save as .docx and re-upload.")

    if ext == "pdf":
        return _extract_pdf(content)

    if ext in {"jpg", "jpeg", "png"}:
        media_type = "image/png" if ext == "png" else "image/jpeg"
        return _extract_image(content, media_type)

    raise ValueError(f"Unsupported file type: .{ext or 'unknown'}")


def _extract_docx(content: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(content))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def _extract_pdf(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages)


def _extract_image(content: bytes, media_type: str) -> str:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    encoded = base64.b64encode(content).decode("utf-8")

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1000,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": encoded},
                    },
                    {
                        "type": "text",
                        "text": (
                            "Transcribe all text from this job description image exactly as "
                            "written, preserving structure and line breaks where sensible. "
                            "Return only the transcribed text — no commentary, no markdown formatting."
                        ),
                    },
                ],
            }
        ],
    )

    text_block = next((block for block in response.content if block.type == "text"), None)
    if text_block is None or not text_block.text.strip():
        raise ValueError("Could not read any text from this image.")
    return text_block.text.strip()
