"""
pdf_generator.py
Builds a professional-looking bus-pass PDF using ReportLab, embedding the
student's photo, the pass QR code, and pass metadata. Uploads the resulting
PDF to Firebase Storage and returns its public URL.
"""

import io
import logging
import requests
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

from utils import upload_bytes_to_storage, format_date

logger = logging.getLogger(__name__)

PASS_WIDTH = 140 * mm
PASS_HEIGHT = 90 * mm


def _fetch_image(url):
    """Download an image from a public URL and return an ImageReader, or None."""
    if not url:
        return None
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return ImageReader(io.BytesIO(resp.content))
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not fetch image %s: %s", url, exc)
        return None


def generate_pass_pdf_bytes(pass_data):
    """Builds the PDF bus pass and returns raw bytes."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape((PASS_WIDTH, PASS_HEIGHT)))
    width, height = landscape((PASS_WIDTH, PASS_HEIGHT))

    # Background
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, 0, width, height, fill=1, stroke=0)

    # Header band
    c.setFillColor(colors.HexColor("#2563eb"))
    c.rect(0, height - 18 * mm, width, 18 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(6 * mm, height - 12 * mm, "CLOUD BUS PASS MANAGEMENT SYSTEM")
    c.setFont("Helvetica", 8)
    c.drawString(6 * mm, height - 16.5 * mm, "Official Student Bus Pass")

    # Photo
    photo = _fetch_image(pass_data.get("photo_url"))
    photo_x, photo_y, photo_w, photo_h = 6 * mm, height - 55 * mm, 28 * mm, 34 * mm
    c.setFillColor(colors.white)
    c.roundRect(photo_x, photo_y, photo_w, photo_h, 2, fill=1, stroke=0)
    if photo:
        c.drawImage(photo, photo_x + 1 * mm, photo_y + 1 * mm, photo_w - 2 * mm, photo_h - 2 * mm,
                     preserveAspectRatio=True, mask="auto")

    # QR Code
    qr = _fetch_image(pass_data.get("qr_code_url"))
    qr_x, qr_y, qr_size = width - 32 * mm, 8 * mm, 24 * mm
    c.setFillColor(colors.white)
    c.roundRect(qr_x, qr_y, qr_size, qr_size, 2, fill=1, stroke=0)
    if qr:
        c.drawImage(qr, qr_x + 1 * mm, qr_y + 1 * mm, qr_size - 2 * mm, qr_size - 2 * mm)

    # Details
    text_x = 40 * mm
    text_y = height - 26 * mm
    line_height = 6.2 * mm

    fields = [
        ("Name", pass_data.get("full_name", "")),
        ("Pass No.", pass_data.get("pass_number", "")),
        ("College", pass_data.get("college", "")),
        ("Route", pass_data.get("route", "")),
        ("From \u2192 To", f"{pass_data.get('source', '')} \u2192 {pass_data.get('destination', '')}"),
        ("Issue Date", format_date(pass_data.get("issue_date", ""))),
        ("Valid Till", format_date(pass_data.get("expiry_date", ""))),
    ]

    for label, value in fields:
        c.setFont("Helvetica-Bold", 8.5)
        c.setFillColor(colors.HexColor("#93c5fd"))
        c.drawString(text_x, text_y, f"{label}:")
        c.setFont("Helvetica", 8.5)
        c.setFillColor(colors.white)
        c.drawString(text_x + 22 * mm, text_y, str(value))
        text_y -= line_height

    # Footer
    c.setFont("Helvetica-Oblique", 6.5)
    c.setFillColor(colors.HexColor("#94a3b8"))
    c.drawString(6 * mm, 4 * mm, "This pass is non-transferable. Scan QR to verify authenticity.")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()


def generate_and_upload_pass_pdf(pass_data):
    pdf_bytes = generate_pass_pdf_bytes(pass_data)
    filename = f"{pass_data.get('pass_number')}.pdf"
    url = upload_bytes_to_storage(
        pdf_bytes, "pdfs", pass_data.get("uid"), filename, content_type="application/pdf"
    )
    logger.info("Bus pass PDF generated and uploaded: %s", filename)
    return url
