from tkinter import messagebox
import customtkinter as ctk

from database import db_store
from services import vietqr_service
from views import theme
from views.invoice_dialog import InvoiceDialog


class OrdersView(ctk.CTkFrame):
    """Màn hình Quản lý Đơn hàng kết nối MySQL."""

    COL_WEIGHTS = [2, 1, 2, 2, 2, 2]

    def __init__(self, master, store=db_store, on_open_qr=None):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self.on_open_qr = on_open_qr

        self.selected_status = "Tất cả"
        self.selected_order_code = "DH000123"
        self.code_var = ctk.StringVar()
        self.from_var = ctk.StringVar(value=self.store.canteen_info["default_filter_date"])
        self.to_var = ctk.StringVar(value=self.store.canteen_info["default_filter_date"])

        self._build_layout()
        self.refresh_all()

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)

        # ==================== CENTER MAIN AREA ====================
        self.main_area = ctk.CTkFrame(self, fg_color=theme.BG_MAIN, corner_radius=0)
        self.main_area.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(3, weight=1)

        # 1. Header + Làm mới
        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ctk.CTkLabel(
            header,
            text="Đơn hàng",
            font=theme.get_font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")
        ctk.CTkLabel(
            header,
            text=self.store.canteen_info["current_date_display"],
            font=theme.get_font(13),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left", padx=(12, 0), pady=(5, 0))

        ctk.CTkButton(
            header,
            text="Làm mới",
            image=theme.get_icon("refresh", 18, "#12304F", "#F1F5F9"),
            compound="left",
            width=116,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
            command=self.refresh_all,
        ).pack(side="right")

        # 2. Filter inputs row
        filters = ctk.CTkFrame(self.main_area, fg_color="transparent")
        filters.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        filters.grid_columnconfigure(0, weight=1)
        filters.grid_columnconfigure(1, weight=0)
        filters.grid_columnconfigure(2, weight=0)

        self._make_labeled_entry(filters, 0, "Tìm theo mã đơn", self.code_var, "Ví dụ: DH000123", width=None, padx=(0, 10))
        self._make_labeled_entry(filters, 1, "Từ ngày", self.from_var, "26/11/2026", width=148, padx=(0, 10))
        self._make_labeled_entry(filters, 2, "Đến ngày", self.to_var, "26/11/2026", width=148, padx=(0, 0))

        # 3. Status filter pills
        self.status_bar = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.status_bar.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        # 4. Orders Table Card
        table_card = ctk.CTkFrame(
            self.main_area,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        table_card.grid(row=3, column=0, sticky="nsew")
        table_card.grid_columnconfigure(0, weight=1)
        table_card.grid_rowconfigure(2, weight=1)

        # Table header
        thead = ctk.CTkFrame(table_card, height=44, fg_color=theme.BG_SUBTLE, corner_radius=10)
        thead.grid(row=0, column=0, sticky="ew", padx=2, pady=(2, 0))
        thead.grid_propagate(False)
        for i, w in enumerate(self.COL_WEIGHTS):
            thead.grid_columnconfigure(i, weight=w, uniform="ord_col")

        headers = [
            ("Mã đơn", "w"),
            ("Giờ", "w"),
            ("Nhân viên", "w"),
            ("Thanh toán", "w"),
            ("Tổng tiền", "e"),
            ("Trạng thái", "w"),
        ]
        for idx, (title, anchor) in enumerate(headers):
            ctk.CTkLabel(
                thead,
                text=title,
                font=theme.get_font(13, "bold"),
                text_color=theme.TEXT_MUTED,
                anchor=anchor,
            ).grid(row=0, column=idx, sticky="ew", padx=12, pady=10)

        ctk.CTkFrame(table_card, height=1, fg_color=theme.BORDER_CARD).grid(row=1, column=0, sticky="ew")

        self.tbody = ctk.CTkScrollableFrame(table_card, fg_color="transparent", corner_radius=0)
        self.tbody.grid(row=2, column=0, sticky="nsew", padx=2, pady=2)
        self.tbody.grid_columnconfigure(0, weight=1)

        # 5. Footer caption
        self.lbl_caption = ctk.CTkLabel(
            self.main_area,
            text="",
            font=theme.get_font(13),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.lbl_caption.grid(row=4, column=0, sticky="ew", pady=(10, 0))

        # ==================== RIGHT DETAIL PANEL ====================
        right_border = ctk.CTkFrame(self, width=361, fg_color=theme.BORDER_CARD, corner_radius=0)
        right_border.grid(row=0, column=1, sticky="nsew")
        right_border.grid_propagate(False)
        right_border.grid_columnconfigure(0, weight=1)
        right_border.grid_rowconfigure(0, weight=1)

        self.right_panel = ctk.CTkFrame(right_border, fg_color=theme.BG_SURFACE, corner_radius=0)
        self.right_panel.grid(row=0, column=0, sticky="nsew", padx=(1, 0))

    def _make_labeled_entry(self, parent, col: int, label_text: str, var: ctk.StringVar, placeholder: str, width, padx):
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.grid(row=0, column=col, sticky="ew", padx=padx)
        ctk.CTkLabel(
            wrap,
            text=label_text,
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        ent = ctk.CTkEntry(
            wrap,
            textvariable=var,
            placeholder_text=placeholder,
            width=width if width else 200,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        ent.pack(fill="x")
        ent.bind("<KeyRelease>", lambda _e: self._render_table())

    # ==================== RENDERING ====================
    def refresh_all(self):
        self._render_status_pills()
        self._render_table()
        self._render_detail_panel()

    def _render_status_pills(self):
        for w in self.status_bar.winfo_children():
            w.destroy()

        statuses = ["Tất cả", "Chờ thanh toán", "Đã thanh toán", "Đã hủy"]
        for st in statuses:
            is_sel = st == self.selected_status
            ctk.CTkButton(
                self.status_bar,
                text=st,
                width=0,
                height=38,
                corner_radius=19,
                fg_color=theme.ACCENT if is_sel else theme.BG_SURFACE,
                hover_color=theme.ACCENT_HOVER if is_sel else theme.BG_HOVER_LIGHT,
                text_color="#FFFFFF" if is_sel else theme.TEXT_PRIMARY,
                border_width=0 if is_sel else 1,
                border_color=theme.BORDER_BUTTON,
                font=theme.get_font(14, "bold" if is_sel else "normal"),
                command=lambda s=st: self._select_status(s),
            ).pack(side="left", padx=(0, 8))

    def _select_status(self, st: str):
        self.selected_status = st
        self._render_status_pills()
        self._render_table()
        self._render_detail_panel()

    @staticmethod
    def _status_variant(status: str) -> str:
        if status == "Đã thanh toán":
            return "success"
        if status == "Chờ thanh toán":
            return "warning"
        return "danger"

    def _render_table(self):
        for w in self.tbody.winfo_children():
            w.destroy()

        orders = self.store.filter_orders(
            code_query=self.code_var.get(),
            date_from=self.from_var.get(),
            date_to=self.to_var.get(),
            status=self.selected_status,
        )

        if not orders:
            ctk.CTkLabel(
                self.tbody,
                text="Chưa có đơn hàng nào",
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
            ).grid(row=0, column=0, pady=40)
            self.lbl_caption.configure(
                text="Hiển thị 0 đơn. Chỉ đơn đã thanh toán được tính vào doanh số."
            )
            return

        if orders and not any(o["code"] == self.selected_order_code for o in orders):
            self.selected_order_code = orders[0]["code"]

        for idx, order in enumerate(orders):
            is_sel = order["code"] == self.selected_order_code
            row_frame = ctk.CTkFrame(
                self.tbody,
                height=52,
                fg_color=theme.BG_SELECTED_ROW if is_sel else "transparent",
                corner_radius=8 if is_sel else 0,
            )
            row_frame.grid(row=idx * 2, column=0, sticky="ew")
            row_frame.grid_propagate(False)
            for c_idx, w in enumerate(self.COL_WEIGHTS):
                row_frame.grid_columnconfigure(c_idx, weight=w, uniform="ord_col")

            lbl_code = ctk.CTkLabel(
                row_frame,
                text=order["code"],
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_code.grid(row=0, column=0, sticky="ew", padx=12, pady=12)

            lbl_time = ctk.CTkLabel(
                row_frame,
                text=order["time"],
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            )
            lbl_time.grid(row=0, column=1, sticky="ew", padx=12)

            lbl_staff = ctk.CTkLabel(
                row_frame,
                text=order["staff_name"],
                font=theme.get_font(14),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_staff.grid(row=0, column=2, sticky="ew", padx=12)

            lbl_pay = ctk.CTkLabel(
                row_frame,
                text=order["payment_method"],
                font=theme.get_font(14),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_pay.grid(row=0, column=3, sticky="ew", padx=12)

            lbl_tot = ctk.CTkLabel(
                row_frame,
                text=theme.format_vnd(order["total"]),
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="e",
            )
            lbl_tot.grid(row=0, column=4, sticky="ew", padx=12)

            badge_wrap = ctk.CTkFrame(row_frame, fg_color="transparent")
            badge_wrap.grid(row=0, column=5, sticky="w", padx=10)
            badge = theme.create_badge(badge_wrap, order["status"], self._status_variant(order["status"]))
            badge.pack(side="left")

            for widget in (row_frame, lbl_code, lbl_time, lbl_staff, lbl_pay, lbl_tot, badge_wrap, badge):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _e, code=order["code"]: self._select_order(code))

            ctk.CTkFrame(self.tbody, height=1, fg_color=theme.BORDER_ROW).grid(row=idx * 2 + 1, column=0, sticky="ew")

        self.lbl_caption.configure(
            text=f"Hiển thị {len(orders)} đơn. Chỉ đơn đã thanh toán được tính vào doanh số."
        )

    def _select_order(self, code: str):
        self.selected_order_code = code
        self._render_table()
        self._render_detail_panel()

    def _render_detail_panel(self):
        for w in self.right_panel.winfo_children():
            w.destroy()

        order = self.store.get_order_by_code(self.selected_order_code)
        container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=20)

        if not order:
            ctk.CTkLabel(
                container,
                text="Chọn một đơn hàng để xem chi tiết.",
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
            ).pack(pady=40)
            return

        # Header
        hdr = ctk.CTkFrame(container, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            hdr,
            text=f"Chi tiết đơn {order['code']}",
            font=theme.get_font(18, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")
        theme.create_badge(hdr, order["status"], self._status_variant(order["status"])).pack(side="right")

        # Meta info card
        meta = ctk.CTkFrame(container, fg_color=theme.BG_SUBTLE, corner_radius=12)
        meta.pack(fill="x", pady=(0, 16))
        pay_label = "Chuyển khoản QR" if order["payment_method"] == "QR" else order["payment_method"]
        meta_rows = [
            ("Nhân viên", order["staff_name"]),
            ("Tạo lúc", f"{order['time']}, {order['date']}"),
            ("Thanh toán", pay_label),
        ]
        for label, val in meta_rows:
            r = ctk.CTkFrame(meta, fg_color="transparent")
            r.pack(fill="x", padx=12, pady=5)
            ctk.CTkLabel(r, text=label, font=theme.get_font(14), text_color=theme.TEXT_MUTED).pack(side="left")
            ctk.CTkLabel(r, text=val, font=theme.get_font(14, "bold"), text_color=theme.TEXT_PRIMARY).pack(side="right")

        # Line items
        items_frame = ctk.CTkFrame(container, fg_color="transparent")
        items_frame.pack(fill="x", pady=(0, 12))
        for item in order["items"]:
            r = ctk.CTkFrame(items_frame, fg_color="transparent")
            r.pack(fill="x", pady=4)
            ctk.CTkLabel(r, text=item["name"], font=theme.get_font(14), text_color=theme.TEXT_PRIMARY).pack(
                side="left", fill="x", expand=True
            )
            ctk.CTkLabel(
                r,
                text=theme.format_vnd(item["qty"] * item["price"]),
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                width=78,
                anchor="e",
            ).pack(side="right")
            ctk.CTkLabel(r, text=f"x{item['qty']}", font=theme.get_font(14), text_color=theme.TEXT_MUTED).pack(
                side="right", padx=8
            )

        # Total
        ctk.CTkFrame(container, height=1, fg_color=theme.BORDER_CARD).pack(fill="x", pady=(4, 12))
        tot_row = ctk.CTkFrame(container, fg_color="transparent")
        tot_row.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(tot_row, text="Tổng cộng", font=theme.get_font(14), text_color=theme.TEXT_MUTED).pack(
            side="left", anchor="s", pady=(0, 4)
        )
        ctk.CTkLabel(
            tot_row,
            text=theme.format_vnd(order["total"]),
            font=theme.get_font(26, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="right")

        # Action Buttons (Hủy đơn | Xem lại QR)
        is_pending = order["status"] == "Chờ thanh toán"
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 12))
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=2)

        ctk.CTkButton(
            btn_row,
            text="Hủy đơn",
            height=46,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.DANGER_HOVER,
            border_width=1,
            border_color=theme.DANGER_BORDER if is_pending else theme.BORDER_BUTTON,
            text_color=theme.DANGER_TEXT if is_pending else theme.TEXT_MUTED,
            font=theme.get_font(14, "bold"),
            state="normal" if is_pending else "disabled",
            command=lambda c=order["code"]: self._cancel_selected_order(c),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

        can_qr = order["payment_method"] == "QR" and is_pending
        ctk.CTkButton(
            btn_row,
            text="Xem lại QR",
            height=46,
            corner_radius=8,
            fg_color=theme.ACCENT if can_qr else theme.BORDER_BUTTON,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF" if can_qr else theme.TEXT_MUTED,
            font=theme.get_font(14, "bold"),
            state="normal" if can_qr else "disabled",
            command=lambda o=order: self._open_qr_for_order(o),
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

        # Nút Tạo & In hóa đơn cho đơn hàng đang chọn
        can_print = order["status"] != "Đã hủy"
        ctk.CTkButton(
            container,
            text="Tạo & In hóa đơn",
            image=theme.get_icon("printer", 18, "#12304F", "#F1F5F9"),
            compound="left",
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY if can_print else theme.TEXT_MUTED,
            font=theme.get_font(14, "bold"),
            state="normal" if can_print else "disabled",
            command=lambda o=order: InvoiceDialog(self, o),
        ).pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            container,
            text="Đơn chờ thanh toán chưa được tính vào doanh số. Đơn đã thanh toán không thể sửa hoặc hủy.",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            wraplength=310,
            justify="left",
            anchor="w",
        ).pack(fill="x")

    def _cancel_selected_order(self, code: str):
        if not messagebox.askyesno("Xác nhận hủy đơn", f"Bạn có chắc muốn hủy đơn {code}?"):
            return
        ok, msg = self.store.cancel_order(code)
        if ok:
            self.refresh_all()
        else:
            messagebox.showwarning("Thông báo", msg)

    def _open_qr_for_order(self, order: dict):
        if callable(self.on_open_qr):
            self.on_open_qr(order["code"])
            return
        # Fallback modal nếu chạy độc lập
        dlg = ctk.CTkToplevel(self)
        dlg.title(f"VietQR – {order['code']}")
        dlg.geometry("320x380")
        dlg.configure(fg_color=theme.BG_SURFACE)
        dlg.grab_set()

        ctk.CTkLabel(
            dlg,
            text=f"Đơn {order['code']} – {theme.format_vnd(order['total'])}",
            font=theme.get_font(16, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(20, 10))

        qr_lbl = ctk.CTkLabel(dlg, text="Đang tạo mã VietQR...", font=theme.get_font(13), text_color=theme.TEXT_MUTED)
        qr_lbl.pack(pady=10, expand=True)

        vietqr_service.fetch_qr_async(
            widget=dlg,
            order_code=order["code"],
            amount=order["total"],
            target_width=200,
            on_success=lambda img: qr_lbl.winfo_exists() and qr_lbl.configure(text="", image=img),
            on_error=lambda err: qr_lbl.winfo_exists() and qr_lbl.configure(text=f"Lỗi VietQR:\n{err}"),
        )
        ctk.CTkLabel(
            dlg,
            text=f"Nội dung CK: {order['code']}",
            font=theme.get_font(13, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(0, 16))

