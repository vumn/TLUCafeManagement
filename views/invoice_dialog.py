from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from services import invoice_service
from views import theme


class InvoiceDialog(ctk.CTkToplevel):
    """Hộp thoại xem trước, lưu và in hóa đơn bán hàng."""

    def __init__(self, master, order: dict):
        super().__init__(master)
        self.order = order
        self.title(f"Hóa đơn – {order['code']}")
        self.geometry("460x640")
        self.minsize(420, 540)
        self.configure(fg_color=theme.BG_MAIN)
        self.transient(master.winfo_toplevel())
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Thẻ hóa đơn giấy trắng ở giữa
        paper = ctk.CTkFrame(
            self,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        paper.grid(row=0, column=0, sticky="nsew", padx=20, pady=(18, 12))
        paper.grid_columnconfigure(0, weight=1)
        paper.grid_rowconfigure(3, weight=1)

        # Header cửa hàng
        hdr = ctk.CTkFrame(paper, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        ctk.CTkLabel(
            hdr,
            text=invoice_service.DEFAULT_SHOP_NAME,
            font=theme.get_font(16, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack()
        ctk.CTkLabel(
            hdr,
            text="HÓA ĐƠN BÁN HÀNG",
            font=theme.get_font(13, "bold"),
            text_color=theme.TEXT_PRICE,
        ).pack(pady=(2, 0))

        ctk.CTkFrame(paper, height=1, fg_color=theme.BORDER_CARD).grid(row=1, column=0, sticky="ew", padx=20)

        # Thông tin chung
        meta = ctk.CTkFrame(paper, fg_color=theme.BG_SUBTLE, corner_radius=10)
        meta.grid(row=2, column=0, sticky="ew", padx=20, pady=12)
        meta_rows = [
            ("Mã hóa đơn", self.order["code"]),
            ("Thời gian", f"{self.order.get('time', '')}, {self.order.get('date', '')}"),
            ("Thu ngân", self.order.get("staff_name", "Nhân viên")),
            ("Thanh toán", self.order.get("payment_method", "Tiền mặt")),
            ("Trạng thái", self.order.get("status", "Đã thanh toán")),
        ]
        for lbl, val in meta_rows:
            r = ctk.CTkFrame(meta, fg_color="transparent")
            r.pack(fill="x", padx=12, pady=3)
            ctk.CTkLabel(r, text=lbl, font=theme.get_font(13), text_color=theme.TEXT_MUTED).pack(side="left")
            ctk.CTkLabel(r, text=val, font=theme.get_font(13, "bold"), text_color=theme.TEXT_PRIMARY).pack(side="right")

        # Danh sách món
        items_scroll = ctk.CTkScrollableFrame(paper, fg_color="transparent", corner_radius=0)
        items_scroll.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 8))
        items_scroll.grid_columnconfigure(0, weight=1)

        # Header bảng món
        th = ctk.CTkFrame(items_scroll, fg_color=theme.BG_SUBTLE, corner_radius=6, height=32)
        th.pack(fill="x", pady=(0, 6))
        th.pack_propagate(False)
        ctk.CTkLabel(th, text="Món ăn", font=theme.get_font(12, "bold"), text_color=theme.TEXT_MUTED).pack(
            side="left", padx=10
        )
        ctk.CTkLabel(th, text="Thành tiền", font=theme.get_font(12, "bold"), text_color=theme.TEXT_MUTED, width=84, anchor="e").pack(
            side="right", padx=(6, 10)
        )
        ctk.CTkLabel(th, text="SL", font=theme.get_font(12, "bold"), text_color=theme.TEXT_MUTED, width=36, anchor="center").pack(
            side="right"
        )

        for item in self.order.get("items", []):
            row = ctk.CTkFrame(items_scroll, fg_color="transparent")
            row.pack(fill="x", pady=4, padx=4)
            ctk.CTkLabel(
                row,
                text=item["name"],
                font=theme.get_font(13),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                row,
                text=theme.format_vnd(int(item["qty"]) * int(item["price"])),
                font=theme.get_font(13, "bold"),
                text_color=theme.TEXT_PRIMARY,
                width=84,
                anchor="e",
            ).pack(side="right", padx=(6, 6))
            ctk.CTkLabel(
                row,
                text=f"x{item['qty']}",
                font=theme.get_font(13),
                text_color=theme.TEXT_MUTED,
                width=36,
                anchor="center",
            ).pack(side="right")

        # Tổng cộng & Lời cảm ơn
        ctk.CTkFrame(paper, height=1, fg_color=theme.BORDER_CARD).grid(row=4, column=0, sticky="ew", padx=20)
        tot = ctk.CTkFrame(paper, fg_color="transparent")
        tot.grid(row=5, column=0, sticky="ew", padx=20, pady=(10, 6))
        ctk.CTkLabel(tot, text="TỔNG CỘNG", font=theme.get_font(15, "bold"), text_color=theme.TEXT_PRIMARY).pack(
            side="left"
        )
        ctk.CTkLabel(
            tot,
            text=theme.format_vnd(self.order.get("total", 0)),
            font=theme.get_font(22, "bold"),
            text_color=theme.TEXT_PRICE,
        ).pack(side="right")

        ctk.CTkLabel(
            paper,
            text="Cảm ơn quý khách & Hẹn gặp lại!",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
        ).grid(row=6, column=0, pady=(0, 14))

        # Thanh nút hành động bên dưới
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 18))
        actions.grid_columnconfigure(0, weight=2)
        actions.grid_columnconfigure(1, weight=1)
        actions.grid_columnconfigure(2, weight=1)

        ctk.CTkButton(
            actions,
            text="In hóa đơn",
            image=theme.get_icon("printer", 18, "#FFFFFF", "#FFFFFF"),
            compound="left",
            height=44,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=self._handle_print,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Lưu file",
            height=44,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13, "bold"),
            command=self._handle_save,
        ).grid(row=0, column=1, sticky="ew", padx=3)

        ctk.CTkButton(
            actions,
            text="Đóng",
            height=44,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13),
            command=self.destroy,
        ).grid(row=0, column=2, sticky="ew", padx=(6, 0))

    def _handle_print(self):
        try:
            out_path = invoice_service.open_for_print(self.order)
            messagebox.showinfo(
                "Đã mở lệnh in",
                f"Đã mở bản in hóa đơn {self.order['code']}.\nBạn có thể chọn máy in hoặc 'Save as PDF' trên hộp thoại in.\n\nFile tạm: {out_path}",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Lỗi in hóa đơn", f"Không thể mở bản in: {exc}", parent=self)

    def _handle_save(self):
        safe_code = str(self.order["code"]).replace("/", "_")
        path_str = filedialog.asksaveasfilename(
            parent=self,
            title="Lưu hóa đơn",
            defaultextension=".html",
            initialfile=f"HoaDon_{safe_code}.html",
            filetypes=[("HTML Invoice (In ấn đẹp)", "*.html"), ("Text Receipt", "*.txt")],
        )
        if not path_str:
            return
        target = Path(path_str)
        fmt = "txt" if target.suffix.lower() == ".txt" else "html"
        invoice_service.save_invoice_file(self.order, target, fmt=fmt, auto_print=False)
        messagebox.showinfo("Đã lưu hóa đơn", f"Đã lưu hóa đơn tại:\n{target}", parent=self)

