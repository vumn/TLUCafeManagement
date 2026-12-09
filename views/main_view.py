from tkinter import messagebox
import customtkinter as ctk

from database import db_store
from views import theme
from views.pos_view import PosView
from views.orders_view import OrdersView
from views.product_view import ProductView
from views.staff_view import StaffView
from views.report_view import ReportView


class MainView(ctk.CTkFrame):
    """Khung điều hướng chính (Sidebar + Content) kết nối MySQL."""

    def __init__(self, master, store=db_store, on_logout=None):
        super().__init__(master, fg_color=theme.BG_MAIN, corner_radius=0)
        self.store = store
        self.on_logout = on_logout
        self.current_tab = "pos"
        self.nav_buttons: dict[str, tuple[ctk.CTkButton, str]] = {}
        self.views: dict[str, ctk.CTkFrame] = {}

        self._build_layout()
        self.switch_tab("pos")

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ==================== SIDEBAR (220px) ====================
        sidebar_border = ctk.CTkFrame(self, width=221, fg_color=theme.BORDER_CARD, corner_radius=0)
        sidebar_border.grid(row=0, column=0, sticky="nsew")
        sidebar_border.grid_propagate(False)
        sidebar_border.grid_columnconfigure(0, weight=1)
        sidebar_border.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(sidebar_border, fg_color=theme.BG_SIDEBAR, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 1)) 
        # 1. Brand Logo + Name
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=16, pady=(20, 18))

        logo_box = ctk.CTkFrame(brand, width=40, height=40, corner_radius=10, fg_color=theme.ACCENT)
        logo_box.pack(side="left", padx=(0, 10))
        logo_box.pack_propagate(False)
        ctk.CTkLabel(
            logo_box,
            text="",
            image=theme.get_icon("utensils", 22, "#FFFFFF", "#FFFFFF"),
        ).place(relx=0.5, rely=0.5, anchor="center")

        brand_txt = ctk.CTkFrame(brand, fg_color="transparent")
        brand_txt.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            brand_txt,
            text=self.store.canteen_info["name"],
            font=theme.get_font(16, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            brand_txt,
            text=self.store.canteen_info["subtitle"],
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x")

        # 2. Navigation Links
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="x", padx=14)

        self._add_nav_btn(nav_frame, "pos", "Bán hàng", "cart")
        self._add_nav_btn(nav_frame, "orders", "Đơn hàng", "orders")

        is_admin = str(self.store.current_user.get("role", "Admin")).lower() == "admin"
        if is_admin:
            ctk.CTkLabel(
                nav_frame,
                text="QUẢN LÝ",
                font=theme.get_font(11, "bold"),
                text_color=theme.TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", padx=12, pady=(14, 4))

            self._add_nav_btn(nav_frame, "products", "Món ăn", "utensils")
            self._add_nav_btn(nav_frame, "staff", "Nhân viên", "users")
            self._add_nav_btn(nav_frame, "reports", "Báo cáo", "chart")

        # 3. Bottom User Profile Card
        user_card = ctk.CTkFrame(self.sidebar, fg_color=theme.BG_SURFACE, corner_radius=12)
        user_card.pack(side="bottom", fill="x", padx=14, pady=18)

        u_info = ctk.CTkFrame(user_card, fg_color="transparent")
        u_info.pack(fill="x", padx=12, pady=(12, 10))

        full_name = self.store.current_user.get("full_name", "Minh Trần")
        initial = full_name.strip()[0].upper() if full_name.strip() else "U"

        avatar = ctk.CTkFrame(u_info, width=36, height=36, corner_radius=18, fg_color=theme.ACCENT)
        avatar.pack(side="left", padx=(0, 10))
        avatar.pack_propagate(False)
        ctk.CTkLabel(
            avatar,
            text=initial,
            font=theme.get_font(14, "bold"),
            text_color="#FFFFFF",
        ).place(relx=0.5, rely=0.5, anchor="center")

        u_txt = ctk.CTkFrame(u_info, fg_color="transparent")
        u_txt.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            u_txt,
            text=full_name,
            font=theme.get_font(14, "bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            u_txt,
            text=self.store.current_user.get("role", "Admin"),
            font=theme.get_font(12),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x")

        ctk.CTkButton(
            user_card,
            text="Đổi mật khẩu",
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13),
            command=self._open_change_password_dialog,
        ).pack(fill="x", padx=12, pady=(0, 8))

        bot_actions = ctk.CTkFrame(user_card, fg_color="transparent")
        bot_actions.pack(fill="x", padx=12, pady=(0, 12))
        bot_actions.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            bot_actions,
            text="",
            image=theme.get_icon("moon", 18, "#12304F", "#F1F5F9"),
            width=42,
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            command=self._toggle_appearance_mode,
        ).grid(row=0, column=0, padx=(0, 8))

        ctk.CTkButton(
            bot_actions,
            text="Đăng xuất",
            height=40,
            corner_radius=8,
            fg_color=theme.BG_SURFACE,
            hover_color=theme.BG_HOVER_LIGHT,
            border_width=1,
            border_color=theme.BORDER_BUTTON,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(13),
            command=self._handle_logout,
        ).grid(row=0, column=1, sticky="ew")

        # ==================== CONTENT CONTAINER ====================
        self.content_area = ctk.CTkFrame(self, fg_color=theme.BG_MAIN, corner_radius=0)
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)

    def _add_nav_btn(self, parent, key: str, label: str, icon_name: str):
        btn = ctk.CTkButton(
            parent,
            text=label,
            image=theme.get_icon(icon_name, 20, "#12304F", "#F1F5F9"),
            compound="left",
            anchor="w",
            height=44,
            corner_radius=10,
            fg_color="transparent",
            hover_color=theme.BG_HOVER_LIGHT,
            text_color=theme.TEXT_PRIMARY,
            font=theme.get_font(14),
            command=lambda k=key: self.switch_tab(k),
        )
        btn.pack(fill="x", pady=2)
        self.nav_buttons[key] = (btn, icon_name)

    def switch_tab(self, key: str):
        if key not in self.nav_buttons:
            key = "pos"
        self.current_tab = key

        for k, (btn, icon_name) in self.nav_buttons.items():
            active = k == key
            btn.configure(
                fg_color=theme.ACCENT if active else "transparent",
                hover_color=theme.ACCENT_HOVER if active else theme.BG_HOVER_LIGHT,
                text_color="#FFFFFF" if active else theme.TEXT_PRIMARY,
                font=theme.get_font(14, "bold" if active else "normal"),
                image=theme.get_icon(icon_name, 20, "#FFFFFF", "#FFFFFF")
                if active
                else theme.get_icon(icon_name, 20, "#12304F", "#F1F5F9"),
            )

        if key not in self.views:
            if key == "pos":
                self.views[key] = PosView(self.content_area, store=self.store)
            elif key == "orders":
                self.views[key] = OrdersView(self.content_area, store=self.store, on_open_qr=self._open_order_qr_in_pos)
            elif key == "products":
                self.views[key] = ProductView(self.content_area, store=self.store)
            elif key == "staff":
                self.views[key] = StaffView(self.content_area, store=self.store)
            elif key == "reports":
                self.views[key] = ReportView(self.content_area, store=self.store)

        for k, view in self.views.items():
            if k == key:
                view.grid(row=0, column=0, sticky="nsew")
                if hasattr(view, "refresh_all"):
                    view.refresh_all()
            else:
                view.grid_forget()

    def _open_order_qr_in_pos(self, order_code: str):
        self.switch_tab("pos")
        pos_view = self.views.get("pos")
        if isinstance(pos_view, PosView):
            pos_view.load_qr_order(order_code)

    @staticmethod
    def _toggle_appearance_mode():
        current = ctk.get_appearance_mode()
        ctk.set_appearance_mode("Dark" if current == "Light" else "Light")

    def _open_change_password_dialog(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Đổi mật khẩu")
        dlg.geometry("360x320")
        dlg.resizable(False, False)
        dlg.configure(fg_color=theme.BG_SURFACE)
        dlg.transient(self.winfo_toplevel())
        dlg.grab_set()

        wrap = ctk.CTkFrame(dlg, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(wrap, text="Đổi mật khẩu", font=theme.get_font(18, "bold"), text_color=theme.TEXT_PRIMARY).pack(
            anchor="w", pady=(0, 12)
        )

        ctk.CTkLabel(wrap, text="Mật khẩu hiện tại", font=theme.get_font(12, "bold"), text_color=theme.TEXT_MUTED).pack(
            anchor="w"
        )
        ent_old = ctk.CTkEntry(wrap, show="•", height=38, border_color=theme.BORDER_INPUT)
        ent_old.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(wrap, text="Mật khẩu mới", font=theme.get_font(12, "bold"), text_color=theme.TEXT_MUTED).pack(
            anchor="w"
        )
        ent_new = ctk.CTkEntry(wrap, show="•", height=38, border_color=theme.BORDER_INPUT)
        ent_new.pack(fill="x", pady=(4, 16))

        def submit():
            ok, msg = self.store.change_current_password(ent_old.get(), ent_new.get())
            if ok:
                messagebox.showinfo("Thành công", msg, parent=dlg)
                dlg.destroy()
            else:
                messagebox.showwarning("Lỗi", msg, parent=dlg)

        ctk.CTkButton(
            wrap,
            text="Cập nhật mật khẩu",
            height=42,
            corner_radius=8,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color="#FFFFFF",
            font=theme.get_font(14, "bold"),
            command=submit,
        ).pack(fill="x")

    def _handle_logout(self):
        if callable(self.on_logout):
            self.on_logout()
        else:
            if messagebox.askyesno("Đăng xuất", "Bạn có muốn đóng phiên làm việc hiện tại?"):
                self.winfo_toplevel().destroy()
