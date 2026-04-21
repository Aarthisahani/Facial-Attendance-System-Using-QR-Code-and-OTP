import random
import string
import time
import requests

class OTPModule:
    OTP_VALIDITY = 300
    FAST2SMS_API_KEY = "YAHAN_APNI_API_KEY_PASTE_KARO"

    def __init__(self):
        self._store = {}

    def generate_otp(self, user_id):
        otp = ''.join(random.choices(string.digits, k=6))
        expires = time.time() + self.OTP_VALIDITY
        self._store[user_id] = {'otp': otp, 'expires': expires}
        token = f"{user_id}|{otp}|{expires}"
        return {'otp': otp, 'token': token, 'expires_in': self.OTP_VALIDITY}

    def send_sms(self, phone, otp):
        try:
            response = requests.post(
                "https://www.fast2sms.com/dev/bulkV2",
                headers={
                    "authorization": self.FAST2SMS_API_KEY,
                    "Content-Type": "application/x-www-form-urlencoded"
                },
                data={
                    "route": "otp",
                    "variables_values": str(otp),
                    "flash": 0,
                    "numbers": str(phone)
                },
                timeout=10
            )
            result = response.json()
            print(f"[SMS] Response: {result}")
            return result.get('return', False)
        except Exception as e:
            print(f"[SMS Error] {e}")
            return False

    def verify_otp(self, token, entered):
        try:
            uid, stored_otp, exp = token.split('|')
            if time.time() > float(exp):
                return False, 'OTP expired. Please request a new one.'
            if entered.strip() == stored_otp:
                self._store.pop(uid, None)
                return True, 'OTP verified!'
            return False, 'Incorrect OTP. Try again.'
        except:
            return False, 'Invalid token.'