import io
import logging
import httpx
import pdfplumber
from pypdf import PdfReader

from config import settings

logger = logging.getLogger(__name__)


def extract_text_from_pdf_url(pdf_url: str, max_pages: int = 15) -> str:
    """Verilen PDF URL'sini indirir ve metnini çıkarır."""
    if not pdf_url:
        return ""
    try:
        with httpx.Client(
            timeout=settings.request_timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": settings.user_agent},
        ) as client:
            resp = client.get(pdf_url)
            resp.raise_for_status()
            pdf_bytes = resp.content
    except Exception as exc:
        logger.warning("PDF indirilemedi (%s): %s", pdf_url, exc)
        return ""

    return extract_text_from_pdf_bytes(pdf_bytes, max_pages=max_pages)


def extract_text_from_pdf_bytes(pdf_bytes: bytes, max_pages: int = 15) -> str:
    """PDF byte içeriğinden önce pdfplumber, hata olursa pypdf ile metin çıkarır."""
    if not pdf_bytes:
        return ""

    try:
        chunks: list[str] = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages[:max_pages]:
                txt = page.extract_text() or ""
                if txt.strip():
                    chunks.append(txt.strip())
        if chunks:
            return "\n\n".join(chunks)
    except Exception as exc:
        logger.debug("pdfplumber başarısız, pypdf deneniyor: %s", exc)

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        chunks = []
        for page in reader.pages[:max_pages]:
            txt = page.extract_text() or ""
            if txt.strip():
                chunks.append(txt.strip())
        return "\n\n".join(chunks)
    except Exception as exc:
        logger.warning("pypdf ile metin çıkarılamadı: %s", exc)
        return ""
