import html
import os
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path


def _format_vnd(amount: int | float) -> str:
    return f"{int(round(amount)):,}".replace(",", ".") + "đ"


class InvoiceService:
    """Dịch vụ tạo hóa đơn (HTML chuẩn khổ in nhiệt 80mm / A5 và TXT) và gửi lệnh in."""

    DEFAULT_SHOP_NAME = "TLU Cafe"
    DEFAULT_SHOP_SUB = "Quản lý bán hàng"

    def __init__(self, output_dir: Path | None = None):
        if output_dir is None:
            output_dir = Path(tempfile.gettempdir()) / "canteen_manager_invoices"
        self.output_dir = output_dir

    def format_receipt_text(self, order: dict, shop_name: str = DEFAULT_SHOP_NAME) -> str:
        """Tạo nội dung hóa đơn dạng text phẳng để xem trước hoặc lưu .txt."""
        width = 44
        sep = "-" * width
        eq = "=" * width
        lines = [
            shop_name.center(width),
            "HÓA ĐƠN BÁN HÀNG".center(width),
            eq,
            f"Mã đơn     : {order['code']}",
            f"Thời gian  : {order.get('time', datetime.now().strftime('%H:%M'))}, {order.get('date', datetime.now().strftime('%d/%m/%Y'))}",
            f"Thu ngân   : {order.get('staff_name', 'Nhân viên')}",
            f"Thanh toán : {order.get('payment_method', 'Tiền mặt')}",
            f"Trạng thái : {order.get('status', 'Đã thanh toán')}",
            sep,
            f"{'Tên món':<22}{'SL':>4}{'Thành tiền':>18}",
            sep,
        ]
        for item in order.get("items", []):
            name = str(item["name"])
            qty = int(item["qty"])
            subtotal = _format_vnd(qty * int(item["price"]))
            if len(name) > 21:
                lines.append(name)
                lines.append(f"{'':<22}{qty:>4}{subtotal:>18}")
            else:
                lines.append(f"{name:<22}{qty:>4}{subtotal:>18}")

        lines.extend(
            [
                sep,
                f"{'TỔNG CỘNG':<20}{_format_vnd(order.get('total', 0)):>24}",
                eq,
                "Cảm ơn quý khách & Hẹn gặp lại!".center(width),
            ]
        )
        return "\n".join(lines)

    def render_html(self, order: dict, shop_name: str = DEFAULT_SHOP_NAME, auto_print: bool = True) -> str:
        """Tạo tài liệu HTML hóa đơn tối ưu cho in ấn (máy in hóa đơn 80mm hoặc A4/PDF)."""
        code = html.escape(str(order["code"]))
        time_str = html.escape(str(order.get("time", datetime.now().strftime("%H:%M"))))
        date_str = html.escape(str(order.get("date", datetime.now().strftime("%d/%m/%Y"))))
        staff = html.escape(str(order.get("staff_name", "Nhân viên")))
        pay_method = html.escape(str(order.get("payment_method", "Tiền mặt")))
        status = html.escape(str(order.get("status", "Đã thanh toán")))
        total_fmt = html.escape(_format_vnd(order.get("total", 0)))
        printed_at = datetime.now().strftime("%H:%M:%S %d/%m/%Y")

        rows_html = []
        for idx, item in enumerate(order.get("items", []), start=1):
            iname = html.escape(str(item["name"]))
            qty = int(item["qty"])
            unit_p = html.escape(_format_vnd(item["price"]))
            sub_p = html.escape(_format_vnd(qty * int(item["price"])))
            rows_html.append(
                f"<tr>"
                f"<td class='c'>{idx}</td>"
                f"<td>{iname}</td>"
                f"<td class='c'>{qty}</td>"
                f"<td class='r'>{unit_p}</td>"
                f"<td class='r b'>{sub_p}</td>"
                f"</tr>"
            )

        auto_script = "<script>window.addEventListener('load', function(){ setTimeout(function(){ window.print(); }, 250); });</script>" if auto_print else ""

        return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Hóa đơn {code} – {html.escape(shop_name)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    background: #F4F8FD;
    color: #12304F;
    margin: 0;
    padding: 24px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}
  .toolbar {{
    margin-bottom: 16px;
    display: flex;
    gap: 10px;
  }}
  .btn {{
    padding: 10px 20px;
    border-radius: 8px;
    border: 0;
    background: #1F6FC9;
    color: #fff;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
  }}
  .btn:hover {{ background: #1859A3; }}
  .receipt {{
    width: 400px;
    max-width: 100%;
    background: #fff;
    border: 1px solid #D3E6FA;
    border-radius: 12px;
    padding: 24px;
    box-shadow: 0 4px 16px rgba(18, 48, 79, 0.08);
  }}
  .header {{ text-align: center; border-bottom: 2px dashed #BBD7F5; padding-bottom: 14px; margin-bottom: 14px; }}
  .shop {{ font-size: 18px; font-weight: 700; color: #12304F; }}
  .doc-title {{ font-size: 14px; font-weight: 700; color: #1F6FC9; margin-top: 6px; letter-spacing: 0.5px; }}
  .meta {{ font-size: 13px; margin-bottom: 14px; }}
  .meta-row {{ display: flex; justify-content: space-between; margin: 4px 0; }}
  .meta-label {{ color: #4F6580; }}
  .meta-val {{ font-weight: 600; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 14px; }}
  th {{ background: #F4F8FD; color: #4F6580; font-weight: 600; padding: 8px 6px; border-top: 1px solid #D3E6FA; border-bottom: 1px solid #D3E6FA; text-align: left; }}
  td {{ padding: 8px 6px; border-bottom: 1px dashed #E6F1FC; }}
  .c {{ text-align: center; }}
  .r {{ text-align: right; }}
  .b {{ font-weight: 600; }}
  .total-box {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    border-top: 2px solid #12304F;
    padding-top: 12px;
    margin-top: 6px;
  }}
  .total-lbl {{ font-size: 15px; font-weight: 700; }}
  .total-val {{ font-size: 22px; font-weight: 700; color: #1F6FC9; }}
  .footer {{
    text-align: center;
    margin-top: 18px;
    padding-top: 12px;
    border-top: 1px dashed #BBD7F5;
    font-size: 12px;
    color: #4F6580;
  }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .toolbar {{ display: none !important; }}
    .receipt {{ box-shadow: none; border: 0; width: 100%; padding: 8px; }}
  }}
</style>
</head>
<body>
  <div class="toolbar">
    <button class="btn" onclick="window.print()">In hóa đơn</button>
  </div>
  <div class="receipt">
    <div class="header">
      <div class="shop">{html.escape(shop_name)}</div>
      <div class="doc-title">HÓA ĐƠN BÁN HÀNG</div>
    </div>
    <div class="meta">
      <div class="meta-row"><span class="meta-label">Mã hóa đơn:</span><span class="meta-val">{code}</span></div>
      <div class="meta-row"><span class="meta-label">Thời gian:</span><span class="meta-val">{time_str}, {date_str}</span></div>
      <div class="meta-row"><span class="meta-label">Thu ngân:</span><span class="meta-val">{staff}</span></div>
      <div class="meta-row"><span class="meta-label">Thanh toán:</span><span class="meta-val">{pay_method}</span></div>
      <div class="meta-row"><span class="meta-label">Trạng thái:</span><span class="meta-val">{status}</span></div>
    </div>
    <table>
      <thead>
        <tr>
          <th class="c" style="width:28px">#</th>
          <th>Tên món</th>
          <th class="c" style="width:36px">SL</th>
          <th class="r">Đơn giá</th>
          <th class="r">T.Tiền</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
    <div class="total-box">
      <span class="total-lbl">TỔNG CỘNG</span>
      <span class="total-val">{total_fmt}</span>
    </div>
    <div class="footer">
      <div>Cảm ơn quý khách &amp; Hẹn gặp lại!</div>
      <div style="margin-top:4px">In lúc: {printed_at}</div>
    </div>
  </div>
  {auto_script}
</body>
</html>"""

    def save_invoice_file(self, order: dict, file_path: Path, fmt: str = "html", auto_print: bool = False) -> Path:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        if fmt == "txt":
            content = self.format_receipt_text(order)
        else:
            content = self.render_html(order, auto_print=auto_print)
        file_path.write_text(content, encoding="utf-8")
        return file_path

    def open_for_print(self, order: dict) -> Path:
        """Xuất hóa đơn HTML chuẩn in ấn và mở hộp thoại in hệ thống."""
        safe_code = str(order["code"]).replace("/", "_").replace("\\", "_")
        out_path = self.output_dir / f"HoaDon_{safe_code}.html"
        self.save_invoice_file(order, out_path, fmt="html", auto_print=True)
        webbrowser.open(out_path.as_uri())
        return out_path

    def print_text_to_default_printer(self, order: dict) -> Path:
        """Gửi bản hóa đơn văn bản trực tiếp tới máy in mặc định của Windows."""
        safe_code = str(order["code"]).replace("/", "_").replace("\\", "_")
        out_path = self.output_dir / f"HoaDon_{safe_code}.txt"
        self.save_invoice_file(order, out_path, fmt="txt")
        os.startfile(str(out_path), "print")
        return out_path


invoice_service = InvoiceService()

