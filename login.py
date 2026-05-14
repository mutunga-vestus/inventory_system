import sqlite3
import customtkinter as ctk
from tkinter import messagebox
from database import get_db_connection
from datetime import datetime


class LoginWindow:
    def __init__(self, root, on_success):
        self.root = root
        self.on_success = on_success
        self.setup_ui()

    def setup_ui(self):
        self.root.geometry("520x500")
        self.root.title("Login - Kwitu Stores")

        title = ctk.CTkLabel(self.root, text="Sales & Inventory System",
                             font=ctk.CTkFont(size=26, weight="bold"))
        title.pack(pady=30)

        frame = ctk.CTkFrame(self.root)
        frame.pack(pady=20, padx=40, fill="both", expand=True)

        ctk.CTkLabel(frame, text="Login",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=15)

        self.username = ctk.CTkEntry(frame, placeholder_text="Username", height=40)
        self.username.pack(pady=10, padx=30, fill="x")

        self.password = ctk.CTkEntry(frame, placeholder_text="Password", show="*", height=40)
        self.password.pack(pady=10, padx=30, fill="x")

        # Allow pressing Enter to login
        self.password.bind("<Return>", lambda e: self.login())

        ctk.CTkButton(frame, text="Login", height=45,
                      command=self.login).pack(pady=15, padx=30, fill="x")

        ctk.CTkButton(frame, text="Create New Account",
                      height=40, fg_color="transparent",
                      border_width=2, border_color="#6366F1",
                      command=self.show_register).pack(pady=10, padx=30, fill="x")

    def login(self):
        username = self.username.get().strip()
        password = self.password.get().strip()

        if not username or not password:
            messagebox.showerror("Error", "Username and Password are required!")
            return

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()

        if user:
            self.on_success(dict(user))
        else:
            messagebox.showerror("Error", "Invalid username or password!")

    def show_register(self):
        reg_win = ctk.CTkToplevel(self.root)
        reg_win.title("Create New Account")
        reg_win.geometry("420x520")
        reg_win.grab_set()

        ctk.CTkLabel(reg_win, text="Create New User",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)

        reg_username = ctk.CTkEntry(reg_win, placeholder_text="Username")
        reg_username.pack(pady=8, padx=40, fill="x")

        reg_password = ctk.CTkEntry(reg_win, placeholder_text="Password", show="*")
        reg_password.pack(pady=8, padx=40, fill="x")

        reg_fullname = ctk.CTkEntry(reg_win, placeholder_text="Full Name")
        reg_fullname.pack(pady=8, padx=40, fill="x")

        role_var = ctk.StringVar(value="employee")
        ctk.CTkLabel(reg_win, text="Role:").pack(pady=(15, 5))
        ctk.CTkRadioButton(reg_win, text="Admin", variable=role_var, value="admin").pack()
        ctk.CTkRadioButton(reg_win, text="Employee / Sales", variable=role_var, value="employee").pack()

        def register():
            username = reg_username.get().strip()
            password = reg_password.get().strip()
            fullname = reg_fullname.get().strip()
            role = role_var.get()

            if not username or not password or not fullname:
                messagebox.showerror("Error", "All fields are required!")
                return

            try:
                conn = get_db_connection()
                conn.execute('''
                    INSERT INTO users (username, password, role, full_name, created_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (username, password, role, fullname, datetime.now().isoformat()))
                conn.commit()
                conn.close()
                messagebox.showinfo("Success", "Account created successfully!\nYou can now login.")
                reg_win.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists!")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ctk.CTkButton(reg_win, text="Create Account", height=45,
                      command=register).pack(pady=25, padx=40, fill="x")
