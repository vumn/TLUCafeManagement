import customtkinter as ctk
from tkinter import messagebox
from database.db import db

ctk.set_appearance_mode("Light")


def format_money(value):
    """20000 -> '20.000đ'"""
    return f"{float(value or 0):,.0f}".replace(",", ".") + "đ"


class MainView(ctk.CTkFrame):
    # ===== Bảng màu (đồng bộ với LoginView) =====
    BG_COLOR = "#F3F4F6"
    CARD_COLOR = "#FFFFFF"
    TEXT_COLOR = "#1E3A8A"
    BLUE_COLOR = "#0056B3"
    RED_COLOR = "#D90429"
    HOVER_COLOR = "#B8001F"
    BORDER_COLOR = "#EAECEF"
    MUTED_COLOR = "#9CA3AF"
    MENU_HOVER = "#E8F0FB"

    ROLE_LABELS = {"admin": "Quản lý", "staff": "Nhân viên"}

    # (key, tên hiển thị, icon, các role được phép truy cập)
    # => Muốn thêm chức năng mới / đổi phân quyền chỉ cần sửa danh sách này
    MENU_ITEMS = [
        ("dashboard", "Tổng quan",         "🏠", ("admin",)),
        ("pos",       "Bán hàng",          "🛒", ("admin", "staff")),
        ("orders",    "Lịch sử hóa đơn",   "🧾", ("admin", "staff")),
        ("products",  "Quản lý thực đơn",  "🍵", ("admin",)),
        ("reports",   "Báo cáo doanh thu", "📊", ("admin",)),
        ("users",     "Quản lý nhân viên", "👥", ("admin",)),
    ]

    def __init__(self, master, user, on_logout):
        super().__init__(master, fg_color=self.BG_COLOR, corner_radius=0)
        self.user = user                  # dict: user_id, username, full_name, role
        self.on_logout = on_logout
        self.role = user.get("role", "staff")

        self.menu_buttons = {}            # key -> CTkButton
        self.page_builders = {}           # key -> hàm tạo trang (do view khác đăng ký)
        self.current_page = None
        self.page_widget = None

        self.pack(fill="both", expand=True)
        self._build_ui()

        # Trang mặc định: admin -> Tổng quan, staff -> Bán hàng
        self.show_page("dashboard" if self.role == "admin" else "pos")

    # ------------------------------------------------------------------
    # Cho phép các view khác (POS, Sản phẩm...) cắm vào màn hình chính:
    #   main.register_page("pos", lambda parent, user: PosView(parent, user))
    # ------------------------------------------------------------------
    def register_page(self, key, builder):
        self.page_builders[key] = builder

    def _allowed_items(self):
        return [item for item in self.MENU_ITEMS if self.role in item[3]]

    # ================= DỰNG GIAO DIỆN =================
    def _build_ui(self):
        self._build_sidebar()

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True, padx=(0, 15), pady=15)

        self._build_header(right)

        self.content = ctk.CTkFrame(right, fg_color="transparent")
        self.content.pack(fill="both", expand=True, pady=(12, 0))

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(
            self,
            width=250,
            fg_color=self.CARD_COLOR,
            corner_radius=15,
            border_width=2,
            border_color=self.BORDER_COLOR
        )
        sidebar.pack(side="left", fill="y", padx=15, pady=15)
        sidebar.pack_propagate(False)  # cố định chiều rộng

        # Footer + nút đăng xuất (pack trước để nằm dưới cùng)
        ctk.CTkLabel(
            sidebar,
            text="© 2026 Nhom 2 Python",
            font=("Arial", 11),
            text_color=self.MUTED_COLOR
        ).pack(side="bottom", pady=(0, 15))

        ctk.CTkButton(
            sidebar,
            text="ĐĂNG XUẤT",
            height=40,
            fg_color=self.RED_COLOR,
            hover_color=self.HOVER_COLOR,
            text_color="#FFFFFF",
            corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=self.handle_logout
        ).pack(side="bottom", fill="x", padx=20, pady=(0, 10))

        # Tiêu đề
        ctk.CTkLabel(
            sidebar,
            text="TLU CAFÉTERIA",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=self.TEXT_COLOR
        ).pack(pady=(28, 2))

        # Thông tin người dùng
        ctk.CTkLabel(
            sidebar,
            text=self.user.get("full_name", ""),
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=self.BLUE_COLOR
        ).pack()

        ctk.CTkLabel(
            sidebar,
            text=self.ROLE_LABELS.get(self.role, self.role),
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.MUTED_COLOR
        ).pack(pady=(0, 18))

        # Menu (chỉ hiện các mục role hiện tại được phép)
        for key, label, icon, _roles in self._allowed_items():
            btn = ctk.CTkButton(
                sidebar,
                text=f"{icon}   {label}",
                anchor="w",
                height=42,
                corner_radius=8,
                fg_color="transparent",
                text_color=self.TEXT_COLOR,
                hover_color=self.MENU_HOVER,
                font=ctk.CTkFont(family="Segoe UI", size=14),
                command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", padx=20, pady=3)
            self.menu_buttons[key] = btn

    def _build_header(self, parent):
        self.header = ctk.CTkFrame(
            parent,
            height=64,
            fg_color=self.CARD_COLOR,
            corner_radius=15,
            border_width=2,
            border_color=self.BORDER_COLOR
        )
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self.lbl_title = ctk.CTkLabel(
            self.header,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=self.TEXT_COLOR
        )
        self.lbl_title.pack(side="left", padx=25)

        ctk.CTkLabel(
            self.header,
            text=f"Xin chào, {self.user.get('full_name', '')}",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=self.BLUE_COLOR
        ).pack(side="right", padx=25)

    # ================= ĐIỀU HƯỚNG =================
    def show_page(self, key):
        item = next((i for i in self.MENU_ITEMS if i[0] == key), None)
        if item is None:
            return

        # Kiểm tra quyền thêm một lần nữa (phòng khi gọi show_page trực tiếp)
        if self.role not in item[3]:
            messagebox.showwarning(
                "Không có quyền", "Bạn không có quyền truy cập chức năng này!"
            )
            return

        # Đổi màu nút menu đang chọn
        for k, btn in self.menu_buttons.items():
            if k == key:
                btn.configure(
                    fg_color=self.BLUE_COLOR,
                    text_color="#FFFFFF",
                    hover_color=self.BLUE_COLOR
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=self.TEXT_COLOR,
                    hover_color=self.MENU_HOVER
                )

        # Xoá trang cũ
        if self.page_widget is not None:
            self.page_widget.destroy()
            self.page_widget = None

        self.current_page = key
        self.lbl_title.configure(text=item[1])

        # Dựng trang mới
        if key in self.page_builders:
            self.page_widget = self.page_builders[key](self.content, self.user)
        elif key == "dashboard":
            self.page_widget = self._build_dashboard()
        else:
            self.page_widget = self._build_placeholder(item[2], item[1])

        self.page_widget.pack(fill="both", expand=True)

    # ================= CÁC TRANG =================
    def _new_card(self):
        return ctk.CTkFrame(
            self.content,
            fg_color=self.CARD_COLOR,
            corner_radius=15,
            border_width=2,
            border_color=self.BORDER_COLOR
        )

    def _build_placeholder(self, icon, title):
        card = self._new_card()
        ctk.CTkLabel(
            card, text=icon, font=ctk.CTkFont(size=48)
        ).pack(pady=(140, 10))
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=self.TEXT_COLOR
        ).pack()
        ctk.CTkLabel(
            card,
            text="Chức năng đang được phát triển",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=self.MUTED_COLOR
        ).pack(pady=(4, 0))
        return card

    def _build_dashboard(self):
        page = ctk.CTkFrame(self.content, fg_color="transparent")

        # --- Lấy số liệu (fetch_* trả None / [] nếu lỗi kết nối) ---
        today = db.fetch_one(
            """
            SELECT COALESCE(SUM(total_amount), 0) AS revenue, COUNT(*) AS cnt
            FROM orders WHERE DATE(order_date) = CURDATE()
            """
        ) or {"revenue": 0, "cnt": 0}

        paused = db.fetch_one(
            "SELECT COUNT(*) AS cnt FROM products WHERE status = 0"
        ) or {"cnt": 0}

        low_stock = db.fetch_all(
            """
            SELECT product_name, stock_quantity
            FROM products
            WHERE product_type = 'packaged' AND stock_quantity <= 5
            ORDER BY stock_quantity ASC, product_name ASC
            LIMIT 8
            """
        )

        # --- Hàng thẻ thống kê ---
        stats = ctk.CTkFrame(page, fg_color="transparent")
        stats.pack(fill="x")
        stats.grid_columnconfigure((0, 1, 2), weight=1, uniform="stat")

        self._stat_card(stats, 0, "Doanh thu hôm nay",
                        format_money(today["revenue"]), self.BLUE_COLOR)
        self._stat_card(stats, 1, "Số hóa đơn hôm nay",
                        str(today["cnt"]), self.TEXT_COLOR)
        self._stat_card(stats, 2, "Món đang ngưng phục vụ / hết hàng",
                        str(paused["cnt"]), self.RED_COLOR)

        # --- Danh sách sắp hết hàng ---
        card = ctk.CTkFrame(
            page,
            fg_color=self.CARD_COLOR,
            corner_radius=15,
            border_width=2,
            border_color=self.BORDER_COLOR
        )
        card.pack(fill="both", expand=True, pady=(12, 0))

        ctk.CTkLabel(
            card,
            text="Hàng đóng gói sắp hết (tồn ≤ 5)",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=self.TEXT_COLOR
        ).pack(anchor="w", padx=25, pady=(20, 10))

        if not low_stock:
            ctk.CTkLabel(
                card,
                text="Không có mặt hàng nào sắp hết.",
                font=ctk.CTkFont(family="Segoe UI", size=13),
                text_color=self.MUTED_COLOR
            ).pack(anchor="w", padx=25)
        else:
            for row in low_stock:
                qty = row["stock_quantity"] or 0
                line = ctk.CTkFrame(card, fg_color="transparent")
                line.pack(fill="x", padx=25, pady=2)
                ctk.CTkLabel(
                    line,
                    text=row["product_name"],
                    font=ctk.CTkFont(family="Segoe UI", size=13),
                    text_color=self.TEXT_COLOR
                ).pack(side="left")
                ctk.CTkLabel(
                    line,
                    text="Hết hàng" if qty == 0 else f"Còn {qty}",
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                    text_color=self.RED_COLOR if qty == 0 else self.BLUE_COLOR
                ).pack(side="right")

        return page

    def _stat_card(self, parent, col, title, value, color):
        card = ctk.CTkFrame(
            parent,
            height=110,
            fg_color=self.CARD_COLOR,
            corner_radius=15,
            border_width=2,
            border_color=self.BORDER_COLOR
        )
        card.grid(row=0, column=col, sticky="ew",
                  padx=(0 if col == 0 else 6, 0 if col == 2 else 6))
        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self.MUTED_COLOR
        ).pack(anchor="w", padx=20, pady=(20, 4))
        ctk.CTkLabel(
            card,
            text=value,
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color=color
        ).pack(anchor="w", padx=20)

    # ================= ĐĂNG XUẤT =================
    def handle_logout(self):
        if messagebox.askyesno("Đăng xuất", "Bạn có chắc muốn đăng xuất?"):
            self.on_logout()


if __name__ == "__main__":
    app = ctk.CTk()
    app.title("TLU Cafeteria")
    app.geometry("1100x680")
    app.minsize(900, 600)

    # Đổi role thành "staff" để thử phân quyền menu
    fake_user = {
        "user_id": 1,
        "username": "admin",
        "full_name": "QL-Vũ",
        "role": "admin"
    }

    MainView(app, user=fake_user, on_logout=app.destroy)
    app.mainloop()