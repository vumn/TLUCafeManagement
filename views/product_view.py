from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image

from database import db_store
from views import theme


class ProductView(ctk.CTkFrame):
    """Màn hình Quản lý món ăn kết nối MySQL."""

    COL_WEIGHTS = [1, 4, 2, 2, 2]

    def __init__(self, master, store=db_store):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self.selected_category = "Tất cả"
        self.search_var = ctk.StringVar()

        # editing_id = None nghĩa là chế độ "Thêm món mới"
        self.editing_id: int | None = 1
        self.picked_image_path: str | None = None
        self._thumb_cache: dict[tuple[str, int], ctk.CTkImage] = {}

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

        # 1. Header + Thêm món
        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ctk.CTkLabel(
            header,
            text="Quản lý món ăn",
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
            text="Thêm món",
            image=theme.get_icon("plus", 18, "#FFFFFF", "#FFFFFF"),
            compound="left",
            width=126,
            height=42,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=self._switch_to_add_mode,
        ).pack(side="right")

        # 2. Search bar
        ent_search = ctk.CTkEntry(
            self.main_area,
            textvariable=self.search_var,
            placeholder_text="Tìm món…",
            height=44,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            placeholder_text_color=theme.TEXT_MUTED,
            font=theme.get_font(14),
        )
        ent_search.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        ent_search.bind("<KeyRelease>", lambda _e: self._render_table())

        # 3. Category pills
        self.cat_bar = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.cat_bar.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        # 4. Table Card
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

        thead = ctk.CTkFrame(table_card, height=44, fg_color=theme.BG_SUBTLE, corner_radius=10)
        thead.grid(row=0, column=0, sticky="ew", padx=2, pady=(2, 0))
        thead.grid_propagate(False)
        for i, w in enumerate(self.COL_WEIGHTS):
            thead.grid_columnconfigure(i, weight=w, uniform="prod_col")

        headers = [
            ("ID", "w"),
            ("Món", "w"),
            ("Danh mục", "w"),
            ("Giá", "e"),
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
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.lbl_caption.grid(row=4, column=0, sticky="ew", pady=(10, 0))

        # ==================== RIGHT FORM PANEL (360px) ====================
        right_border = ctk.CTkFrame(self, width=361, fg_color=theme.BORDER_CARD, corner_radius=0)
        right_border.grid(row=0, column=1, sticky="nsew")
        right_border.grid_propagate(False)
        right_border.grid_columnconfigure(0, weight=1)
        right_border.grid_rowconfigure(0, weight=1)

        self.right_panel = ctk.CTkFrame(right_border, fg_color=theme.BG_SURFACE, corner_radius=0)
        self.right_panel.grid(row=0, column=0, sticky="nsew", padx=(1, 0))

    # ==================== RENDERING ====================
    def refresh_all(self):
        self._render_categories()
        self._render_table()
        self._render_form_panel()

    def _get_thumb_image(self, image_path: str | None, px: int):
        if image_path and Path(image_path).is_file():
            key = (image_path, px)
            if key not in self._thumb_cache:
                pil_img = Image.open(image_path).convert("RGBA")
                self._thumb_cache[key] = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(px, px))
            return self._thumb_cache[key]
        icon_px = 22 if px <= 40 else 40
        return theme.get_icon("utensils", icon_px, "#6FA8E8", "#60A5FA")

    def _render_categories(self):
        for w in self.cat_bar.winfo_children():
            w.destroy()

        cats = ["Tất cả"] + self.store.categories
        if self.selected_category not in cats:
            self.selected_category = "Tất cả"

        for cat in cats:
            is_sel = cat == self.selected_category
            ctk.CTkButton(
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
            ).pack(side="left", padx=(0, 8))

    def _select_category(self, category: str):
        self.selected_category = category
        self._render_categories()
        self._render_table()

    def _render_table(self):
        for w in self.tbody.winfo_children():
            w.destroy()

        items = self.store.get_visible_products(
            search=self.search_var.get(),
            category=self.selected_category,
        )

        if not items:
            ctk.CTkLabel(
                self.tbody,
                text="Chưa có Món ăn nào",
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
            ).grid(row=0, column=0, pady=40)
            self.lbl_caption.configure(
                text="Hiển thị 0 món. Xóa món chỉ ẩn khỏi menu, lịch sử đơn cũ không bị ảnh hưởng."
            )
            return

        for idx, prod in enumerate(items):
            is_sel = self.editing_id == prod["id"]
            row_frame = ctk.CTkFrame(
                self.tbody,
                height=56,
                fg_color=theme.BG_SELECTED_ROW if is_sel else "transparent",
                corner_radius=8 if is_sel else 0,
            )
            row_frame.grid(row=idx * 2, column=0, sticky="ew")
            row_frame.grid_propagate(False)
            for c_idx, w in enumerate(self.COL_WEIGHTS):
                row_frame.grid_columnconfigure(c_idx, weight=w, uniform="prod_col")

            lbl_id = ctk.CTkLabel(
                row_frame,
                text=str(prod["id"]),
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            )
            lbl_id.grid(row=0, column=0, sticky="ew", padx=12, pady=12)

            # Món (thumbnail + bold name)
            name_cell = ctk.CTkFrame(row_frame, fg_color="transparent")
            name_cell.grid(row=0, column=1, sticky="ew", padx=12, pady=8)
            thumb_box = ctk.CTkFrame(name_cell, width=40, height=40, corner_radius=8, fg_color=theme.BG_THUMB)
            thumb_box.pack(side="left", padx=(0, 10))
            thumb_box.pack_propagate(False)
            thumb_lbl = ctk.CTkLabel(thumb_box, text="", image=self._get_thumb_image(prod.get("image_path"), 36))
            thumb_lbl.place(relx=0.5, rely=0.5, anchor="center")

            lbl_name = ctk.CTkLabel(
                name_cell,
                text=prod["name"],
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_name.pack(side="left", fill="x", expand=True)

            lbl_cat = ctk.CTkLabel(
                row_frame,
                text=prod["category"],
                font=theme.get_font(14),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_cat.grid(row=0, column=2, sticky="ew", padx=12)

            lbl_price = ctk.CTkLabel(
                row_frame,
                text=theme.format_vnd(prod["price"]),
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="e",
            )
            lbl_price.grid(row=0, column=3, sticky="ew", padx=12)

            badge_wrap = ctk.CTkFrame(row_frame, fg_color="transparent")
            badge_wrap.grid(row=0, column=4, sticky="w", padx=10)
            st_text = "Còn bán" if prod["available"] else "Tạm hết"
            st_var = "success" if prod["available"] else "warning"
            badge = theme.create_badge(badge_wrap, st_text, st_var)
            badge.pack(side="left")

            for widget in (row_frame, lbl_id, name_cell, thumb_box, thumb_lbl, lbl_name, lbl_cat, lbl_price, badge_wrap, badge):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _e, pid=prod["id"]: self._select_product(pid))

            ctk.CTkFrame(self.tbody, height=1, fg_color=theme.BORDER_ROW).grid(row=idx * 2 + 1, column=0, sticky="ew")

        self.lbl_caption.configure(
            text=f"Hiển thị {len(items)} món. Xóa món chỉ ẩn khỏi menu, lịch sử đơn cũ không bị ảnh hưởng."
        )

    def _select_product(self, product_id: int):
        self.editing_id = product_id
        prod = self.store.get_product_by_id(product_id)
        self.picked_image_path = prod.get("image_path") if prod else None
        self._render_table()
        self._render_form_panel()

    def _switch_to_add_mode(self):
        self.editing_id = None
        self.picked_image_path = None
        self._render_table()
        self._render_form_panel()

    def _render_form_panel(self):
        for w in self.right_panel.winfo_children():
            w.destroy()

        prod = None
        if self.editing_id is not None:
            prod = self.store.get_product_by_id(self.editing_id)
            if prod is None:
                self.editing_id = None

        container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=20)

        title_text = f"Sửa món #{prod['id']}" if prod else "Thêm món mới"
        ctk.CTkLabel(
            container,
            text=title_text,
            font=theme.get_font(18, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        # Tên món
        ctk.CTkLabel(
            container,
            text="Tên món",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.ent_name = ctk.CTkEntry(
            container,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.ent_name.pack(fill="x", pady=(0, 14))
        if prod:
            self.ent_name.insert(0, prod["name"])

        # Danh mục + nút + Danh mục
        ctk.CTkLabel(
            container,
            text="Danh mục",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        cat_row = ctk.CTkFrame(container, fg_color="transparent")
        cat_row.pack(fill="x", pady=(0, 14))
        cat_row.grid_columnconfigure(0, weight=1)

        cats = self.store.categories if self.store.categories else ["Cơm"]
        self.cmb_cat = ctk.CTkOptionMenu(
            cat_row,
            values=cats,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            button_color=theme.BORDER_BUTTON,
            button_hover_color=theme.BG_HOVER_LIGHT,
            text_color=theme.TEXT_PRIMARY,
            dropdown_fg_color=theme.BG_SURFACE,
            dropdown_text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.cmb_cat.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        if prod and prod["category"] in cats:
            self.cmb_cat.set(prod["category"])
        else:
            self.cmb_cat.set(cats[0])

        ctk.CTkButton(
            cat_row,
            text="Danh mục",
            image=theme.get_icon("plus", 16, "#12304F", "#F1F5F9"),
            compound="left",
            width=112,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13, "bold"),
            command=self._prompt_new_category,
        ).grid(row=0, column=1)

        # Giá (đ)
        ctk.CTkLabel(
            container,
            text="Giá (đ)",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.ent_price = ctk.CTkEntry(
            container,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.ent_price.pack(fill="x", pady=(0, 2))
        if prod:
            self.ent_price.insert(0, theme.format_vnd(prod["price"], with_suffix=False))
        ctk.CTkLabel(
            container,
            text="Số nguyên, từ 0 trở lên",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        # Ảnh món
        ctk.CTkLabel(
            container,
            text="Ảnh món",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        img_row = ctk.CTkFrame(container, fg_color="transparent")
        img_row.pack(fill="x", pady=(0, 14))

        self.preview_box = ctk.CTkFrame(img_row, width=96, height=96, corner_radius=8, fg_color=theme.BG_THUMB)
        self.preview_box.pack(side="left", padx=(0, 12))
        self.preview_box.pack_propagate(False)
        self.lbl_preview = ctk.CTkLabel(
            self.preview_box,
            text="",
            image=self._get_thumb_image(self.picked_image_path, 86),
        )
        self.lbl_preview.place(relx=0.5, rely=0.5, anchor="center")

        img_right = ctk.CTkFrame(img_row, fg_color="transparent")
        img_right.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            img_right,
            text="Chọn ảnh",
            width=108,
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
            command=self._choose_image,
        ).pack(anchor="w", pady=(8, 6))
        ctk.CTkLabel(
            img_right,
            text="PNG, JPG, WEBP, tối đa 5 MB",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(anchor="w")

        # Checkbox Còn bán
        self.chk_available = ctk.CTkCheckBox(
            container,
            text="Còn bán",
            font=theme.get_font(14),
            text_color=theme.TEXT_PRIMARY,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            checkbox_width=20,
            checkbox_height=20,
        )
        self.chk_available.pack(anchor="w", pady=(0, 18))
        if prod is None or prod["available"]:
            self.chk_available.select()
        else:
            self.chk_available.deselect()

        # Action Buttons
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x")
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=2)

        if prod:
            ctk.CTkButton(
                btn_row,
                text="Xóa món",
                height=44,
                corner_radius=8,
                fg_color=theme.BG_SURFACE,
                hover_color=theme.DANGER_HOVER,
                border_width=1,
                border_color=theme.DANGER_BORDER,
                text_color=theme.DANGER_TEXT,
                font=theme.get_font(14, "bold"),
                command=lambda pid=prod["id"]: self._delete_product(pid),
            ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

            ctk.CTkButton(
                btn_row,
                text="Lưu thay đổi",
                height=44,
                corner_radius=8,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                text_color="#FFFFFF",
                font=theme.get_font(14, "bold"),
                command=self._save_product,
            ).grid(row=0, column=1, sticky="ew", padx=(5, 0))
        else:
            ctk.CTkButton(
                btn_row,
                text="Hủy",
                height=44,
                corner_radius=8,
                fg_color=theme.BG_SURFACE,
                hover_color=theme.BG_HOVER_LIGHT,
                border_width=1,
                border_color=theme.BORDER_BUTTON,
                text_color=theme.TEXT_PRIMARY,
                font=theme.get_font(14),
                command=self._cancel_add_mode,
            ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

            ctk.CTkButton(
                btn_row,
                text="Thêm món",
                height=44,
                corner_radius=8,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                text_color="#FFFFFF",
                font=theme.get_font(14, "bold"),
                command=self._save_product,
            ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

    def _prompt_new_category(self):
        dlg = ctk.CTkInputDialog(text="Nhập tên danh mục mới:", title="Thêm danh mục")
        val = dlg.get_input()
        if val is not None:
            ok, msg = self.store.add_category(val)
            if ok:
                self._render_categories()
                self.cmb_cat.configure(values=self.store.categories)
                self.cmb_cat.set(msg)
            else:
                messagebox.showwarning("Danh mục", msg)

    def _choose_image(self):
        path = filedialog.askopenfilename(
            title="Chọn ảnh món ăn",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp")],
        )
        if path:
            self.picked_image_path = path
            self.lbl_preview.configure(image=self._get_thumb_image(path, 86))

    def _save_product(self):
        name = self.ent_name.get()
        cat = self.cmb_cat.get()
        price = theme.parse_vnd(self.ent_price.get())
        if price is None:
            messagebox.showwarning("Giá không hợp lệ", "Vui lòng nhập giá là số nguyên từ 0 trở lên.")
            return
        avail = bool(self.chk_available.get())
        ok, msg, saved = self.store.save_product(
            product_id=self.editing_id,
            name=name,
            category=cat,
            price=price,
            available=avail,
            image_path=self.picked_image_path,
        )
        if ok and saved:
            self.editing_id = saved["id"]
            messagebox.showinfo("Thành công", msg)
            self.refresh_all()
        else:
            messagebox.showwarning("Thông báo", msg)

    def _delete_product(self, product_id: int):
        if not messagebox.askyesno("Xóa món", "Ẩn món này khỏi menu bán hàng?"):
            return
        ok, msg = self.store.soft_delete_product(product_id)
        if ok:
            visible = self.store.get_visible_products()
            self.editing_id = visible[0]["id"] if visible else None
            self.picked_image_path = visible[0].get("image_path") if visible else None
            messagebox.showinfo("Đã xóa", msg)
            self.refresh_all()

    def _cancel_add_mode(self):
        visible = self.store.get_visible_products()
        if visible:
            self._select_product(visible[0]["id"])
        else:
            self.refresh_all()

