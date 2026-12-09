import customtkinter as ctk

from database import db_store
from views import theme
from views.login_view import LoginView
from views.main_view import MainView


class CanteenManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("Light")
        self.title("TLU CAFÉTERIA – Canteen Manager")
        self.geometry("1280x760")
        self.minsize(1060, 680)
        self.configure(fg_color=theme.BG_MAIN)

        self.active_frame: ctk.CTkFrame | None = None
        self.show_login()

    def _clear_root(self):
        if self.active_frame is not None:
            self.active_frame.destroy()
            self.active_frame = None

    def _on_login_success(self, _user_data: dict):
        # db_store.current_user đã được cập nhật trong db_store.authenticate()
        self.show_main()

    def show_main(self):
        self._clear_root()
        self.title("Canteen Manager – Quản lý bán hàng")
        self.active_frame = MainView(self, store=db_store, on_logout=self.show_login)
        self.active_frame.pack(fill="both", expand=True)

    def show_login(self):
        self._clear_root()
        ctk.set_appearance_mode("Light")
        self.title("Đăng nhập – TLU CAFÉTERIA")
        self.active_frame = LoginView(self, on_login_success=self._on_login_success)


if __name__ == "__main__":
    app = CanteenManagerApp()
    app.mainloop()
