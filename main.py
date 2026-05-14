import customtkinter as ctk
from login import LoginWindow

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")   # We'll customize with purple accents

class MainApp:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Inventory & Sales Management System")
        self.root.geometry("1200x700")
        
        # Start with Login
        self.show_login()

    def show_login(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        LoginWindow(self.root, self.on_login_success)

    def on_login_success(self, user):
        for widget in self.root.winfo_children():
            widget.destroy()
        
        if user['role'] == 'admin':
            from admin_dashboard import AdminDashboard
            AdminDashboard(self.root, user, self.show_login)
        else:
            from sales import SalesWindow
            SalesWindow(self.root, user, self.show_login)

if __name__ == "__main__":
    app = MainApp()
    app.root.mainloop()