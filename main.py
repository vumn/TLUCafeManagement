import customtkinter as ctk
from views.login_view import LoginView
from views.main_view import MainView

app = ctk.CTk()
app.title("TLU Cafeteria")

def show_login():
    for w in app.winfo_children():
        w.destroy()
    app.geometry("500x520")
    app.resizable(False, False)
    LoginView(app, on_login_success=show_main)

def show_main(user):
    for w in app.winfo_children():
        w.destroy()
    app.resizable(True, True)
    app.geometry("1100x680")
    app.minsize(900, 600)
    MainView(app, user=user, on_logout=show_login)

show_login()
app.mainloop()