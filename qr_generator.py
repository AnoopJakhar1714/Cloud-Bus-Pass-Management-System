"""
qr_generator.py
Generates a QR code that encodes a verification URL for a given bus pass.
Scanning it opens /verify/<pass_number>, which displays the pass details.
"""

import io
import logging
import qrcode
from qrcode.constants import ERROR_CORRECT_H

from config import get_config
from utils import upload_bytes_to_storage

Config = get_config()
logger = logging.getLogger(__name__)


def generate_qr_code_bytes(pass_number):
    """Returns PNG bytes of a QR code linking to the pass verification page."""
    verify_url = f"{Config.BASE_URL}/verify/{pass_number}"

    qr = qrcode.QRCode(
        version=1,
        error_correction=ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.read()


def generate_and_upload_qr(pass_number, uid):
    """Generates a QR code for the pass and uploads it to Firebase Storage."""
    qr_bytes = generate_qr_code_bytes(pass_number)
    filename = f"{pass_number}_qr.png"
    url = upload_bytes_to_storage(qr_bytes, "qrcodes", uid, filename, content_type="image/png")
    logger.info("QR code generated and uploaded for pass %s", pass_number)
    return url
