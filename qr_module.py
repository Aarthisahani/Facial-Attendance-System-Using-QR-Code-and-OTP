import qrcode
import base64
import io
import os
import hashlib
from datetime import datetime


class QRModule:
    def __init__(self):
        os.makedirs('data/qr_codes', exist_ok=True)

    def generate_qr(self, user_id, name, email):
        raw = f"{user_id}:{email}:{datetime.now().timestamp()}"
        token = hashlib.sha256(raw.encode()).hexdigest()[:20].upper()
        qr_data = f"FAT:{user_id}:{token}"

        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H,
                            box_size=12, border=4)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0a0a0f", back_color="white")

        img.save(os.path.join('data/qr_codes', f'{user_id}.png'))

        buf = io.BytesIO()
        img.save(buf, format='PNG')
        b64 = base64.b64encode(buf.getvalue()).decode()

        return {
            'token': qr_data,
            'qr_image': f'data:image/png;base64,{b64}'
        }

    def parse_qr(self, qr_data):
        try:
            parts = qr_data.strip().split(':')
            if len(parts) >= 3 and parts[0] == 'FAT':
                return {'user_id': parts[1], 'token': parts[2]}
        except Exception:
            pass
        return None
