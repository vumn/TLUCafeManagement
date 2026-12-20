from datetime import datetime
from pathlib import Path
from tkinter import messagebox
import customtkinter as ctk
from PIL import Image

from database import db_store
from services import vietqr_service
from views import theme
from views.invoice_dialog import InvoiceDialog


class PosView(ctk.CTkFrame):
    """Màn hình Bán hàng hỗ trợ nhiều tab đơn hàng cùng lúc, thanh toán VietQR & in hóa đơn."""

    def __init__(self, master, store=db_store):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self.selected_category = "Tất cả"
        self.search_var = ctk.StringVar()
        self._img_cache: dict[str, ctk.CTkImage] = {}

        # Quản lý nhiều tab đơn hàng độc lập:
        # Mỗi tab gồm: {"tab_id": int, "title": str, "active_order": dict|None, "cart": dict[int, dict]}
        self._next_tab_seq = 1
        self.tabs: list[dict] = []
        self.active_tab_id: int = 0

        # Mặc định khi đăng nhập vào là tab đơn mới với giỏ hàng trống
        first_tab = self._create_tab_entry()
        self.active_tab_id = first_tab["tab_id"]

        self._build_layout()
        self.refresh_all()

    # ==================== TAB STATE HELPERS ====================
    def _create_tab_entry(self, active_order: dict | None = None) -> dict:
        seq = self._next_tab_seq
        self._next_tab_seq += 1
        tab = {
            "tab_id": seq,
            "title": f"Đơn {seq}",
            "active_order": active_order,
            "cart": {},
        }
        self.tabs.append(tab)
        return tab

    @property
    def current_tab(self) -> dict:
        for t in self.tabs:
            if t["tab_id"] == self.active_tab_id:
                return t
        if not self.tabs:
            t = self._create_tab_entry()
            self.active_tab_id = t["tab_id"]
            return t
        self.active_tab_id = self.tabs[0]["tab_id"]
        return self.tabs[0]

    @property
    def active_order(self) -> dict | None:
        return self.current_tab["active_order"]

    @active_order.setter
    def active_order(self, value: dict | None):
        self.current_tab["active_order"] = value

    @property
    def cart(self) -> dict[int, dict]:
        return self.current_tab["cart"]

    def add_order_tab(self, switch_to: bool = True) -> dict:
        tab = self._create_tab_entry()
        if switch_to:
            self.active_tab_id = tab["tab_id"]
        self.refresh_all()
        return tab

    def switch_order_tab(self, tab_id: int):
        if any(t["tab_id"] == tab_id for t in self.tabs):
            self.active_tab_id = tab_id
            self.refresh_all()

    def close_order_tab(self, tab_id: int):
        target = next((t for t in self.tabs if t["tab_id"] == tab_id), None)
        if not target:
            return

        if len(self.tabs) == 1:
            # Nếu chỉ còn 1 tab, làm trống tab đó thành đơn mới
            target["active_order"] = None
            target["cart"].clear()
            target["title"] = f"Đơn {self._next_tab_seq}"
            self._next_tab_seq += 1
            self.refresh_all()
            return

        idx = self.tabs.index(target)
        self.tabs.pop(idx)
        if self.active_tab_id == tab_id:
            new_idx = min(idx, len(self.tabs) - 1)
            self.active_tab_id = self.tabs[new_idx]["tab_id"]
        self.refresh_all()

    def load_qr_order(self, order_code: str):
        order = self.store.get_order_by_code(order_code)
        if not order:
            return
        self.store.active_pos_order_code = order_code

        # Nếu đơn này đã mở sẵn ở 1 tab -> chuyển thẳng sang tab đó
        for t in self.tabs:
            if t["active_order"] and t["active_order"]["code"] == order_code:
                t["active_order"] = order
                self.active_tab_id = t["tab_id"]
                self.refresh_all()
                return

        # Nếu tab hiện tại đang trống -> tái sử dụng; ngược lại mở tab mới để không mất đơn đang chọn
        cur = self.current_tab
        if cur["active_order"] is None and not cur["cart"]:
            cur["active_order"] = order
        else:
            new_tab = self._create_tab_entry(active_order=order)
            self.active_tab_id = new_tab["tab_id"]
        self.refresh_all()

    # ==================== LAYOUT ====================
    def _build_layout(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)

        # ==================== LEFT / CENTER MAIN AREA ====================
        self.main_area = ctk.CTkFrame(self, fg_color=theme.BG_MAIN, corner_radius=0)
        self.main_area.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(4, weight=1)

        # 1. Header
        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(
            header,
            text="Bán hàng",
            font=theme.get_font(22, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        self.btn_new_order = ctk.CTkButton(
            header,
            text="+ Thêm tab đơn",
            height=34,
            width=124,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(13, "bold"),
            command=self.add_order_tab,
        )
        self.btn_new_order.pack(side="right", padx=(12, 0))

        ctk.CTkLabel(
            header,
            text=self.store.canteen_info["current_date_display"],
            font=theme.get_font(13),
            text_color=theme.TEXT_MUTED,
        ).pack(side="right", pady=(4, 0))

        # 2. Multi-Order Tabs Bar
        self.tabs_bar = ctk.CTkFrame(
            self.main_area,
            fg_color=theme.BG_SURFACE,
            corner_radius=10,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        self.tabs_bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        # 3. Search input with icon
        search_box = ctk.CTkFrame(
            self.main_area,
            height=44,
            fg_color=theme.BG_SURFACE,
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER_INPUT,
        )
        search_box.grid(row=2, column=0, sticky="ew", pady=(0, 12))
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

        # 4. Category pills
        self.cat_bar = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.cat_bar.grid(row=3, column=0, sticky="ew", pady=(0, 12))

        # 5. Scrollable Product Grid
        self.grid_scroll = ctk.CTkScrollableFrame(
            self.main_area,
            fg_color="transparent",
            corner_radius=0,
        )
        self.grid_scroll.grid(row=4, column=0, sticky="nsew")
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
        # Đồng bộ trạng thái đơn chờ thanh toán cho tất cả các tab đang mở
        for t in self.tabs:
            if t["active_order"] is not None:
                refreshed = self.store.get_order_by_code(t["active_order"]["code"])
                if not refreshed or refreshed["status"] != "Chờ thanh toán":
                    t["active_order"] = None
                else:
                    t["active_order"] = refreshed

        self._render_tabs_bar()
        self._render_categories()
        self._render_products()
        self._render_right_panel()

    def _tab_display_label(self, tab: dict) -> str:
        if tab["active_order"] is not None:
            return f"{tab['active_order']['code']} • QR"
        total_qty = sum(i["qty"] for i in tab["cart"].values())
        if total_qty > 0:
            return f"{tab['title']} ({total_qty})"
        return tab["title"]

    def _render_tabs_bar(self):
        for w in self.tabs_bar.winfo_children():
            w.destroy()

        inner = ctk.CTkFrame(self.tabs_bar, fg_color="transparent")
        inner.pack(fill="x", padx=8, pady=6)

        for tab in self.tabs:
            tid = tab["tab_id"]
            is_active = tid == self.active_tab_id
            pill = ctk.CTkFrame(
                inner,
                fg_color=theme.ACCENT if is_active else theme.BG_SUBTLE,
                corner_radius=8,
                border_width=0 if is_active else 1,
                border_color=theme.BORDER_BUTTON,
            )
            pill.pack(side="left", padx=(0, 6))

            btn_select = ctk.CTkButton(
                pill,
                text=self._tab_display_label(tab),
                width=0,
                height=32,
                corner_radius=8,
                fg_color="transparent",
                hover_color=theme.ACCENT_HOVER if is_active else theme.BG_HOVER_LIGHT,
                text_color="#FFFFFF" if is_active else theme.TEXT_PRIMARY,
                font=theme.get_font(13, "bold" if is_active else "normal"),
                command=lambda target_id=tid: self.switch_order_tab(target_id),
            )
            btn_select.pack(side="left", padx=(4, 0))

            btn_close = ctk.CTkButton(
                pill,
                text="×",
                width=24,
                height=24,
                corner_radius=6,
                fg_color="transparent",
                hover_color=theme.ACCENT_HOVER if is_active else theme.DANGER_HOVER,
                text_color="#FFFFFF" if is_active else theme.TEXT_MUTED,
                font=theme.get_font(14, "bold"),
                command=lambda target_id=tid: self.close_order_tab(target_id),
            )
            btn_close.pack(side="left", padx=(0, 4), pady=2)

        ctk.CTkButton(
            inner,
            text="+",
            width=34,
            height=32,
            corner_radius=8,
            fg_color=theme.BG_SUBTLE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(16, "bold"),
            command=self.add_order_tab,
        ).pack(side="left")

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
        if not items:
            empty_box = ctk.CTkFrame(
                self.grid_scroll,
                fg_color=theme.BG_SURFACE,
                corner_radius=12,
                border_width=1,
                border_color=theme.BORDER_CARD,
            )
            empty_box.grid(row=0, column=0, columnspan=3, sticky="ew", padx=7, pady=24)
            ctk.CTkLabel(
                empty_box,
                text="Chưa có Món ăn nào",
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
            ).pack(pady=36)
            return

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
        # Nếu tab hiện tại đang ở màn chờ thanh toán QR, tự động mở tab giỏ hàng mới để giữ nguyên đơn QR cũ
        if self.active_order is not None:
            new_tab = self._create_tab_entry()
            self.active_tab_id = new_tab["tab_id"]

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
        self._render_tabs_bar()
        self._render_products()
        self._render_right_panel()

    def _clear_current_cart(self):
        self.current_tab["active_order"] = None
        self.current_tab["cart"].clear()
        self._render_tabs_bar()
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
        container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=18)

        # Header: Đơn DH000123 + Chờ thanh toán
        hdr = ctk.CTkFrame(container, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 12))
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
        items_frame.pack(fill="x", pady=(0, 8))
        for item in order["items"]:
            row = ctk.CTkFrame(items_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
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
        ctk.CTkFrame(container, height=1, fg_color=theme.BORDER_CARD).pack(fill="x", pady=(6, 8))
        tot_row = ctk.CTkFrame(container, fg_color="transparent")
        tot_row.pack(fill="x", pady=(0, 10))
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
        qr_box.pack(fill="x", pady=(0, 12))

        qr_white = ctk.CTkFrame(
            qr_box,
            width=184,
            height=184,
            fg_color="#FFFFFF",
            corner_radius=8,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
        )
        qr_white.pack(pady=(12, 6))
        qr_white.pack_propagate(False)

        qr_lbl = ctk.CTkLabel(
            qr_white,
            text="Đang tạo mã VietQR...",
            font=theme.get_font(12),
            text_color="#4F6580",
            wraplength=164,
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
                target_width=168,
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
        ck_row.pack(pady=(0, 10))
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
        btn_row.pack(fill="x", pady=(0, 8))
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=2)

        ctk.CTkButton(
            btn_row,
            text="Hủy đơn",
            height=44,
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
            height=44,
            corner_radius=8,
            fg_color=theme.GREEN_BTN,
            hover_color=theme.GREEN_BTN_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=lambda: self._handle_confirm_qr_paid(order["code"]),
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

        # Nút Xem & In hóa đơn ngay trên màn QR
        ctk.CTkButton(
            container,
            text="Xem & In hóa đơn",
            image=theme.get_icon("printer", 17, "#12304F", "#F1F5F9"),
            compound="left",
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13, "bold"),
            command=lambda o=order: InvoiceDialog(self, o),
        ).pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(
            container,
            text="Chỉ bấm Đã nhận tiền sau khi đối chiếu tiền về trên ứng dụng ngân hàng.",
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
            text=f"Giỏ hàng • {self.current_tab['title']}",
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
                command=self._clear_current_cart,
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
        tot_row.pack(fill="x", pady=(0, 12))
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

        # Nút Xem phiếu tạm tính / Tạo hóa đơn nháp
        ctk.CTkButton(
            container,
            text="Xem phiếu tạm tính",
            image=theme.get_icon("printer", 17, "#12304F", "#F1F5F9"),
            compound="left",
            height=38,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY if self.cart else theme.TEXT_MUTED,
            font=theme.get_font(13, "bold"),
            state="normal" if self.cart else "disabled",
            command=self._preview_draft_invoice,
        ).pack(fill="x", pady=(0, 8))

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

    # ==================== ACTIONS ====================
    def _change_cart_qty(self, pid: int, delta: int):
        if pid not in self.cart:
            return
        self.cart[pid]["qty"] += delta
        if self.cart[pid]["qty"] <= 0:
            del self.cart[pid]
        self._render_tabs_bar()
        self._render_products()
        self._render_right_panel()

    def _preview_draft_invoice(self):
        if not self.cart:
            return
        now = datetime.now()
        draft_order = {
            "code": f"TAM-{self.current_tab['tab_id']:03d}",
            "time": now.strftime("%H:%M"),
            "date": now.strftime("%d/%m/%Y"),
            "staff_name": self.store.current_user.get("full_name", "Nhân viên"),
            "payment_method": "Chưa thanh toán",
            "status": "Phiếu tạm tính",
            "total": sum(i["qty"] * i["price"] for i in self.cart.values()),
            "items": list(self.cart.values()),
        }
        InvoiceDialog(self, draft_order)

    def _checkout_cash(self):
        items = list(self.cart.values())
        ok, msg, order = self.store.create_order(items, payment_method="Tiền mặt", mark_paid=True)
        if ok and order:
            self.close_order_tab(self.active_tab_id)
            InvoiceDialog(self, order)
        else:
            messagebox.showwarning("Không thể tạo đơn", msg)

    def _checkout_qr(self):
        items = list(self.cart.values())
        ok, msg, order = self.store.create_order(items, payment_method="QR", mark_paid=False)
        if ok and order:
            self.current_tab["cart"].clear()
            self.current_tab["active_order"] = order
            self.store.active_pos_order_code = order["code"]
            self.refresh_all()
        else:
            messagebox.showwarning("Không thể tạo đơn", msg)

    def _handle_confirm_qr_paid(self, code: str):
        ok, msg = self.store.mark_order_paid(code)
        if ok:
            paid_order = self.store.get_order_by_code(code)
            self.close_order_tab(self.active_tab_id)
            if paid_order:
                InvoiceDialog(self, paid_order)
        else:
            messagebox.showwarning("Thông báo", msg)

    def _handle_cancel_qr_order(self, code: str):
        if not messagebox.askyesno("Xác nhận hủy đơn", f"Bạn có chắc muốn hủy đơn {code}?"):
            return
        ok, msg = self.store.cancel_order(code)
        if ok:
            self.close_order_tab(self.active_tab_id)
        else:
            messagebox.showwarning("Thông báo", msg)