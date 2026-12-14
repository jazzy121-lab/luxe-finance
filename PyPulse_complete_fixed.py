import os
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import urllib.request
import urllib.error
import threading
import time
from datetime import datetime

# ==========================================
# PYPULSE CONFIGURATION
# ==========================================

BG = "#0B1120"
SIDEBAR = "#111C30"
CARD = "#17243A"
BLUE = "#3B82F6"
GREEN = "#22C55E"
RED = "#EF4444"
WHITE = "#FFFFFF"
MUTED = "#94A3B8"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "pypulse.db")


# ==========================================
# DATABASE
# ==========================================

def initialize_database():

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS apis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            api_id INTEGER,
            status TEXT,
            status_code INTEGER,
            latency REAL,
            checked_at TEXT
        )
    """)

    connection.commit()
    connection.close()


def database_query(query, values=(), fetch=False):

    connection = sqlite3.connect(DATABASE)

    try:
        cursor = connection.cursor()
        cursor.execute(query, values)

        if fetch:
            return cursor.fetchall()

        connection.commit()

    finally:
        connection.close()


# ==========================================
# API MONITORING ENGINE
# ==========================================

def check_api(url):

    start = time.perf_counter()

    try:

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "PyPulse/1.0"},
            method="GET"
        )

        with urllib.request.urlopen(request, timeout=10) as response:

            latency = (time.perf_counter() - start) * 1000

            return {
                "status": "ONLINE",
                "code": response.status,
                "latency": latency
            }

    except urllib.error.HTTPError as error:

        latency = (time.perf_counter() - start) * 1000

        return {
            "status": "HTTP ERROR",
            "code": error.code,
            "latency": latency
        }

    except Exception:

        latency = (time.perf_counter() - start) * 1000

        return {
            "status": "OFFLINE",
            "code": None,
            "latency": latency
        }


def save_result(api_id, result):

    database_query(
        """
        INSERT INTO checks
        (api_id, status, status_code, latency, checked_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            api_id,
            result["status"],
            result["code"],
            result["latency"],
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

class PyPulse:

    def __init__(self, root):

        self.root = root

        self.root.title("PyPulse | API Monitoring")
        self.root.geometry("1200x750")
        self.root.minsize(950, 600)
        self.root.configure(bg=BG)

        self.auto_monitoring = False
        self.monitor_thread = None
        self.current_page = "Dashboard"
        self.graph_canvas = None

        initialize_database()

        self.create_interface()
        self.show_dashboard()

        self.root.protocol("WM_DELETE_WINDOW", self.close_application)

    # ======================================
    # INTERFACE
    # ======================================

    def create_interface(self):

        self.sidebar = tk.Frame(
            self.root,
            bg=SIDEBAR,
            width=230
        )

        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar,
            text="PyPulse",
            font=("Arial", 27, "bold"),
            fg=BLUE,
            bg=SIDEBAR
        ).pack(pady=(30, 5))

        tk.Label(
            self.sidebar,
            text="API MONITORING",
            font=("Arial", 9),
            fg=MUTED,
            bg=SIDEBAR
        ).pack(pady=(0, 35))

        self.add_navigation("Dashboard", self.show_dashboard)
        self.add_navigation("API Monitor", self.show_apis)
        self.add_navigation("Latency Graph", self.show_graph)
        self.add_navigation("History", self.show_history)
        self.add_navigation("Settings", self.show_settings)

        tk.Label(
            self.sidebar,
            text="PYPULSE VERSION 1.0",
            fg=MUTED,
            bg=SIDEBAR,
            font=("Arial", 8)
        ).pack(side="bottom", pady=25)

        self.content = tk.Frame(
            self.root,
            bg=BG
        )

        self.content.pack(
            side="right",
            fill="both",
            expand=True
        )

        self.configure_tables()

    def add_navigation(self, title, command):

        tk.Button(
            self.sidebar,
            text="   " + title,
            command=command,
            bg=SIDEBAR,
            fg=WHITE,
            activebackground=CARD,
            activeforeground=WHITE,
            relief="flat",
            anchor="w",
            font=("Arial", 11),
            pady=14,
            cursor="hand2"
        ).pack(fill="x", padx=12, pady=3)

    def configure_tables(self):

        style = ttk.Style()

        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=CARD,
            foreground=WHITE,
            fieldbackground=CARD,
            rowheight=32,
            borderwidth=0
        )

        style.configure(
            "Treeview.Heading",
            background=SIDEBAR,
            foreground=WHITE,
            relief="flat",
            font=("Arial", 10, "bold")
        )

        style.map(
            "Treeview",
            background=[("selected", BLUE)]
        )

    def clear_content(self):

        for widget in self.content.winfo_children():
            widget.destroy()

        self.graph_canvas = None

    def heading(self, title, subtitle):

        tk.Label(
            self.content,
            text=title,
            font=("Arial", 26, "bold"),
            fg=WHITE,
            bg=BG
        ).pack(anchor="w", padx=30, pady=(25, 5))

        tk.Label(
            self.content,
            text=subtitle,
            font=("Arial", 10),
            fg=MUTED,
            bg=BG
        ).pack(anchor="w", padx=30, pady=(0, 25))

    # ======================================
    # DASHBOARD
    # ======================================

    def show_dashboard(self):

        self.current_page = "Dashboard"
        self.clear_content()

        self.heading(
            "Dashboard",
            "Welcome to your API monitoring control centre."
        )

        statistics = database_query(
            """
            SELECT
                COUNT(*),
                SUM(CASE WHEN status = 'ONLINE' THEN 1 ELSE 0 END),
                AVG(latency)
            FROM checks
            """,
            fetch=True
        )[0]

        total = statistics[0] or 0
        successful = statistics[1] or 0
        average = statistics[2] or 0

        uptime = successful / total * 100 if total else 0

        card_frame = tk.Frame(self.content, bg=BG)
        card_frame.pack(fill="x", padx=20)

        self.create_card(card_frame, "TOTAL CHECKS", total)
        self.create_card(card_frame, "SUCCESSFUL", successful)
        self.create_card(card_frame, "RECORDED UPTIME", f"{uptime:.1f}%")
        self.create_card(card_frame, "AVG LATENCY", f"{average:.2f} ms")

        tk.Label(
            self.content,
            text="Recent Activity",
            font=("Arial", 17, "bold"),
            fg=WHITE,
            bg=BG
        ).pack(anchor="w", padx=30, pady=25)

        table = ttk.Treeview(
            self.content,
            columns=("API", "Status", "Code", "Latency", "Time"),
            show="headings"
        )

        for column in ("API", "Status", "Code", "Latency", "Time"):
            table.heading(column, text=column)
            table.column(column, width=130)

        table.pack(fill="both", expand=True, padx=30, pady=10)

        history = database_query(
            """
            SELECT apis.name, checks.status,
            checks.status_code, checks.latency,
            checks.checked_at
            FROM checks
            LEFT JOIN apis ON checks.api_id = apis.id
            ORDER BY checks.id DESC LIMIT 15
            """,
            fetch=True
        )

        for row in history:

            table.insert(
                "",
                "end",
                values=(
                    row[0] or "Deleted API",
                    row[1],
                    row[2] or "N/A",
                    f"{row[3]:.2f} ms",
                    row[4]
                )
            )

    def create_card(self, parent, title, value):

        card = tk.Frame(
            parent,
            bg=CARD,
            height=120
        )

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=7
        )

        card.pack_propagate(False)

        tk.Label(
            card,
            text=title,
            fg=MUTED,
            bg=CARD,
            font=("Arial", 9)
        ).pack(pady=(22, 8))

        tk.Label(
            card,
            text=str(value),
            fg=WHITE,
            bg=CARD,
            font=("Arial", 20, "bold")
        ).pack()

    # ======================================
    # API MONITOR
    # ======================================

    def show_apis(self):

        self.current_page = "API Monitor"
        self.clear_content()

        self.heading(
            "API Monitor",
            "Manage and test your API endpoints."
        )

        form = tk.Frame(self.content, bg=CARD)
        form.pack(fill="x", padx=30, pady=10)

        tk.Label(
            form,
            text="API Name",
            fg=WHITE,
            bg=CARD
        ).pack(anchor="w", padx=15, pady=(15, 5))

        self.name_entry = tk.Entry(form, width=55)
        self.name_entry.pack(anchor="w", padx=15)

        tk.Label(
            form,
            text="API URL",
            fg=WHITE,
            bg=CARD
        ).pack(anchor="w", padx=15, pady=(12, 5))

        self.url_entry = tk.Entry(form, width=65)
        self.url_entry.pack(anchor="w", padx=15)

        tk.Button(
            form,
            text="ADD API",
            command=self.add_api,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=20,
            pady=9
        ).pack(anchor="w", padx=15, pady=15)

        self.api_table = ttk.Treeview(
            self.content,
            columns=("ID", "Name", "URL"),
            show="headings"
        )

        for column in ("ID", "Name", "URL"):
            self.api_table.heading(column, text=column)

        self.api_table.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=15
        )

        buttons = tk.Frame(self.content, bg=BG)
        buttons.pack(pady=10)

        tk.Button(
            buttons,
            text="CHECK API",
            command=self.check_selected_api,
            bg=GREEN,
            fg="black",
            padx=15,
            pady=9
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="REMOVE API",
            command=self.remove_api,
            bg=RED,
            fg=WHITE,
            padx=15,
            pady=9
        ).pack(side="left", padx=5)

        self.refresh_apis()

    def refresh_apis(self):

        for row in self.api_table.get_children():
            self.api_table.delete(row)

        apis = database_query(
            "SELECT id, name, url FROM apis",
            fetch=True
        )

        for api in apis:
            self.api_table.insert("", "end", values=api)

    def add_api(self):

        name = self.name_entry.get().strip()
        url = self.url_entry.get().strip()

        if not name or not url:
            messagebox.showerror("Error", "Fill in both fields.")
            return

        if not url.startswith(("http://", "https://")):
            messagebox.showerror("Error", "Enter a valid HTTP or HTTPS URL.")
            return

        try:

            database_query(
                "INSERT INTO apis (name, url) VALUES (?, ?)",
                (name, url)
            )

            self.name_entry.delete(0, "end")
            self.url_entry.delete(0, "end")

            self.refresh_apis()

            messagebox.showinfo("Success", "API added successfully.")

        except sqlite3.IntegrityError:

            messagebox.showerror("Error", "This URL already exists.")

    def remove_api(self):

        selected = self.api_table.selection()

        if not selected:
            messagebox.showwarning("Warning", "Select an API.")
            return

        api_id = self.api_table.item(selected[0])["values"][0]

        if messagebox.askyesno("Confirm", "Remove this API?"):

            database_query(
                "DELETE FROM checks WHERE api_id = ?",
                (api_id,)
            )

            database_query(
                "DELETE FROM apis WHERE id = ?",
                (api_id,)
            )

            self.refresh_apis()

    def check_selected_api(self):

        selected = self.api_table.selection()

        if not selected:
            messagebox.showwarning("Warning", "Select an API first.")
            return

        api = self.api_table.item(selected[0])["values"]

        self.run_check(api[0], api[2])

    # ======================================
    # RUN API CHECK
    # ======================================

    def run_check(self, api_id, url):

        def worker():

            result = check_api(url)

            save_result(api_id, result)

            self.root.after(
                0,
                lambda: self.show_result(result)
            )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def show_result(self, result):

        messagebox.showinfo(
            "PyPulse API Results",
            f"Status: {result['status']}\n"
            f"HTTP Code: {result['code']}\n"
            f"Latency: {result['latency']:.2f} ms"
        )

        if self.current_page == "Dashboard":
            self.show_dashboard()

        elif self.current_page == "History":
            self.show_history()

        elif self.current_page == "Latency Graph":
            self.show_graph()

    # ======================================
    # LATENCY GRAPH
    # ======================================

    def show_graph(self):

        self.current_page = "Latency Graph"
        self.clear_content()

        self.heading(
            "Latency Analytics",
            "Visualise API response performance."
        )

        history = database_query(
            """
            SELECT latency FROM checks
            WHERE latency IS NOT NULL
            ORDER BY id DESC LIMIT 30
            """,
            fetch=True
        )

        values = [row[0] for row in reversed(history)]

        graph = tk.Canvas(
            self.content,
            bg=CARD,
            highlightthickness=0
        )
        graph.pack(fill="both", expand=True, padx=30, pady=20)

        def draw_graph(_event=None):
            graph.delete("all")
            width = graph.winfo_width()
            height = graph.winfo_height()
            if width < 100 or height < 100:
                return

            left, right, top, bottom = 65, width - 25, 35, height - 55
            graph.create_text(
                (left + right) / 2, 15,
                text="API Response Time",
                fill=WHITE,
                font=("Arial", 12, "bold")
            )

            if not values:
                graph.create_text(
                    width / 2, height / 2,
                    text="No monitoring data yet",
                    fill=WHITE
                )
                return

            maximum = max(values) or 1
            for step in range(5):
                y = bottom - (bottom - top) * step / 4
                graph.create_line(left, y, right, y, fill=SIDEBAR)
                graph.create_text(
                    left - 8, y,
                    text=f"{maximum * step / 4:.0f}",
                    fill=MUTED,
                    anchor="e"
                )

            graph.create_line(left, top, left, bottom, fill=MUTED)
            graph.create_line(left, bottom, right, bottom, fill=MUTED)
            graph.create_text(
                16, (top + bottom) / 2,
                text="Latency (ms)",
                fill=WHITE,
                angle=90
            )
            graph.create_text(
                (left + right) / 2, height - 18,
                text="Monitoring Check",
                fill=WHITE
            )

            points = []
            for index, value in enumerate(values):
                x = left + (right - left) * index / max(len(values) - 1, 1)
                y = bottom - (bottom - top) * value / maximum
                points.extend((x, y))

            if len(points) >= 4:
                graph.create_line(*points, fill=BLUE, width=2)
            for x, y in zip(points[::2], points[1::2]):
                graph.create_oval(
                    x - 4, y - 4, x + 4, y + 4,
                    fill=BLUE,
                    outline=BLUE
                )

        graph.bind("<Configure>", draw_graph)
        self.graph_canvas = graph

    # ======================================
    # HISTORY
    # ======================================

    def show_history(self):

        self.current_page = "History"
        self.clear_content()

        self.heading(
            "Monitoring History",
            "Review previously recorded API checks."
        )

        table = ttk.Treeview(
            self.content,
            columns=("API", "Status", "Code", "Latency", "Time"),
            show="headings"
        )

        for column in ("API", "Status", "Code", "Latency", "Time"):
            table.heading(column, text=column)

        table.pack(fill="both", expand=True, padx=30, pady=20)

        history = database_query(
            """
            SELECT apis.name, checks.status,
            checks.status_code, checks.latency,
            checks.checked_at
            FROM checks
            LEFT JOIN apis ON checks.api_id = apis.id
            ORDER BY checks.id DESC
            """,
            fetch=True
        )

        for row in history:

            table.insert(
                "",
                "end",
                values=(
                    row[0] or "Deleted API",
                    row[1],
                    row[2] or "N/A",
                    f"{row[3]:.2f} ms",
                    row[4]
                )
            )

    # ======================================
    # AUTOMATIC MONITORING
    # ======================================

    def show_settings(self):

        self.current_page = "Settings"
        self.clear_content()

        self.heading(
            "Settings",
            "Configure automatic API monitoring."
        )

        tk.Label(
            self.content,
            text="Monitoring Interval (seconds)",
            fg=WHITE,
            bg=BG,
            font=("Arial", 13)
        ).pack(anchor="w", padx=30, pady=15)

        self.interval_entry = tk.Entry(
            self.content,
            width=25,
            font=("Arial", 12)
        )

        self.interval_entry.insert(0, "60")
        self.interval_entry.pack(anchor="w", padx=30)

        tk.Button(
            self.content,
            text="START MONITORING",
            command=self.start_monitoring,
            bg=GREEN,
            fg="black",
            padx=20,
            pady=12
        ).pack(anchor="w", padx=30, pady=20)

        tk.Button(
            self.content,
            text="STOP MONITORING",
            command=self.stop_monitoring,
            bg=RED,
            fg=WHITE,
            padx=20,
            pady=12
        ).pack(anchor="w", padx=30)

        status = "RUNNING" if self.auto_monitoring else "STOPPED"

        self.monitor_status = tk.Label(
            self.content,
            text=f"Monitoring Status: {status}",
            fg=GREEN if self.auto_monitoring else MUTED,
            bg=BG,
            font=("Arial", 12, "bold")
        )

        self.monitor_status.pack(anchor="w", padx=30, pady=25)

    def start_monitoring(self):

        if self.auto_monitoring:
            messagebox.showinfo("PyPulse", "Monitoring is already running.")
            return

        try:

            interval = int(self.interval_entry.get())

            if interval < 5:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Error",
                "Enter an interval of at least 5 seconds."
            )

            return

        self.auto_monitoring = True

        def monitoring_loop():

            while self.auto_monitoring:

                apis = database_query(
                    "SELECT id, url FROM apis",
                    fetch=True
                )

                for api_id, url in apis:

                    if not self.auto_monitoring:
                        break

                    result = check_api(url)
                    save_result(api_id, result)

                self.root.after(0, self.refresh_visible_page)

                for _ in range(interval * 10):

                    if not self.auto_monitoring:
                        break

                    time.sleep(0.1)

        self.monitor_thread = threading.Thread(
            target=monitoring_loop,
            daemon=True
        )

        self.monitor_thread.start()

        self.monitor_status.config(
            text="Monitoring Status: RUNNING",
            fg=GREEN
        )

        messagebox.showinfo("PyPulse", "Automatic monitoring started!")

    def stop_monitoring(self):

        self.auto_monitoring = False

        if hasattr(self, "monitor_status"):
            self.monitor_status.config(
                text="Monitoring Status: STOPPED",
                fg=MUTED
            )

        messagebox.showinfo("PyPulse", "Monitoring stopped.")

    def refresh_visible_page(self):

        if self.current_page == "Dashboard":
            self.show_dashboard()

        elif self.current_page == "History":
            self.show_history()

        elif self.current_page == "Latency Graph":
            self.show_graph()

    # ======================================
    # CLOSE APPLICATION
    # ======================================

    def close_application(self):

        self.auto_monitoring = False
        self.root.destroy()


# ==========================================
# START PYPULSE
# ==========================================

if __name__ == "__main__":

    root = tk.Tk()

    app = PyPulse(root)

    root.mainloop()
