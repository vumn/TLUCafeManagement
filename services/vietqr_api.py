import base64
import io
import threading
from typing import Callable
import customtkinter as ctk
import requests
from PIL import Image


class VietQRService:
    """Dịch vụ gọi API chính thức của VietQR (https://api.vietqr.io/v2/generate) để lấy ảnh QR."""

    API_URL = "https://api.vietqr.io/v2/generate"

    # Cấu hình tài khoản ngân hàng nhận tiền của Căng-tin (có thể thay đổi theo thực tế)
    DEFAULT_ACQ_ID = 970422  # Mã BIN ngân hàng (970422 = MB Bank, 970436 = Vietcombank, 970415 = VietinBank)
    DEFAULT_BANK_SHORT = "MB Bank"
    DEFAULT_ACCOUNT_NO = "0386512345"
    DEFAULT_ACCOUNT_NAME = "TLU CAFE"
    DEFAULT_TEMPLATE = "compact"  # 'compact', 'compact2', hoặc 'qr_only'

    def __init__(
        self,
        acq_id: int = DEFAULT_ACQ_ID,
        bank_short: str = DEFAULT_BANK_SHORT,
        account_no: str = DEFAULT_ACCOUNT_NO,
        account_name: str = DEFAULT_ACCOUNT_NAME,
        template: str = DEFAULT_TEMPLATE,
    ):
        self.acq_id = acq_id
        self.bank_short = bank_short
        self.account_no = account_no
        self.account_name = account_name
        self.template = template
        self._cache: dict[tuple[str, int, int], ctk.CTkImage] = {}

    def get_cached_qr(self, order_code: str, amount: int, target_width: int = 180) -> ctk.CTkImage | None:
        return self._cache.get((order_code, int(amount), target_width))

    def generate_qr_image(self, order_code: str, amount: int, target_width: int = 180) -> ctk.CTkImage:
        """Gọi đồng bộ POST /v2/generate tới VietQR API và trả về CTkImage."""
        cache_key = (order_code, int(amount), target_width)
        if cache_key in self._cache:
            return self._cache[cache_key]

        payload = {
            "accountNo": self.account_no,
            "accountName": self.account_name,
            "acqId": self.acq_id,
            "amount": max(0, int(round(amount))),
            "addInfo": order_code,
            "format": "text",
            "template": self.template,
        }

        resp = requests.post(self.API_URL, json=payload, timeout=10)
        resp.raise_for_status()
        body = resp.json()

        if body.get("code") != "00" or not body.get("data") or not body["data"].get("qrDataURL"):
            desc = body.get("desc", "Phản hồi không hợp lệ từ VietQR API")
            raise RuntimeError(f"VietQR API lỗi: {desc}")

        data_url: str = body["data"]["qrDataURL"]
        b64_part = data_url.split(",", 1)[1] if "," in data_url else data_url
        raw_bytes = base64.b64decode(b64_part)

        pil_img = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
        orig_w, orig_h = pil_img.size
        target_height = max(1, int(round(target_width * orig_h / orig_w)))

        ctk_img = ctk.CTkImage(
            light_image=pil_img,
            dark_image=pil_img,
            size=(target_width, target_height),
        )
        self._cache[cache_key] = ctk_img
        return ctk_img

    def fetch_qr_async(
        self,
        widget: ctk.CTkBaseClass,
        order_code: str,
        amount: int,
        target_width: int,
        on_success: Callable[[ctk.CTkImage], None],
        on_error: Callable[[str], None],
    ):
        """Tải mã VietQR trên luồng nền để giao diện không bị đơ khi chờ mạng."""
        cached = self.get_cached_qr(order_code, amount, target_width)
        if cached is not None:
            on_success(cached)
            return

        def worker():
            try:
                img = self.generate_qr_image(order_code=order_code, amount=amount, target_width=target_width)
                try:
                    widget.after(0, lambda: widget.winfo_exists() and on_success(img))
                except Exception:
                    pass
            except Exception as exc:
                err_msg = str(exc)
                try:
                    widget.after(0, lambda: widget.winfo_exists() and on_error(err_msg))
                except Exception:
                    pass

        threading.Thread(target=worker, daemon=True).start()


vietqr_service = VietQRService()

