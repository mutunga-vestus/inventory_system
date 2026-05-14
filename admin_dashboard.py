import customtkinter as ctk
from tkinter import messagebox, ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from database import get_db_connection
from inventory import InventoryManager
from sales import SalesWindow
from datetime import datetime
import sqlite3
import csv
import os
import platform
import subprocess
from pathlib import Path


class AdminDashboard:
    def __init__(self, root, user, logout_callback):
        self.root = root
        self.user = user
        self.logout_callback = logout_callback
        self.setup_ui()

    def setup_ui(self):
        self.root.geometry("1250x780")

        # Sidebar
        self.sidebar = ctk.CTkFrame(self.root, width=240, corner_radius=0, fg_color="#1E1E2E")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="Kwitu stores",
                     font=ctk.CTkFont(size=24, weight="bold"),
                     text_color="#6366F1").pack(pady=30)

        buttons = [
            ("🏠 Dashboard", self.show_dashboard),
            ("📦 Inventory", self.show_inventory),
            ("💰 Sales", self.show_sales),
            ("📊 Reports", self.show_reports),
            ("👥 Users", self.show_users),
        ]

        for text, cmd in buttons:
            btn = ctk.CTkButton(self.sidebar, text=text, height=48,
                                command=cmd, anchor="w", fg_color="transparent",
                                text_color="white", hover_color="#2A2A4A",
                                font=ctk.CTkFont(size=15))
            btn.pack(pady=4, padx=15, fill="x")

        ctk.CTkButton(self.sidebar, text="🚪 Logout", height=45,
                      fg_color="#D32F2F",
                      command=self.logout_callback).pack(side="bottom", pady=30, padx=15)

        # Main Content Frame
        self.main_frame = ctk.CTkFrame(self.root, fg_color="#181824")
        self.main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        self.show_dashboard()

    def clear_main(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    # ──────────────────────────────────────────────
    # DASHBOARD
    # ──────────────────────────────────────────────
    def show_dashboard(self):
        self.clear_main()

        ctk.CTkLabel(self.main_frame, text="Admin Dashboard",
                     font=ctk.CTkFont(size=28, weight="bold")).pack(pady=20)

        kpi_frame = ctk.CTkFrame(self.main_frame)
        kpi_frame.pack(fill="x", padx=20, pady=10)

        conn = get_db_connection()
        stats = conn.execute("""
            SELECT
                COUNT(*) as total_products,
                SUM(quantity) as total_stock,
                SUM(quantity * cost_price) as total_cost,
                COUNT(CASE WHEN quantity < 10 THEN 1 END) as low_stock
            FROM products
        """).fetchone()

        today = datetime.now().strftime('%Y-%m-%d')
        today_sales = conn.execute("""
            SELECT COALESCE(SUM(total), 0) as today_total
            FROM sales WHERE sold_at LIKE ?
        """, (f"{today}%",)).fetchone()
        conn.close()

        cards = [
            ("Total Products", stats['total_products'] or 0, "#6366F1"),
            ("Total Stock", stats['total_stock'] or 0, "#22C55E"),
            ("Low Stock Items", stats['low_stock'] or 0, "#EF4444"),
            ("Inventory Value", f"Ksh {(stats['total_cost'] or 0):,.0f}", "#8B5CF6"),
            ("Today's Sales", f"Ksh {today_sales['today_total']:,.0f}", "#0EA5E9"),
        ]

        for i, (label, value, color) in enumerate(cards):
            card = ctk.CTkFrame(kpi_frame, fg_color=color, corner_radius=12, height=110)
            card.grid(row=0, column=i, padx=6, pady=8, sticky="ew")
            ctk.CTkLabel(card, text=label, text_color="white",
                         font=ctk.CTkFont(size=13)).pack(pady=(14, 4))
            ctk.CTkLabel(card, text=str(value), text_color="white",
                         font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(0, 14))

        kpi_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        # Recent Sales Table
        ctk.CTkLabel(self.main_frame, text="Recent Sales",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 5), anchor="w", padx=25)

        table_frame = ctk.CTkFrame(self.main_frame)
        table_frame.pack(fill="both", expand=True, padx=20, pady=5)

        cols = ("Sale ID", "Product", "Qty", "Total", "Sold By", "Date")
        tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=10)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=130 if col != "Product" else 180)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        conn = get_db_connection()
        recent = conn.execute("""
            SELECT sale_id, product_name, quantity, total, sold_by, sold_at
            FROM sales ORDER BY sold_at DESC LIMIT 50
        """).fetchall()
        conn.close()

        for row in recent:
            tree.insert("", "end", values=(
                row['sale_id'], row['product_name'], row['quantity'],
                f"Ksh {row['total']:.2f}", row['sold_by'],
                row['sold_at'][:16]
            ))

        ctk.CTkLabel(self.main_frame,
                     text=f"Logged in as: {self.user['full_name']}  |  Role: {self.user['role'].title()}",
                     font=ctk.CTkFont(size=12), text_color="gray").pack(pady=8)

    # ──────────────────────────────────────────────
    # INVENTORY
    # ──────────────────────────────────────────────
    def show_inventory(self):
        self.clear_main()
        InventoryManager(self.main_frame)

    # ──────────────────────────────────────────────
    # SALES
    # ──────────────────────────────────────────────
    def show_sales(self):
        self.clear_main()
        SalesWindow(self.main_frame, self.user, self.logout_callback)

    # ──────────────────────────────────────────────
    # REPORTS
    # ──────────────────────────────────────────────
    def show_reports(self):
        self.clear_main()

        ctk.CTkLabel(self.main_frame, text="📊 Reports & Analytics",
                     font=ctk.CTkFont(size=26, weight="bold")).pack(pady=15)

        # Filter bar
        filter_frame = ctk.CTkFrame(self.main_frame)
        filter_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(filter_frame, text="Filter by period:").pack(side="left", padx=10)

        self.report_period = ctk.StringVar(value="All Time")
        for period in ["Today", "This Week", "This Month", "All Time"]:
            ctk.CTkRadioButton(filter_frame, text=period,
                               variable=self.report_period, value=period,
                               command=self._refresh_reports).pack(side="left", padx=8)

        # Download buttons
        dl_frame = ctk.CTkFrame(self.main_frame)
        dl_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(dl_frame, text="Export:",
                     font=ctk.CTkFont(size=13)).pack(side="left", padx=10)
        ctk.CTkButton(dl_frame, text="⬇️ Download Sales CSV",
                      fg_color="#22C55E", height=36,
                      command=self._download_sales_csv).pack(side="left", padx=6)
        ctk.CTkButton(dl_frame, text="⬇️ Download Stock CSV",
                      fg_color="#0EA5E9", height=36,
                      command=self._download_stock_csv).pack(side="left", padx=6)

        # Scrollable content area
        scroll_frame = ctk.CTkScrollableFrame(self.main_frame)
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        self._report_scroll = scroll_frame

        self._refresh_reports()

    def _get_date_filter(self):
        period = self.report_period.get()
        now = datetime.now()
        if period == "Today":
            return now.strftime('%Y-%m-%d')
        elif period == "This Week":
            from datetime import timedelta
            start = (now - timedelta(days=now.weekday())).strftime('%Y-%m-%d')
            return start
        elif period == "This Month":
            return now.strftime('%Y-%m-01')
        return None  # All time

    def _refresh_reports(self):
        for widget in self._report_scroll.winfo_children():
            widget.destroy()

        conn = get_db_connection()
        date_start = self._get_date_filter()

        date_clause = f"WHERE sold_at >= '{date_start}'" if date_start else ""

        # ── KPI summary ──
        summary = conn.execute(f"""
            SELECT
                COUNT(DISTINCT sale_id) as num_sales,
                COALESCE(SUM(total), 0) as revenue,
                COALESCE(SUM(profit), 0) as profit,
                COALESCE(SUM(quantity), 0) as units_sold
            FROM sales {date_clause}
        """).fetchone()

        kpi_frame = ctk.CTkFrame(self._report_scroll)
        kpi_frame.pack(fill="x", pady=10)

        kpis = [
            ("Transactions", summary['num_sales'], "#6366F1"),
            ("Revenue", f"Ksh {summary['revenue']:,.0f}", "#22C55E"),
            ("Profit", f"Ksh {summary['profit']:,.0f}", "#8B5CF6"),
            ("Units Sold", summary['units_sold'], "#0EA5E9"),
        ]
        for i, (lbl, val, color) in enumerate(kpis):
            card = ctk.CTkFrame(kpi_frame, fg_color=color, corner_radius=10, height=90)
            card.grid(row=0, column=i, padx=8, pady=5, sticky="ew")
            ctk.CTkLabel(card, text=lbl, text_color="white",
                         font=ctk.CTkFont(size=13)).pack(pady=(12, 3))
            ctk.CTkLabel(card, text=str(val), text_color="white",
                         font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(0, 12))
        kpi_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # ── Charts row ──
        charts_row = ctk.CTkFrame(self._report_scroll)
        charts_row.pack(fill="both", expand=True, pady=10)

        # Chart 1: Daily Revenue (last 7 days / or top dates)
        daily = conn.execute(f"""
            SELECT DATE(sold_at) as day, COALESCE(SUM(total),0) as rev
            FROM sales {date_clause}
            GROUP BY day ORDER BY day DESC LIMIT 10
        """).fetchall()

        fig1, ax1 = plt.subplots(figsize=(5, 3))
        fig1.patch.set_facecolor('#1E1E2E')
        ax1.set_facecolor('#1E1E2E')
        if daily:
            days = [r['day'] for r in reversed(daily)]
            revs = [r['rev'] for r in reversed(daily)]
            ax1.bar(days, revs, color='#6366F1', edgecolor='none')
            ax1.tick_params(colors='white', labelsize=7)
            ax1.set_xticklabels(days, rotation=30, ha='right', fontsize=7, color='white')
        else:
            ax1.text(0.5, 0.5, 'No data', ha='center', va='center', color='gray')
        ax1.set_title('Daily Revenue', color='white', fontsize=11)
        ax1.spines[:].set_visible(False)
        ax1.yaxis.label.set_color('white')
        fig1.tight_layout()

        canvas1 = FigureCanvasTkAgg(fig1, master=charts_row)
        canvas1.draw()
        canvas1.get_tk_widget().pack(side="left", fill="both", expand=True, padx=5)
        plt.close(fig1)

        # Chart 2: Top 5 Products by Revenue
        top_prods = conn.execute(f"""
            SELECT product_name, COALESCE(SUM(total),0) as rev
            FROM sales {date_clause}
            GROUP BY product_name ORDER BY rev DESC LIMIT 5
        """).fetchall()

        fig2, ax2 = plt.subplots(figsize=(4, 3))
        fig2.patch.set_facecolor('#1E1E2E')
        ax2.set_facecolor('#1E1E2E')
        if top_prods:
            names = [r['product_name'][:14] for r in top_prods]
            revs2 = [r['rev'] for r in top_prods]
            colors = ['#22C55E', '#6366F1', '#8B5CF6', '#0EA5E9', '#F59E0B']
            ax2.barh(names, revs2, color=colors[:len(names)])
            ax2.tick_params(colors='white', labelsize=8)
        else:
            ax2.text(0.5, 0.5, 'No data', ha='center', va='center', color='gray')
        ax2.set_title('Top Products', color='white', fontsize=11)
        ax2.spines[:].set_visible(False)
        ax2.xaxis.label.set_color('white')
        ax2.yaxis.label.set_color('white')
        fig2.tight_layout()

        canvas2 = FigureCanvasTkAgg(fig2, master=charts_row)
        canvas2.draw()
        canvas2.get_tk_widget().pack(side="left", fill="both", expand=True, padx=5)
        plt.close(fig2)

        # Chart 3: Top Products by Revenue (kept small in row)
        # Stock by Category moved to its own full-width section below
        pass  # placeholder so charts_row still has 2 charts

        # ── Stock by Category — Full Width Section ──
        ctk.CTkLabel(self._report_scroll, text="📦 Stock by Category",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", pady=(18, 5))

        categories = conn.execute("""
            SELECT category, 
                   SUM(quantity) as total_stock,
                   COUNT(*) as num_products,
                   SUM(quantity * cost_price) as stock_value
            FROM products 
            GROUP BY category 
            ORDER BY total_stock DESC
        """).fetchall()

        cat_section = ctk.CTkFrame(self._report_scroll)
        cat_section.pack(fill="both", expand=True, pady=5)

        if categories:
            COLORS = ['#6366F1', '#22C55E', '#EF4444', '#F59E0B',
                      '#8B5CF6', '#0EA5E9', '#F43F5E', '#14B8A6',
                      '#FB923C', '#A3E635']

            labels   = [r['category'] or 'Uncategorized' for r in categories]
            stocks   = [r['total_stock'] or 0 for r in categories]
            n_prods  = [r['num_products'] or 0 for r in categories]
            values   = [r['stock_value'] or 0 for r in categories]
            max_stock = max(stocks) if stocks else 1

            # ── Bar Chart ──
            fig_cat, ax_cat = plt.subplots(figsize=(9, max(3, len(labels) * 0.55)))
            fig_cat.patch.set_facecolor('#1E1E2E')
            ax_cat.set_facecolor('#1E1E2E')

            bar_colors = [COLORS[i % len(COLORS)] for i in range(len(labels))]
            bars = ax_cat.barh(labels, stocks, color=bar_colors,
                               edgecolor='none', height=0.6)

            # Value labels on bars
            for bar, val in zip(bars, stocks):
                ax_cat.text(bar.get_width() + max_stock * 0.01, bar.get_y() + bar.get_height() / 2,
                            f'{int(val)} units', va='center', ha='left',
                            color='white', fontsize=10, fontweight='bold')

            ax_cat.set_xlim(0, max_stock * 1.22)
            ax_cat.set_xlabel('Units in Stock', color='white', fontsize=11)
            ax_cat.set_title('Stock Quantity by Category', color='white',
                             fontsize=13, fontweight='bold', pad=12)
            ax_cat.tick_params(colors='white', labelsize=10)
            ax_cat.spines[:].set_visible(False)
            ax_cat.xaxis.label.set_color('white')
            ax_cat.invert_yaxis()
            fig_cat.tight_layout()

            canvas_cat = FigureCanvasTkAgg(fig_cat, master=cat_section)
            canvas_cat.draw()
            canvas_cat.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=5)
            plt.close(fig_cat)

            # ── Summary Table below chart ──
            tbl_frame = ctk.CTkFrame(cat_section)
            tbl_frame.pack(fill="x", padx=10, pady=(5, 10))

            tbl_cols = ("Category", "Products", "Total Stock", "Stock Value (Ksh)", "% of Total Stock")
            tbl = ttk.Treeview(tbl_frame, columns=tbl_cols, show="headings", height=len(categories))
            col_widths = {"Category": 160, "Products": 90, "Total Stock": 110,
                          "Stock Value (Ksh)": 160, "% of Total Stock": 130}
            for col in tbl_cols:
                tbl.heading(col, text=col)
                tbl.column(col, width=col_widths[col], anchor="center")
            tbl.pack(fill="x")

            total_all = sum(stocks) or 1
            for i, (cat, stk, nprod, val) in enumerate(zip(labels, stocks, n_prods, values)):
                pct = stk / total_all * 100
                tbl.insert("", "end", values=(
                    cat, nprod, int(stk),
                    f"Ksh {val:,.0f}", f"{pct:.1f}%"
                ))

            # ── Totals row ──
            tbl.insert("", "end", values=(
                "TOTAL", sum(n_prods), int(sum(stocks)),
                f"Ksh {sum(values):,.0f}", "100%"
            ))
        else:
            ctk.CTkLabel(cat_section, text="No product data available.",
                         text_color="gray", font=ctk.CTkFont(size=13)).pack(pady=20)

        # ── Low Stock Alert Table ──
        ctk.CTkLabel(self._report_scroll, text="⚠️ Low Stock Alert (< 10 units)",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#EF4444").pack(anchor="w", pady=(15, 5))

        low_frame = ctk.CTkFrame(self._report_scroll)
        low_frame.pack(fill="x", pady=5)

        low_cols = ("Product ID", "Name", "Category", "Stock", "Selling Price")
        low_tree = ttk.Treeview(low_frame, columns=low_cols, show="headings", height=5)
        for col in low_cols:
            low_tree.heading(col, text=col)
            low_tree.column(col, width=140)
        low_tree.pack(fill="x")

        low_items = conn.execute("""
            SELECT product_id, name, category, quantity, selling_price
            FROM products WHERE quantity < 10 ORDER BY quantity ASC
        """).fetchall()

        for row in low_items:
            low_tree.insert("", "end", values=(
                row['product_id'], row['name'], row['category'],
                row['quantity'], f"Ksh {row['selling_price']:.2f}"
            ))

        # ── Sales History Table ──
        ctk.CTkLabel(self._report_scroll, text="📋 Sales History",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", pady=(15, 5))

        hist_frame = ctk.CTkFrame(self._report_scroll)
        hist_frame.pack(fill="x", pady=5)

        hist_cols = ("Sale ID", "Product", "Qty", "Price", "Total", "Profit", "Sold By", "Date")
        hist_tree = ttk.Treeview(hist_frame, columns=hist_cols, show="headings", height=8)
        for col in hist_cols:
            hist_tree.heading(col, text=col)
            hist_tree.column(col, width=105 if col not in ("Product", "Date") else 140)

        vsb = ttk.Scrollbar(hist_frame, orient="vertical", command=hist_tree.yview)
        hist_tree.configure(yscrollcommand=vsb.set)
        hist_tree.pack(side="left", fill="x", expand=True)
        vsb.pack(side="right", fill="y")

        history = conn.execute(f"""
            SELECT * FROM sales {date_clause} ORDER BY sold_at DESC LIMIT 200
        """).fetchall()

        for row in history:
            hist_tree.insert("", "end", values=(
                row['sale_id'], row['product_name'], row['quantity'],
                f"Ksh {row['selling_price']:.2f}", f"Ksh {row['total']:.2f}",
                f"Ksh {row['profit']:.2f}", row['sold_by'], row['sold_at'][:16]
            ))

        conn.close()

    # ──────────────────────────────────────────────
    # CSV EXPORT HELPERS
    # ──────────────────────────────────────────────
    def _get_downloads_folder(self):
        if platform.system() == "Windows":
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders") as key:
                    return Path(winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")[0])
            except Exception:
                return Path.home() / "Downloads"
        return Path.home() / "Downloads"

    def _open_folder(self, path):
        folder = str(Path(path).parent)
        if platform.system() == "Windows":
            subprocess.Popen(f'explorer /select,"{path}"')
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", "-R", path])
        else:
            subprocess.Popen(["xdg-open", folder])

    def _download_sales_csv(self):
        conn = get_db_connection()
        date_start = self._get_date_filter()
        date_clause = f"WHERE sold_at >= '{date_start}'" if date_start else ""
        rows = conn.execute(f"""
            SELECT sale_id, product_id, product_name, quantity,
                   selling_price, total, profit, sold_by, sold_at
            FROM sales {date_clause}
            ORDER BY sold_at DESC
        """).fetchall()
        conn.close()

        if not rows:
            messagebox.showwarning("No Data", "No sales data found for the selected period.")
            return

        downloads = self._get_downloads_folder()
        downloads.mkdir(parents=True, exist_ok=True)
        period = self.report_period.get().replace(" ", "_")
        filename = downloads / f"sales_report_{period}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Sale ID", "Product ID", "Product Name", "Quantity",
                             "Selling Price (Ksh)", "Total (Ksh)", "Profit (Ksh)",
                             "Sold By", "Date & Time"])
            for row in rows:
                writer.writerow([
                    row["sale_id"], row["product_id"], row["product_name"],
                    row["quantity"], f"{row['selling_price']:.2f}",
                    f"{row['total']:.2f}", f"{row['profit']:.2f}",
                    row["sold_by"], row["sold_at"]
                ])

        self._csv_success_dialog("Sales Report", str(filename))

    def _download_stock_csv(self):
        conn = get_db_connection()
        rows = conn.execute("""
            SELECT product_id, name, category, quantity,
                   cost_price, selling_price, expiry_date, added_at
            FROM products ORDER BY category, name
        """).fetchall()
        conn.close()

        if not rows:
            messagebox.showwarning("No Data", "No products found in inventory.")
            return

        downloads = self._get_downloads_folder()
        downloads.mkdir(parents=True, exist_ok=True)
        filename = downloads / f"stock_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Product ID", "Name", "Category", "Stock Qty",
                             "Cost Price (Ksh)", "Selling Price (Ksh)",
                             "Stock Value (Ksh)", "Expiry Date", "Added At"])
            for row in rows:
                stock_value = (row["quantity"] or 0) * (row["cost_price"] or 0)
                writer.writerow([
                    row["product_id"], row["name"], row["category"],
                    row["quantity"], f"{row['cost_price']:.2f}",
                    f"{row['selling_price']:.2f}", f"{stock_value:.2f}",
                    row["expiry_date"], row["added_at"]
                ])

        self._csv_success_dialog("Stock Report", str(filename))

    def _csv_success_dialog(self, report_name, filepath):
        win = ctk.CTkToplevel()
        win.title(f"{report_name} Downloaded ✅")
        win.geometry("400x220")
        win.grab_set()
        win.resizable(False, False)

        ctk.CTkLabel(win, text=f"✅ {report_name} Downloaded!",
                     font=ctk.CTkFont(size=17, weight="bold"),
                     text_color="#22C55E").pack(pady=18)

        ctk.CTkLabel(win, text="Saved to your Downloads folder",
                     font=ctk.CTkFont(size=12), text_color="gray").pack()

        fname = Path(filepath).name
        ctk.CTkLabel(win, text=fname, font=ctk.CTkFont(size=11),
                     text_color="#6366F1").pack(pady=4)

        btn_frame = ctk.CTkFrame(win, fg_color="transparent")
        btn_frame.pack(pady=12, padx=30, fill="x")

        ctk.CTkButton(btn_frame, text="📁 Open Downloads Folder", height=38,
                      fg_color="#0EA5E9",
                      command=lambda: self._open_folder(filepath)).pack(fill="x", pady=4)
        ctk.CTkButton(btn_frame, text="Close", height=36,
                      fg_color="#6B7280", command=win.destroy).pack(fill="x", pady=4)

    # ──────────────────────────────────────────────
    # USER MANAGEMENT
    # ──────────────────────────────────────────────
    def show_users(self):
        self.clear_main()

        ctk.CTkLabel(self.main_frame, text="👥 User Management",
                     font=ctk.CTkFont(size=26, weight="bold")).pack(pady=15)

        # Top bar
        top_frame = ctk.CTkFrame(self.main_frame)
        top_frame.pack(fill="x", padx=20, pady=10)

        self.user_search = ctk.CTkEntry(top_frame, placeholder_text="Search by username or name...")
        self.user_search.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(top_frame, text="Search", width=100,
                      command=self._load_users).pack(side="left")
        ctk.CTkButton(top_frame, text="➕ Add User", fg_color="#22C55E",
                      command=self._add_user_window).pack(side="right", padx=10)

        # Table
        table_frame = ctk.CTkFrame(self.main_frame)
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)

        cols = ("ID", "Username", "Full Name", "Role", "Created At")
        self.user_tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=18)
        for col in cols:
            self.user_tree.heading(col, text=col)
            self.user_tree.column(col, width=160 if col != "ID" else 50)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.user_tree.yview)
        self.user_tree.configure(yscrollcommand=vsb.set)
        self.user_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self._load_users()

        # Action Buttons
        btn_frame = ctk.CTkFrame(self.main_frame)
        btn_frame.pack(pady=10)

        ctk.CTkButton(btn_frame, text="✏️ Edit User", fg_color="#6366F1",
                      command=self._edit_user).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔑 Reset Password", fg_color="#F59E0B",
                      command=self._reset_password).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🗑 Delete User", fg_color="#D32F2F",
                      command=self._delete_user).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔄 Refresh",
                      command=self._load_users).pack(side="left", padx=5)

    def _load_users(self):
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)

        conn = get_db_connection()
        search = self.user_search.get().strip() if hasattr(self, 'user_search') else ""

        if search:
            rows = conn.execute("""
                SELECT * FROM users
                WHERE username LIKE ? OR full_name LIKE ?
            """, (f"%{search}%", f"%{search}%")).fetchall()
        else:
            rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
        conn.close()

        for row in rows:
            self.user_tree.insert("", "end", values=(
                row['id'], row['username'], row['full_name'],
                row['role'].title(), row['created_at'][:10] if row['created_at'] else ""
            ))

    def _add_user_window(self):
        self._user_form_window(is_edit=False)

    def _edit_user(self):
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a user to edit")
            return

        uid = self.user_tree.item(selected[0])['values'][0]
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        conn.close()

        if user:
            self._user_form_window(is_edit=True, user=dict(user))
        else:
            messagebox.showerror("Error", "User not found")

    def _user_form_window(self, is_edit=False, user=None):
        win = ctk.CTkToplevel()
        win.title("Edit User" if is_edit else "Add New User")
        win.geometry("420x480")
        win.grab_set()
        win.resizable(False, False)

        ctk.CTkLabel(win, text="Edit User" if is_edit else "Add New User",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)

        frame = ctk.CTkFrame(win)
        frame.pack(fill="both", expand=True, padx=30, pady=10)

        ctk.CTkLabel(frame, text="Username*").pack(anchor="w", pady=(10, 2))
        username_entry = ctk.CTkEntry(frame, height=38)
        username_entry.pack(fill="x")

        ctk.CTkLabel(frame, text="Full Name*").pack(anchor="w", pady=(10, 2))
        fullname_entry = ctk.CTkEntry(frame, height=38)
        fullname_entry.pack(fill="x")

        if not is_edit:
            ctk.CTkLabel(frame, text="Password*").pack(anchor="w", pady=(10, 2))
            password_entry = ctk.CTkEntry(frame, height=38, show="*")
            password_entry.pack(fill="x")
        else:
            password_entry = None

        ctk.CTkLabel(frame, text="Role*").pack(anchor="w", pady=(10, 2))
        role_var = ctk.StringVar(value="employee")
        role_frame = ctk.CTkFrame(frame)
        role_frame.pack(fill="x")
        ctk.CTkRadioButton(role_frame, text="Admin", variable=role_var,
                           value="admin").pack(side="left", padx=10, pady=5)
        ctk.CTkRadioButton(role_frame, text="Employee", variable=role_var,
                           value="employee").pack(side="left", padx=10, pady=5)

        # Pre-fill
        if is_edit and user:
            username_entry.insert(0, user['username'])
            username_entry.configure(state="disabled")
            fullname_entry.insert(0, user['full_name'])
            role_var.set(user['role'])

        def save_user():
            username = username_entry.get().strip() if not is_edit else user['username']
            fullname = fullname_entry.get().strip()
            role = role_var.get()

            if not fullname:
                messagebox.showerror("Error", "Full Name is required!")
                return

            try:
                conn = get_db_connection()
                if is_edit:
                    conn.execute("""
                        UPDATE users SET full_name=?, role=? WHERE id=?
                    """, (fullname, role, user['id']))
                    msg = "User updated successfully!"
                else:
                    password = password_entry.get().strip()
                    if not username or not password:
                        messagebox.showerror("Error", "Username and Password are required!")
                        conn.close()
                        return
                    conn.execute("""
                        INSERT INTO users (username, password, role, full_name, created_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (username, password, role, fullname, datetime.now().isoformat()))
                    msg = "User created successfully!"

                conn.commit()
                conn.close()
                messagebox.showinfo("Success", msg)
                win.destroy()
                self._load_users()

            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists!")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ctk.CTkButton(win, text="Save Changes" if is_edit else "Create User",
                      height=45, fg_color="#22C55E",
                      font=ctk.CTkFont(size=15, weight="bold"),
                      command=save_user).pack(pady=20, padx=30, fill="x")

    def _reset_password(self):
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a user")
            return

        values = self.user_tree.item(selected[0])['values']
        uid, username = values[0], values[1]

        # Protect admin
        if username == 'admin' and self.user['username'] != 'admin':
            messagebox.showerror("Error", "You cannot reset the admin password!")
            return

        win = ctk.CTkToplevel()
        win.title("Reset Password")
        win.geometry("360x250")
        win.grab_set()
        win.resizable(False, False)

        ctk.CTkLabel(win, text=f"Reset password for: {username}",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=15)

        ctk.CTkLabel(win, text="New Password*").pack(anchor="w", padx=30)
        new_pw = ctk.CTkEntry(win, show="*", height=38)
        new_pw.pack(fill="x", padx=30, pady=5)
        new_pw.focus()

        ctk.CTkLabel(win, text="Confirm Password*").pack(anchor="w", padx=30)
        confirm_pw = ctk.CTkEntry(win, show="*", height=38)
        confirm_pw.pack(fill="x", padx=30, pady=5)

        def do_reset():
            p1 = new_pw.get().strip()
            p2 = confirm_pw.get().strip()
            if not p1:
                messagebox.showerror("Error", "Password cannot be empty!")
                return
            if p1 != p2:
                messagebox.showerror("Error", "Passwords do not match!")
                return

            conn = get_db_connection()
            conn.execute("UPDATE users SET password=? WHERE id=?", (p1, uid))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", "Password reset successfully!")
            win.destroy()

        ctk.CTkButton(win, text="Reset Password", height=42,
                      fg_color="#F59E0B", command=do_reset).pack(pady=15, padx=30, fill="x")

    def _delete_user(self):
        selected = self.user_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a user to delete")
            return

        values = self.user_tree.item(selected[0])['values']
        uid, username = values[0], values[1]

        if username == 'admin':
            messagebox.showerror("Error", "The default admin account cannot be deleted!")
            return

        if username == self.user['username']:
            messagebox.showerror("Error", "You cannot delete your own account!")
            return

        if messagebox.askyesno("Confirm Delete",
                               f"Delete user '{username}'? This cannot be undone."):
            conn = get_db_connection()
            conn.execute("DELETE FROM users WHERE id=?", (uid,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", f"User '{username}' deleted.")
            self._load_users()

