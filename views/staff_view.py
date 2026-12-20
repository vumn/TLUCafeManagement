from tkinter import messagebox
import customtkinter as ctk

from database import db_store
from views import theme


class StaffView(ctk.CTkFrame):
    """Màn hình Quản lý nhân viên kết nối MySQL."""

    COL_WEIGHTS = [2, 2, 2, 2, 2]

    def __init__(self, master, store=db_store):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self.selected_username = "lan.nguyen"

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
        self.main_area.grid_rowconfigure(2, weight=1)

        # 1. Header + Tạo tài khoản
        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ctk.CTkLabel(
            header,
            text="Quản lý nhân viên",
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
            text="Tạo tài khoản",
            image=theme.get_icon("plus", 18, "#FFFFFF", "#FFFFFF"),
            compound="left",
            width=152,
            height=42,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=lambda: self.ent_username.focus_set(),
        ).pack(side="right")

        # 2. Selected Staff Action Bar
        self.action_card = ctk.CTkFrame(
            self.main_area,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        self.action_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))

        # 3. Staff Table Card
        table_card = ctk.CTkFrame(
            self.main_area,
            fg_color=theme.BG_SURFACE,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_CARD,
        )
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_columnconfigure(0, weight=1)
        table_card.grid_rowconfigure(2, weight=1)

        thead = ctk.CTkFrame(table_card, height=44, fg_color=theme.BG_SUBTLE, corner_radius=10)
        thead.grid(row=0, column=0, sticky="ew", padx=2, pady=(2, 0))
        thead.grid_propagate(False)
        for i, w in enumerate(self.COL_WEIGHTS):
            thead.grid_columnconfigure(i, weight=w, uniform="staff_col")

        headers = ["Tên đăng nhập", "Họ tên", "Vai trò", "Trạng thái", "Ngày tạo"]
        for idx, title in enumerate(headers):
            ctk.CTkLabel(
                thead,
                text=title,
                font=theme.get_font(13, "bold"),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).grid(row=0, column=idx, sticky="ew", padx=12, pady=10)

        ctk.CTkFrame(table_card, height=1, fg_color=theme.BORDER_CARD).grid(row=1, column=0, sticky="ew")

        self.tbody = ctk.CTkScrollableFrame(table_card, fg_color="transparent", corner_radius=0)
        self.tbody.grid(row=2, column=0, sticky="nsew", padx=2, pady=2)
        self.tbody.grid_columnconfigure(0, weight=1)

        # 4. Footer note
        ctk.CTkLabel(
            self.main_area,
            text="Tài khoản Admin chỉ được tạo bằng script, không tạo được trên giao diện này.",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", pady=(10, 0))

        # ==================== RIGHT CREATE ACCOUNT PANEL ====================
        right_border = ctk.CTkFrame(self, width=361, fg_color=theme.BORDER_CARD, corner_radius=0)
        right_border.grid(row=0, column=1, sticky="nsew")
        right_border.grid_propagate(False)
        right_border.grid_columnconfigure(0, weight=1)
        right_border.grid_rowconfigure(0, weight=1)

        self.right_panel = ctk.CTkFrame(right_border, fg_color=theme.BG_SURFACE, corner_radius=0)
        self.right_panel.grid(row=0, column=0, sticky="nsew", padx=(1, 0))

        self._build_create_form()

    def _build_create_form(self):
        container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            container,
            text="Tạo tài khoản mới",
            font=theme.get_font(18, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        # Tên đăng nhập
        ctk.CTkLabel(
            container,
            text="Tên đăng nhập",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.ent_username = ctk.CTkEntry(
            container,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.ent_username.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(
            container,
            text="3–50 ký tự: chữ thường, số, dấu _ và .",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        # Họ tên
        ctk.CTkLabel(
            container,
            text="Họ tên",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.ent_fullname = ctk.CTkEntry(
            container,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.ent_fullname.pack(fill="x", pady=(0, 12))

        # Mật khẩu
        ctk.CTkLabel(
            container,
            text="Mật khẩu",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.ent_pw = ctk.CTkEntry(
            container,
            show="•",
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.ent_pw.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(
            container,
            text="Tối thiểu 6 ký tự",
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        # Nhập lại mật khẩu
        ctk.CTkLabel(
            container,
            text="Nhập lại mật khẩu",
            font=theme.get_font(12, "bold"),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        self.ent_pw2 = ctk.CTkEntry(
            container,
            show="•",
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            border_color=theme.BORDER_INPUT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
        )
        self.ent_pw2.pack(fill="x", pady=(0, 12))

        # Hiện mật khẩu
        self.chk_show_pw = ctk.CTkCheckBox(
            container,
            text="Hiện mật khẩu",
            font=theme.get_font(14),
            text_color=theme.TEXT_PRIMARY,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            checkbox_width=20,
            checkbox_height=20,
            command=self._toggle_pw_visibility,
        )
        self.chk_show_pw.pack(anchor="w", pady=(0, 14))

        # Vai trò info box
        role_box = ctk.CTkFrame(container, fg_color=theme.BG_SUBTLE, corner_radius=12)
        role_box.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            role_box,
            text="Vai trò",
            font=theme.get_font(14),
            text_color=theme.TEXT_MUTED,
        ).pack(side="left", padx=12, pady=12)
        ctk.CTkLabel(
            role_box,
            text="Nhân viên (Staff)",
            font=theme.get_font(14, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="right", padx=12, pady=12)

        # Buttons: Hủy | Tạo tài khoản
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x")
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=2)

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
            command=self._clear_form,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkButton(
            btn_row,
            text="Tạo tài khoản",
            height=44,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=self._handle_create_staff,
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

    # ==================== RENDERING & ACTIONS ====================
    def refresh_all(self):
        self._render_action_bar()
        self._render_table()

    def _get_selected_staff(self):
        return next((s for s in self.store.staff if s["username"] == self.selected_username), None)

    def _render_action_bar(self):
        for w in self.action_card.winfo_children():
            w.destroy()

        user = self._get_selected_staff()
        if not user and self.store.staff:
            user = self.store.staff[0]
            self.selected_username = user["username"]

        inner = ctk.CTkFrame(self.action_card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)

        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            left,
            text="Đã chọn: ",
            font=theme.get_font(14),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")
        ctk.CTkLabel(
            left,
            text=user["username"] if user else "—",
            font=theme.get_font(14, "bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        is_admin = bool(user and user["role"] == "Admin")
        is_locked = bool(user and user["status"] == "Bị khóa")
        lock_text = "Mở khóa tài khoản" if is_locked else "Khóa tài khoản"

        ctk.CTkButton(
            inner,
            text=lock_text,
            width=144,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.DANGER_HOVER,
            border_width=1,
            border_color=theme.DANGER_BORDER if not is_admin else theme.BORDER_BUTTON,
            text_color=theme.DANGER_TEXT if not is_admin else theme.TEXT_MUTED,
            font=theme.get_font(14, "bold"),
            state="disabled" if is_admin else "normal",
            command=self._handle_toggle_lock,
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            inner,
            text="Đặt lại mật khẩu",
            width=144,
            height=42,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
            command=self._handle_reset_password,
        ).pack(side="right")

    def _render_table(self):
        for w in self.tbody.winfo_children():
            w.destroy()

        for idx, staff in enumerate(self.store.staff):
            is_sel = staff["username"] == self.selected_username
            row_frame = ctk.CTkFrame(
                self.tbody,
                height=52,
                fg_color=theme.BG_SELECTED_ROW if is_sel else "transparent",
                corner_radius=8 if is_sel else 0,
            )
            row_frame.grid(row=idx * 2, column=0, sticky="ew")
            row_frame.grid_propagate(False)
            for c_idx, w in enumerate(self.COL_WEIGHTS):
                row_frame.grid_columnconfigure(c_idx, weight=w, uniform="staff_col")

            lbl_uname = ctk.CTkLabel(
                row_frame,
                text=staff["username"],
                font=theme.get_font(14, "bold"),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_uname.grid(row=0, column=0, sticky="ew", padx=12, pady=12)

            lbl_fname = ctk.CTkLabel(
                row_frame,
                text=staff["full_name"],
                font=theme.get_font(14),
                text_color=theme.TEXT_PRIMARY,
                anchor="w",
            )
            lbl_fname.grid(row=0, column=1, sticky="ew", padx=12)

            role_wrap = ctk.CTkFrame(row_frame, fg_color="transparent")
            role_wrap.grid(row=0, column=2, sticky="w", padx=10)
            role_badge = theme.create_badge(
                role_wrap,
                staff["role"],
                "admin" if staff["role"] == "Admin" else "staff",
            )
            role_badge.pack(side="left")

            st_wrap = ctk.CTkFrame(row_frame, fg_color="transparent")
            st_wrap.grid(row=0, column=3, sticky="w", padx=10)
            st_badge = theme.create_badge(
                st_wrap,
                staff["status"],
                "success" if staff["status"] == "Hoạt động" else "danger",
            )
            st_badge.pack(side="left")

            lbl_created = ctk.CTkLabel(
                row_frame,
                text=staff["created_at"],
                font=theme.get_font(14),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            )
            lbl_created.grid(row=0, column=4, sticky="ew", padx=12)

            for widget in (row_frame, lbl_uname, lbl_fname, role_wrap, role_badge, st_wrap, st_badge, lbl_created):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _e, u=staff["username"]: self._select_staff(u))

            ctk.CTkFrame(self.tbody, height=1, fg_color=theme.BORDER_ROW).grid(row=idx * 2 + 1, column=0, sticky="ew")

    def _select_staff(self, username: str):
        self.selected_username = username
        self.refresh_all()

    def _toggle_pw_visibility(self):
        ch = "" if self.chk_show_pw.get() else "•"
        self.ent_pw.configure(show=ch)
        self.ent_pw2.configure(show=ch)

    def _clear_form(self):
        self.ent_username.delete(0, "end")
        self.ent_fullname.delete(0, "end")
        self.ent_pw.delete(0, "end")
        self.ent_pw2.delete(0, "end")

    def _handle_create_staff(self):
        ok, msg, created = self.store.create_staff_account(
            username=self.ent_username.get(),
            full_name=self.ent_fullname.get(),
            password=self.ent_pw.get(),
            confirm_pw=self.ent_pw2.get(),
        )
        if ok and created:
            self._clear_form()
            self.selected_username = created["username"]
            messagebox.showinfo("Tạo tài khoản", msg)
            self.refresh_all()
        else:
            messagebox.showwarning("Không thể tạo tài khoản", msg)

    def _handle_toggle_lock(self):
        user = self._get_selected_staff()
        if not user:
            return
        action_word = "mở khóa" if user["status"] == "Bị khóa" else "khóa"
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn {action_word} tài khoản '{user['username']}'?"):
            return
        ok, msg = self.store.toggle_staff_lock(user["username"])
        if ok:
            self.refresh_all()
        else:
            messagebox.showwarning("Thông báo", msg)

    def _handle_reset_password(self):
        user = self._get_selected_staff()
        if not user:
            return
        dlg = ctk.CTkInputDialog(
            text=f"Nhập mật khẩu mới cho '{user['username']}' (tối thiểu 6 ký tự):",
            title="Đặt lại mật khẩu",
        )
        new_pw = dlg.get_input()
        if new_pw is None:
            return
        if len(new_pw) < 6:
            messagebox.showwarning("Mật khẩu yếu", "Mật khẩu mới phải từ 6 ký tự trở lên.")
            return
        ok, msg = self.store.reset_staff_password(user["username"], new_pw)
        if ok:
            messagebox.showinfo("Thành công", msg)

