import customtkinter as ctk  # type: ignore[import-not-found]
import sqlite3
from tkinter import messagebox
from datetime import datetime
import matplotlib.pyplot as plt  # type: ignore
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # type: ignore


# ==========================================
# CONFIGURATION
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#0B1120"
SIDEBAR = "#111A2E"
CARD = "#17233B"
ACCENT = "#7866FF"
GREEN = "#22C993"
RED = "#FF637D"
WHITE = "#FFFFFF"
MUTED = "#8493AA"


# ==========================================
# DATABASE
# ==========================================

connection = sqlite3.connect("luxefinance.db")
cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    amount REAL NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    date TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS settings (
    name TEXT PRIMARY KEY,
    value REAL
)
""")

cursor.execute("""
INSERT OR IGNORE INTO settings (name, value)
VALUES ('monthly_budget', 5000)
""")

connection.commit()


# ==========================================
# MAIN APPLICATION
# ==========================================

class LuxeFinance(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("LuxeFinance | Personal Finance Manager")
        self.geometry("1250x780")
        self.minsize(1050, 650)
        self.configure(fg_color=BG)

        self.current_page = None

        self.create_sidebar()
        self.create_main_area()

        self.show_dashboard()
        self.protocol("WM_DELETE_WINDOW", self.close_application)

    def close_application(self):

        connection.close()
        self.destroy()

    # ======================================
    # SIDEBAR
    # ======================================

    def create_sidebar(self):

        self.sidebar = ctk.CTkFrame(
            self,
            width=230,
            fg_color=SIDEBAR,
            corner_radius=0
        )

        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="✦ LuxeFinance",
            font=("Arial", 25, "bold"),
            text_color=WHITE
        ).pack(pady=(35, 5), padx=20)

        ctk.CTkLabel(
            self.sidebar,
            text="PERSONAL FINANCE MANAGER",
            font=("Arial", 9),
            text_color=MUTED
        ).pack(pady=(0, 35))

        self.nav_button("⌂", "Dashboard", self.show_dashboard)
        self.nav_button("↕", "Transactions", self.show_transactions)
        self.nav_button("◉", "Analytics", self.show_analytics)
        self.nav_button("◎", "Budget", self.show_budget)

        ctk.CTkFrame(
            self.sidebar,
            height=2,
            fg_color="#26334D"
        ).pack(fill="x", padx=20, pady=30)

        ctk.CTkLabel(
            self.sidebar,
            text="YOUR MONEY.\nYOUR CONTROL.",
            font=("Arial", 17, "bold"),
            text_color=WHITE,
            justify="left"
        ).pack(side="bottom", pady=35, padx=20, anchor="w")

    def nav_button(self, icon, text, command):

        button = ctk.CTkButton(
            self.sidebar,
            text=f"   {icon}     {text}",
            font=("Arial", 15),
            height=48,
            anchor="w",
            fg_color="transparent",
            hover_color="#263653",
            text_color="#C5D0E0",
            corner_radius=10,
            command=command
        )

        button.pack(fill="x", padx=15, pady=5)

    # ======================================
    # MAIN AREA
    # ======================================

    def create_main_area(self):

        self.main = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        self.main.pack(
            side="right",
            fill="both",
            expand=True
        )

    def clear_main(self):

        for widget in self.main.winfo_children():
            widget.destroy()

    def heading(self, title, subtitle):

        ctk.CTkLabel(
            self.main,
            text=title,
            font=("Arial", 29, "bold"),
            text_color=WHITE
        ).pack(anchor="w", padx=35, pady=(30, 3))

        ctk.CTkLabel(
            self.main,
            text=subtitle,
            font=("Arial", 13),
            text_color=MUTED
        ).pack(anchor="w", padx=35, pady=(0, 25))

    # ======================================
    # FINANCIAL CALCULATIONS
    # ======================================

    def get_totals(self):

        cursor.execute("""
        SELECT type, SUM(amount)
        FROM transactions
        GROUP BY type
        """)

        results = dict(cursor.fetchall())

        income = results.get("Income") or 0
        expenses = results.get("Expense") or 0

        return income, expenses, income - expenses

    def get_month_totals(self):

        month = datetime.now().strftime("%Y-%m")

        cursor.execute("""
        SELECT type, SUM(amount)
        FROM transactions
        WHERE date LIKE ?
        GROUP BY type
        """, (month + "%",))

        results = dict(cursor.fetchall())

        income = results.get("Income") or 0
        expenses = results.get("Expense") or 0

        return income, expenses

    def money(self, amount):

        return f"ZMW {amount:,.2f}"

    # ======================================
    # DASHBOARD
    # ======================================

    def show_dashboard(self):

        self.clear_main()

        self.heading(
            "Dashboard",
            "Here's what's happening with your finances."
        )

        income, expenses, balance = self.get_totals()

        monthly_income, monthly_expenses = self.get_month_totals()

        # SUMMARY CARDS

        cards = ctk.CTkFrame(
            self.main,
            fg_color="transparent"
        )

        cards.pack(fill="x", padx=25)

        self.summary_card(
            cards,
            "TOTAL BALANCE",
            self.money(balance),
            "Your available balance",
            ACCENT
        )

        self.summary_card(
            cards,
            "TOTAL INCOME",
            self.money(income),
            "All recorded income",
            GREEN
        )

        self.summary_card(
            cards,
            "TOTAL EXPENSES",
            self.money(expenses),
            "All recorded expenses",
            RED
        )

        # MONTHLY OVERVIEW

        overview = ctk.CTkFrame(
            self.main,
            fg_color=CARD,
            corner_radius=15
        )

        overview.pack(fill="x", padx=35, pady=25)

        ctk.CTkLabel(
            overview,
            text="MONTHLY OVERVIEW",
            font=("Arial", 16, "bold"),
            text_color=WHITE
        ).pack(anchor="w", padx=20, pady=(20, 12))

        ctk.CTkLabel(
            overview,
            text=f"Income: {self.money(monthly_income)}",
            text_color=GREEN,
            font=("Arial", 14, "bold")
        ).pack(anchor="w", padx=20, pady=5)

        ctk.CTkLabel(
            overview,
            text=f"Expenses: {self.money(monthly_expenses)}",
            text_color=RED,
            font=("Arial", 14, "bold")
        ).pack(anchor="w", padx=20, pady=5)

        monthly_balance = monthly_income - monthly_expenses

        ctk.CTkLabel(
            overview,
            text=f"Monthly remaining: {self.money(monthly_balance)}",
            text_color=WHITE,
            font=("Arial", 15, "bold")
        ).pack(anchor="w", padx=20, pady=(5, 20))

        # RECENT TRANSACTIONS

        ctk.CTkLabel(
            self.main,
            text="Recent Transactions",
            font=("Arial", 20, "bold"),
            text_color=WHITE
        ).pack(anchor="w", padx=35, pady=(5, 10))

        self.transaction_list(self.main, limit=5)

        # ADD BUTTON

        ctk.CTkButton(
            self.main,
            text="+ Add Transaction",
            fg_color=ACCENT,
            hover_color="#6150DD",
            height=42,
            corner_radius=10,
            command=self.add_transaction
        ).pack(anchor="e", padx=35, pady=15)

    def summary_card(self, parent, title, amount, subtitle, color):

        card = ctk.CTkFrame(
            parent,
            fg_color=CARD,
            corner_radius=15,
            width=220,
            height=145
        )

        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=7
        )

        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 11, "bold"),
            text_color=MUTED
        ).pack(anchor="w", padx=15, pady=(17, 8))

        ctk.CTkLabel(
            card,
            text=amount,
            font=("Arial", 19, "bold"),
            text_color=color
        ).pack(anchor="w", padx=15)

        ctk.CTkLabel(
            card,
            text=subtitle,
            font=("Arial", 10),
            text_color=MUTED
        ).pack(anchor="w", padx=15, pady=8)

    # ======================================
    # TRANSACTION LIST
    # ======================================

    def transaction_list(self, parent, limit=None):

        frame = ctk.CTkScrollableFrame(
            parent,
            fg_color=CARD,
            corner_radius=12,
            height=220
        )

        frame.pack(fill="both", expand=True, padx=35, pady=5)

        query = """
        SELECT id, type, amount, category, description, date
        FROM transactions
        ORDER BY id DESC
        """

        if limit:
            query += f" LIMIT {int(limit)}"

        cursor.execute(query)

        records = cursor.fetchall()

        if not records:

            ctk.CTkLabel(
                frame,
                text="No transactions yet. Add your first transaction!",
                text_color=MUTED
            ).pack(pady=35)

            return

        for record in records:

            id_, type_, amount, category, description, date = record

            color = GREEN if type_ == "Income" else RED

            row = ctk.CTkFrame(
                frame,
                fg_color="#202F49",
                corner_radius=8
            )

            row.pack(fill="x", padx=5, pady=5)

            left = ctk.CTkFrame(
                row,
                fg_color="transparent"
            )

            left.pack(side="left", padx=12, pady=10)

            ctk.CTkLabel(
                left,
                text=category,
                font=("Arial", 13, "bold"),
                text_color=WHITE
            ).pack(anchor="w")

            ctk.CTkLabel(
                left,
                text=f"{description}  •  {date}",
                font=("Arial", 10),
                text_color=MUTED
            ).pack(anchor="w")

            ctk.CTkLabel(
                row,
                text=f"{'+' if type_ == 'Income' else '-'}{self.money(amount)}",
                text_color=color,
                font=("Arial", 13, "bold")
            ).pack(side="right", padx=15)

    # ======================================
    # ADD TRANSACTION
    # ======================================

    def add_transaction(self):

        dialog = ctk.CTkToplevel(self)

        dialog.title("New Transaction")
        dialog.geometry("420x510")
        dialog.configure(fg_color=BG)

        dialog.transient(self)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text="New Transaction",
            font=("Arial", 25, "bold"),
            text_color=WHITE
        ).pack(pady=(25, 20))

        type_var = ctk.StringVar(value="Expense")

        ctk.CTkLabel(
            dialog,
            text="Transaction Type",
            text_color=MUTED
        ).pack(anchor="w", padx=35)

        ctk.CTkSegmentedButton(
            dialog,
            values=["Income", "Expense"],
            variable=type_var,
            selected_color=ACCENT
        ).pack(fill="x", padx=35, pady=10)

        ctk.CTkLabel(
            dialog,
            text="Amount (ZMW)",
            text_color=MUTED
        ).pack(anchor="w", padx=35)

        amount_entry = ctk.CTkEntry(
            dialog,
            placeholder_text="Enter amount",
            height=40
        )

        amount_entry.pack(fill="x", padx=35, pady=8)

        ctk.CTkLabel(
            dialog,
            text="Category",
            text_color=MUTED
        ).pack(anchor="w", padx=35)

        category = ctk.CTkComboBox(
            dialog,
            values=[
                "Salary",
                "Allowance",
                "Business",
                "Food",
                "Transport",
                "Shopping",
                "Education",
                "Entertainment",
                "Bills",
                "Health",
                "Other"
            ],
            height=40
        )

        category.pack(fill="x", padx=35, pady=8)

        ctk.CTkLabel(
            dialog,
            text="Description",
            text_color=MUTED
        ).pack(anchor="w", padx=35)

        description = ctk.CTkEntry(
            dialog,
            placeholder_text="What was this transaction for?",
            height=40
        )

        description.pack(fill="x", padx=35, pady=8)

        def save():

            try:

                amount = float(amount_entry.get())

                if amount <= 0:
                    raise ValueError

            except ValueError:

                messagebox.showerror(
                    "Invalid Amount",
                    "Please enter a valid positive amount.",
                    parent=dialog
                )

                return

            if not category.get().strip():

                messagebox.showerror(
                    "Missing Category",
                    "Please enter a category.",
                    parent=dialog
                )

                return

            cursor.execute("""
            INSERT INTO transactions
            (type, amount, category, description, date)
            VALUES (?, ?, ?, ?, ?)
            """, (
                type_var.get(),
                amount,
                category.get(),
                description.get(),
                datetime.now().strftime("%Y-%m-%d")
            ))

            connection.commit()

            dialog.destroy()

            self.show_dashboard()

        ctk.CTkButton(
            dialog,
            text="Save Transaction",
            fg_color=ACCENT,
            hover_color="#6150DD",
            height=45,
            command=save
        ).pack(fill="x", padx=35, pady=25)

    # ======================================
    # TRANSACTIONS PAGE
    # ======================================

    def show_transactions(self):

        self.clear_main()

        self.heading(
            "Transactions",
            "Manage and review your financial activity."
        )

        ctk.CTkButton(
            self.main,
            text="+ Add Transaction",
            fg_color=ACCENT,
            height=42,
            command=self.add_transaction
        ).pack(anchor="e", padx=35, pady=10)

        self.transaction_list(self.main)

        ctk.CTkButton(
            self.main,
            text="Delete Selected / Latest Transaction",
            fg_color=RED,
            hover_color="#D84B68",
            height=40,
            command=self.delete_transaction
        ).pack(anchor="e", padx=35, pady=15)

    def delete_transaction(self):

        cursor.execute("""
        SELECT id, type, amount, category
        FROM transactions
        ORDER BY id DESC
        LIMIT 1
        """)

        record = cursor.fetchone()

        if not record:

            messagebox.showinfo(
                "Transactions",
                "There are no transactions to delete."
            )

            return

        answer = messagebox.askyesno(
            "Delete Transaction",
            f"Delete the latest transaction?\n\n"
            f"{record[1]} - {record[3]} - {self.money(record[2])}"
        )

        if answer:

            cursor.execute(
                "DELETE FROM transactions WHERE id = ?",
                (record[0],)
            )

            connection.commit()

            self.show_transactions()

    # ======================================
    # ANALYTICS PAGE
    # ======================================

    def show_analytics(self):

        self.clear_main()

        self.heading(
            "Financial Analytics",
            "Understand where your money goes."
        )

        income, expenses, balance = self.get_totals()

        ctk.CTkLabel(
            self.main,
            text=f"Total Income: {self.money(income)}",
            text_color=GREEN,
            font=("Arial", 16, "bold")
        ).pack(pady=8)

        ctk.CTkLabel(
            self.main,
            text=f"Total Expenses: {self.money(expenses)}",
            text_color=RED,
            font=("Arial", 16, "bold")
        ).pack(pady=8)

        cursor.execute("""
        SELECT category, SUM(amount)
        FROM transactions
        WHERE type = 'Expense'
        GROUP BY category
        """)

        categories = cursor.fetchall()

        if not categories:

            ctk.CTkLabel(
                self.main,
                text="Add expenses to see your spending analytics.",
                text_color=MUTED
            ).pack(pady=40)

            return

        names = [item[0] for item in categories]
        values = [item[1] for item in categories]

        figure, ax = plt.subplots(figsize=(7, 4))

        figure.patch.set_facecolor(CARD)
        ax.set_facecolor(CARD)

        ax.pie(
            values,
            labels=names,
            autopct="%1.1f%%",
            startangle=90,
            textprops={"color": "white"}
        )

        ax.set_title(
            "Spending by Category",
            color="white",
            fontsize=14
        )

        figure.tight_layout()

        canvas = FigureCanvasTkAgg(
            figure,
            master=self.main
        )

        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=30,
            pady=20
        )

        plt.close(figure)

    # ======================================
    # BUDGET PAGE
    # ======================================

    def show_budget(self):

        self.clear_main()

        self.heading(
            "Budget Manager",
            "Plan your monthly spending."
        )

        monthly_income, monthly_expenses = self.get_month_totals()

        cursor.execute("""
        SELECT value FROM settings
        WHERE name = 'monthly_budget'
        """)

        budget = cursor.fetchone()[0]

        remaining = budget - monthly_expenses

        card = ctk.CTkFrame(
            self.main,
            fg_color=CARD,
            corner_radius=15
        )

        card.pack(fill="x", padx=35, pady=15)

        ctk.CTkLabel(
            card,
            text="MONTHLY SPENDING BUDGET",
            font=("Arial", 13, "bold"),
            text_color=MUTED
        ).pack(anchor="w", padx=20, pady=(20, 10))

        ctk.CTkLabel(
            card,
            text=self.money(budget),
            font=("Arial", 30, "bold"),
            text_color=WHITE
        ).pack(anchor="w", padx=20)

        ctk.CTkLabel(
            card,
            text=f"Spent: {self.money(monthly_expenses)}",
            text_color=RED
        ).pack(anchor="w", padx=20, pady=8)

        ctk.CTkLabel(
            card,
            text=f"Remaining: {self.money(remaining)}",
            text_color=GREEN if remaining >= 0 else RED
        ).pack(anchor="w", padx=20, pady=5)

        progress = min(monthly_expenses / budget, 1) if budget > 0 else 0

        bar = ctk.CTkProgressBar(
            card,
            progress_color=ACCENT,
            height=15
        )

        bar.pack(fill="x", padx=20, pady=20)

        bar.set(progress)

        percentage = (monthly_expenses / budget * 100) if budget > 0 else 0

        ctk.CTkLabel(
            card,
            text=f"{percentage:.1f}% of your budget used",
            text_color=MUTED
        ).pack(anchor="w", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            self.main,
            text="Update Monthly Budget",
            font=("Arial", 19, "bold"),
            text_color=WHITE
        ).pack(anchor="w", padx=35, pady=(25, 10))

        entry = ctk.CTkEntry(
            self.main,
            placeholder_text="Enter new monthly budget",
            height=45,
            width=350
        )

        entry.pack(anchor="w", padx=35, pady=5)

        def update_budget():

            try:

                value = float(entry.get())

                if value <= 0:
                    raise ValueError

            except ValueError:

                messagebox.showerror(
                    "Invalid Budget",
                    "Enter a valid positive budget."
                )

                return

            cursor.execute("""
            UPDATE settings
            SET value = ?
            WHERE name = 'monthly_budget'
            """, (value,))

            connection.commit()

            self.show_budget()

            messagebox.showinfo(
                "Budget Updated",
                "Your monthly budget has been updated."
            )

        ctk.CTkButton(
            self.main,
            text="Update Budget",
            fg_color=ACCENT,
            height=42,
            width=200,
            command=update_budget
        ).pack(anchor="w", padx=35, pady=15)


# ==========================================
# START APPLICATION
# ==========================================

if __name__ == "__main__":

    app = LuxeFinance()

    app.mainloop()