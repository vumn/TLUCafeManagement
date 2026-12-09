from pathlib import Path
from tkinter import messagebox
import customtkinter as ctk
from PIL import Image

from database import db_store
from services import vietqr_service
from views import theme


class PosView(ctk.CTkFrame):
    """Màn hình Bán hàng (kết hợp chọn món & chế độ thanh toán QR kết nối MySQL)."""

    def __init__(self, master, store=db_store):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self.selected_category = "Tất cả"
        self.search_var = ctk.StringVar()

        # Trạng thái cột phải:
        # - Nếu active_order != None -> hiển thị "Chế độ thanh toán QR" (như bản thiết kế DH000123)
        # - Nếu active_order == None -> hiển thị "Giỏ hàng tạo đơn mới"
        self.active_order = self.store.get_order_by_code(self.store.active_pos_order_code)
        if self.active_order and self.active_order["status"] != "Chờ thanh toán":
            self.active_order = None

        # cart: {product_id: {"product_id": int, "name": str, "price": int, "qty": int}}
        self.cart: dict[int, dict] = {}
        self._img_cache: dict[str, ctk.CTkImage] = {}

        self._build_layout()
        self.refresh_all()

    def load_qr_order(self, order_code: str):
        order = self.store.get_order_by_code(order_code)
        if order:
            self.active_order = order
            self.store.active_pos_order_code = order_code
            self.refresh_all()

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)

        # ==================== LEFT / CENTER MAIN AREA ====================
        self.main_area = ctk.CTkFrame(self, fg_color=theme.BG_MAIN, corner_radius=0)
        self.main_area.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(3, weight=1)

        # 1. Header
        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ctk.CTkLabel(
            header,
            text="Bán hàng",
            font=theme.get_font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        self.btn_new_order = ctk.CTkButton(
            header,
            text="+ Đơn mới",
            height=34,
            width=100,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13, "bold"),
            command=self._start_new_cart,
        )
        self.btn_new_order.pack(side="right", padx=(12, 0))

        ctk.CTkLabel(
            header,
            text=self.store.canteen_info["current_date_display"],
            font=theme.get_font(13),
            text_color=theme.TEXT_MUTED,
        ).pack(side="right", pady=(4, 0))

        # 2. Search input with icon
        search_box = ctk.CTkFrame(
            self.main_area,
            height=44,
            fg_color=theme.BG_SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER_INPUT,
        )
        search_box.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        search_box.grid_propagate(False)
        search_box.grid_columnconfigure(1, weight=1)
        search_box.grid_rowconfigure(0, weight=1)

        ctk.CTkLabel(
            search_box,
            text="",
            image=theme.get_icon("search", 18, "#4F6580", "#94A3B8"),
        ).grid(row=0, column=0, padx=(14, 6))

        self.ent_search = ctk.CTkEntry(
            search_box,
            textvariable=self.search_var,
            placeholder_text="Tìm món…",
            fg_color="transparent",
            border_width=0,
            text_color=theme.TEXT_PRIMARY,
            placeholder_text_color=theme.TEXT_MUTED,
            font=theme.get_font(14),
        )
        self.ent_search.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=2)
        self.ent_search.bind("<KeyRelease>", lambda _e: self._render_products())

        # 3. Category pills
        self.cat_bar = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.cat_bar.grid(row=2, column=0, sticky="ew", pady=(0, 14))

        # 4. Scrollable Product Grid
        self.grid_scroll = ctk.CTkScrollableFrame(
            self.main_area,
            fg_color="transparent",
            corner_radius=0,
        )
        self.grid_scroll.grid(row=3, column=0, sticky="nsew")
        for c in range(3):
            self.grid_scroll.grid_columnconfigure(c, weight=1, uniform="pos_col")

        # ==================== RIGHT PANEL (360px) ====================
        right_border = ctk.CTkFrame(self, width=361, fg_color=theme.BORDER_CARD, corner_radius=0)
        right_border.grid(row=0, column=1, sticky="nsew")
        right_border.grid_propagate(False)
        right_border.grid_columnconfigure(0, weight=1)
        right_border.grid_rowconfigure(0, weight=1)

        self.right_panel = ctk.CTkFrame(right_border, fg_color=theme.BG_SURFACE, corner_radius=0)
        self.right_panel.grid(row=0, column=0, sticky="nsew", padx=(1, 0))

    # ==================== RENDERING ====================
    def refresh_all(self):
        if self.active_order:
            refreshed = self.store.get_order_by_code(self.active_order["code"])
            if not refreshed or refreshed["status"] != "Chờ thanh toán":
                self.active_order = None
            else:
                self.active_order = refreshed
        self._render_categories()
        self._render_products()
        self._render_right_panel()

    def _get_displayed_quantities(self) -> dict[int, int]:
        if self.active_order:
            qty_map: dict[int, int] = {}
            for item in self.active_order["items"]:
                pid = item.get("product_id")
                if pid is not None:
                    qty_map[pid] = qty_map.get(pid, 0) + item["qty"]
            return qty_map
        return {pid: item["qty"] for pid, item in self.cart.items()}

    def _render_categories(self):
        for w in self.cat_bar.winfo_children():
            w.destroy()

        cats = ["Tất cả"] + self.store.categories
        if self.selected_category not in cats:
            self.selected_category = "Tất cả"

        for cat in cats:
            is_sel = cat == self.selected_category
            btn = ctk.CTkButton(
                self.cat_bar,
                text=cat,
                width=0,
                height=38,
                corner_radius=19,
                fg_color=theme.ACCENT if is_sel else theme.BG_SURFACE,
                hover_color=theme.ACCENT_HOVER if is_sel else theme.BG_HOVER_LIGHT,
                text_color="#FFFFFF" if is_sel else theme.TEXT_PRIMARY,
                border_width=0 if is_sel else 1,
                border_color=theme.BORDER_BUTTON,
                font=theme.get_font(14, "bold" if is_sel else "normal"),
                command=lambda c=cat: self._select_category(c),
            )
            btn.pack(side="left", padx=(0, 8))

    def _select_category(self, category: str):
        self.selected_category = category
        self._render_categories()
        self._render_products()

    def _get_product_thumb(self, image_path: str | None):
        if image_path and Path(image_path).is_file():
            if image_path not in self._img_cache:
                pil_img = Image.open(image_path).convert("RGBA")
                self._img_cache[image_path] = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(72, 72))
            return self._img_cache[image_path]
        return theme.get_icon("utensils", 32, "#6FA8E8", "#60A5FA")

    def _render_products(self):
        for w in self.grid_scroll.winfo_children():
            w.destroy()

        items = self.store.get_visible_products(
            search=self.search_var.get(),
            category=self.selected_category,
        )
        qty_map = self._get_displayed_quantities()

        for idx, prod in enumerate(items):
            r, c = divmod(idx, 3)
            avail = prod["available"]
            qty = qty_map.get(prod["id"], 0)

            card = ctk.CTkFrame(
                self.grid_scroll,
                fg_color=theme.BG_SURFACE if avail else theme.BG_MAIN,
                corner_radius=12,
                border_width=1,
                border_color=theme.ACCENT if qty > 0 else theme.BORDER_CARD,
            )
            card.grid(row=r, column=c, sticky="nsew", padx=7, pady=7)

            thumb = ctk.CTkFrame(
                card,
                height=96,
                fg_color=theme.BG_THUMB,
                corner_radius=8,
            )
            thumb.pack(fill="x", padx=12, pady=(12, 8))
            thumb.pack_propagate(False)

            icon_lbl = ctk.CTkLabel(
                thumb,
                text="",
                image=self._get_product_thumb(prod.get("image_path")),
            )
            icon_lbl.place(relx=0.5, rely=0.5, anchor="center")

            if qty > 0:
                q_badge = ctk.CTkFrame(
                    thumb,
                    width=26,
                    height=26,
                    corner_radius=13,
                    fg_color=theme.ACCENT,
                )
                q_badge.place(relx=1.0, rely=0.0, x=-8, y=8, anchor="ne")
                q_badge.pack_propagate(False)
                ctk.CTkLabel(
                    q_badge,
                    text=str(qty),
                    font=theme.get_font(12, "bold"),
                    text_color="#FFFFFF",
                ).place(relx=0.5, rely=0.5, anchor="center")

            if not avail:
                oos = theme.create_badge(thumb, "Hết hàng", "out_of_stock")
                oos.place(relx=0.0, rely=1.0, x=8, y=-8, anchor="sw")

            name_lbl = ctk.CTkLabel(
                card,
                text=prod["name"],
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY if avail else theme.TEXT_MUTED,
                anchor="w",
            )
            name_lbl.pack(fill="x", padx=12, pady=(0, 2))

            price_lbl = ctk.CTkLabel(
                card,
                text=theme.format_vnd(prod["price"]),
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRICE if avail else theme.TEXT_MUTED,
                anchor="w",
            )
            price_lbl.pack(fill="x", padx=12, pady=(0, 12))

            if avail:
                for widget in (card, thumb, icon_lbl, name_lbl, price_lbl):
                    widget.configure(cursor="hand2")
                    widget.bind("<Button-1>", lambda _e, p=prod: self._on_product_click(p))

    def _on_product_click(self, prod: dict):
        # Nếu đang ở màn QR của đơn chờ thanh toán, chuyển sang tạo đơn mới hoặc thêm món vào giỏ mới
        if self.active_order is not None:
            self.active_order = None
            self.cart.clear()

        pid = prod["id"]
        if pid in self.cart:
            self.cart[pid]["qty"] += 1
        else:
            self.cart[pid] = {
                "product_id": pid,
                "name": prod["name"],
                "price": prod["price"],
                "qty": 1,
            }
        self._render_products()
        self._render_right_panel()

    def _start_new_cart(self):
        self.active_order = None
        self.cart.clear()
        self._render_products()
        self._render_right_panel()

    # ==================== RIGHT PANEL MODES ====================
    def _render_right_panel(self):
        for w in self.right_panel.winfo_children():
            w.destroy()

        if self.active_order is not None:
            self._build_qr_mode_panel(self.active_order)
        else:
            self._build_cart_mode_panel()

    def _build_qr_mode_panel(self, order: dict):
        self.btn_new_order.configure(state="normal")

        container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=20)

        # Header: Đơn DH000123 + Chờ thanh toán
        hdr = ctk.CTkFrame(container, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            hdr,
            text=f"Đơn {order['code']}",
            font=theme.get_font(18, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        status = order["status"]
        variant = "warning" if status == "Chờ thanh toán" else ("success" if status == "Đã thanh toán" else "danger")
        badge = theme.create_badge(hdr, status, variant)
        badge.pack(side="right")

        # Items list
        items_frame = ctk.CTkFrame(container, fg_color="transparent")
        items_frame.pack(fill="x", pady=(0, 10))
        for item in order["items"]:
            row = ctk.CTkFrame(items_frame, fg_color="transparent")
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(
                row,
                text=item["name"],
                font=theme.get_font(14),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                row,
                text=theme.format_vnd(item["qty"] * item["price"]),
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                width=78,
                anchor="e",
            ).pack(side="right")
            ctk.CTkLabel(
                row,
                text=f"x{item['qty']}",
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
            ).pack(side="right", padx=(8, 8))

        # Divider + Total
        ctk.CTkFrame(container, height=1, fg_color=theme.BORDER_CARD).pack(fill="x", pady=(6, 10))
        tot_row = ctk.CTkFrame(container, fg_color="transparent")
        tot_row.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            tot_row,
            text="Tổng cộng",
            font=theme.get_font(14),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left", anchor="s", pady=(0, 4))
        ctk.CTkLabel(
            tot_row,
            text=theme.format_vnd(order["total"]),
            font=theme.get_font(26, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="right")

        # QR Box (kết nối trực tiếp VietQR API)
        qr_box = ctk.CTkFrame(container, fg_color=theme.BG_THUMB, corner_radius=12)
        qr_box.pack(fill="x", pady=(0, 14))

        qr_white = ctk.CTkFrame(
            qr_box,
            width=192,
            height=192,
            fg_color="#FFFFFF",
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
        )
        qr_white.pack(pady=(14, 8))
        qr_white.pack_propagate(False)

        qr_lbl = ctk.CTkLabel(
            qr_white,
            text="Đang tạo mã VietQR...",
            font=theme.get_font(12),
            text_color="#4F6580",
            wraplength=168,
            justify="center",
        )
        qr_lbl.place(relx=0.5, rely=0.5, anchor="center")

        retry_btn = ctk.CTkButton(
            qr_white,
            text="Tải lại QR",
            width=96,
            height=30,
            corner_radius=6,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(12, "bold"),
        )

        def request_vietqr():
            retry_btn.place_forget()
            qr_lbl.configure(text="Đang tạo mã VietQR...", image=None)
            qr_lbl.place(relx=0.5, rely=0.5, anchor="center")

            def on_ok(ctk_img: ctk.CTkImage):
                if qr_lbl.winfo_exists():
                    qr_lbl.configure(text="", image=ctk_img)

            def on_err(_msg: str):
                if qr_lbl.winfo_exists():
                    qr_lbl.configure(text="Không tải được mã VietQR.\nKiểm tra kết nối mạng.", image=None)
                    qr_lbl.place(relx=0.5, rely=0.38, anchor="center")
                    retry_btn.place(relx=0.5, rely=0.76, anchor="center")

            vietqr_service.fetch_qr_async(
                widget=qr_white,
                order_code=order["code"],
                amount=order["total"],
                target_width=176,
                on_success=on_ok,
                on_error=on_err,
            )

        retry_btn.configure(command=request_vietqr)
        request_vietqr()

        ctk.CTkLabel(
            qr_box,
            text="Quét mã để chuyển khoản",
            font=theme.get_font(14, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(0, 2))

        ctk.CTkLabel(
            qr_box,
            text=f"{vietqr_service.bank_short} • {vietqr_service.account_no}",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
        ).pack(pady=(0, 2))

        ck_row = ctk.CTkFrame(qr_box, fg_color="transparent")
        ck_row.pack(pady=(0, 12))
        ctk.CTkLabel(
            ck_row,
            text="Nội dung CK: ",
            font=theme.get_font(13),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left")
        ctk.CTkLabel(
            ck_row,
            text=order["code"],
            font=theme.get_font(13, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        # Action Buttons: Hủy đơn | Đã nhận tiền
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 10))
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
            border_color=theme.DANGER_BORDER,
            text_color=theme.DANGER_TEXT,
            font=theme.get_font(14, "bold"),
            command=lambda: self._handle_cancel_qr_order(order["code"]),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkButton(
            btn_row,
            text="Đã nhận tiền",
            height=46,
            corner_radius=8,
            fg_color=theme.GREEN_BTN,
            hover_color=theme.GREEN_BTN_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=lambda: self._handle_confirm_qr_paid(order["code"]),
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

        ctk.CTkLabel(
            container,
            text="Chỉ bấm sau khi đối chiếu tiền về trên ứng dụng ngân hàng.",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            wraplength=310,
            justify="left",
            anchor="w",
        ).pack(fill="x")

    def _build_cart_mode_panel(self):
        container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=20)

        hdr = ctk.CTkFrame(container, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            hdr,
            text="Giỏ hàng mới",
            font=theme.get_font(18, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        if self.cart:
            ctk.CTkButton(
                hdr,
                text="Xóa hết",
                width=70,
                height=28,
                corner_radius=8,
                fg_color="transparent",
                hover_color=theme.DANGER_HOVER,
                text_color=theme.DANGER_TEXT,
                font=theme.get_font(12, "bold"),
                command=self._start_new_cart,
            ).pack(side="right")

        items_scroll = ctk.CTkScrollableFrame(container, fg_color="transparent", corner_radius=0)
        items_scroll.pack(fill="both", expand=True, pady=(0, 10))

        if not self.cart:
            empty_box = ctk.CTkFrame(items_scroll, fg_color=theme.BG_SUBTLE, corner_radius=12)
            empty_box.pack(fill="x", pady=24)
            ctk.CTkLabel(
                empty_box,
                text="Chưa có món nào trong giỏ.\nBấm vào thẻ món ăn bên trái để thêm món.",
                font=theme.get_font(13),
                text_color=theme.TEXT_MUTED,
                justify="center",
            ).pack(padx=16, pady=24)
        else:
            for pid, item in list(self.cart.items()):
                row = ctk.CTkFrame(items_scroll, fg_color=theme.BG_SUBTLE, corner_radius=10)
                row.pack(fill="x", pady=4)
                top = ctk.CTkFrame(row, fg_color="transparent")
                top.pack(fill="x", padx=10, pady=(8, 2))
                ctk.CTkLabel(
                    top,
                    text=item["name"],
                    font=theme.get_font(13, "bold"),
                    text_color=theme.TEXT_PRIMARY,
                    anchor="w",
                ).pack(side="left")
                ctk.CTkLabel(
                    top,
                    text=theme.format_vnd(item["qty"] * item["price"]),
                    font=theme.get_font(13, "bold"),
                    text_color=theme.TEXT_PRICE,
                ).pack(side="right")

                bot = ctk.CTkFrame(row, fg_color="transparent")
                bot.pack(fill="x", padx=10, pady=(2, 8))
                ctk.CTkLabel(
                    bot,
                    text=f"{theme.format_vnd(item['price'])} / phần",
                    font=theme.get_font(12),
                    text_color=theme.TEXT_MUTED,
                ).pack(side="left")

                ctk.CTkButton(
                    bot,
                    text="+",
                    width=28,
                    height=26,
                    corner_radius=6,
                    fg_color=theme.ACCENT,
                    hover_color=theme.ACCENT_HOVER,
                    text_color="#FFFFFF",
                    font=theme.get_font(14, "bold"),
                    command=lambda p=pid: self._change_cart_qty(p, 1),
                ).pack(side="right")
                ctk.CTkLabel(
                    bot,
                    text=str(item["qty"]),
                    width=28,
                    font=theme.get_font(13, "bold"),
                    text_color=theme.TEXT_PRIMARY,
                ).pack(side="right")
                ctk.CTkButton(
                    bot,
                    text="−",
                    width=28,
                    height=26,
                    corner_radius=6,
                    fg_color=theme.BG_SURFACE,
                    hover_color=theme.BG_HOVER_LIGHT,
                    border_width=1,
                    border_color=theme.BORDER_BUTTON,
                    text_color=theme.TEXT_PRIMARY,
                    font=theme.get_font(14, "bold"),
                    command=lambda p=pid: self._change_cart_qty(p, -1),
                ).pack(side="right")

        total = sum(i["qty"] * i["price"] for i in self.cart.values())
        ctk.CTkFrame(container, height=1, fg_color=theme.BORDER_CARD).pack(fill="x", pady=(4, 10))
        tot_row = ctk.CTkFrame(container, fg_color="transparent")
        tot_row.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            tot_row,
            text="Tổng cộng",
            font=theme.get_font(14),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left")
        ctk.CTkLabel(
            tot_row,
            text=theme.format_vnd(total),
            font=theme.get_font(26, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="right")

        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x")
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            btn_row,
            text="Tiền mặt",
            height=46,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14, "bold"),
            state="normal" if self.cart else "disabled",
            command=self._checkout_cash,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkButton(
            btn_row,
            text="Thanh toán QR",
            height=46,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            state="normal" if self.cart else "disabled",
            command=self._checkout_qr,
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

    def _change_cart_qty(self, pid: int, delta: int):
        if pid not in self.cart:
            return
        self.cart[pid]["qty"] += delta
        if self.cart[pid]["qty"] <= 0:
            del self.cart[pid]
        self._render_products()
        self._render_right_panel()

    def _checkout_cash(self):
        items = list(self.cart.values())
        ok, msg, order = self.store.create_order(items, payment_method="Tiền mặt", mark_paid=True)
        if ok and order:
            self.cart.clear()
            messagebox.showinfo("Thanh toán thành công", f"{msg}\nTổng thu tiền mặt: {theme.format_vnd(order['total'])}")
            self.refresh_all()

    def _checkout_qr(self):
        items = list(self.cart.values())
        ok, _msg, order = self.store.create_order(items, payment_method="QR", mark_paid=False)
        if ok and order:
            self.cart.clear()
            self.active_order = order
            self.store.active_pos_order_code = order["code"]
            self.refresh_all()

    def _handle_confirm_qr_paid(self, code: str):
        ok, msg = self.store.mark_order_paid(code)
        if ok:
            messagebox.showinfo("Đã nhận tiền", msg)
            self.active_order = None
            self.refresh_all()
        else:
            messagebox.showwarning("Thông báo", msg)

    def _handle_cancel_qr_order(self, code: str):
        if not messagebox.askyesno("Xác nhận hủy đơn", f"Bạn có chắc muốn hủy đơn {code}?"):
            return
        ok, msg = self.store.cancel_order(code)
        if ok:
            self.active_order = None
            self.refresh_all()
        else:
            messagebox.showwarning("Thông báo", msg)

if __name__ == "__main__":
    app = ctk.CTk()
    PosView(app)
    app.mainloop()