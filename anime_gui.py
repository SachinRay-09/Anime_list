import os
import mysql.connector
import ttkbootstrap as tb
from tkinter import messagebox, LEFT, X, W, CENTER

# MySQL connection details
DB_NAME = 'Anime'
TABLE_NAME = 'anime_info'
USER = 'root'
PASSWORD = '11111111'
HOST = 'localhost'

# Table creation SQL
TABLES = {}
TABLES[TABLE_NAME] = (
    f"""
    CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
        Name VARCHAR(255) UNIQUE,
        Rating FLOAT CHECK (Rating >= 0 AND Rating <= 10),
        Episodes INT,
        Seasons INT,
        Anime_Status VARCHAR(100),
        Upcoming_seasons VARCHAR(100),
        Category VARCHAR(100)
    )
    """
)

# Connect to MySQL and ensure table exists
def get_db_cursor():
    cnx = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST)
    cursor = cnx.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    cursor.close()
    cnx.close()
    cnx = mysql.connector.connect(user=USER, password=PASSWORD, host=HOST, database=DB_NAME)
    cursor = cnx.cursor()
    cursor.execute(TABLES[TABLE_NAME])
    cnx.commit()
    return cnx, cursor

def anime_exists(cursor, name):
    cursor.execute(f"SELECT 1 FROM {TABLE_NAME} WHERE Name = %s", (name,))
    return cursor.fetchone() is not None

def insert_anime(cursor, cnx, data):
    sql = f"""
    INSERT INTO {TABLE_NAME} (Name, Rating, Episodes, Seasons, Anime_Status, Upcoming_seasons, Category)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(sql, data)
    cnx.commit()

# Add Ranking column if not exists
def ensure_ranking_column(cursor):
    cursor.execute(f"""
        SHOW COLUMNS FROM {TABLE_NAME} LIKE 'Ranking'
    """)
    if not cursor.fetchone():
        cursor.execute(f"ALTER TABLE {TABLE_NAME} ADD COLUMN Ranking INT")

# Update rankings after each insert
def update_rankings(cursor, cnx):
    # Use MySQL variables to assign rank by rating (highest = 1)
    cursor.execute(f"""
        SET @rank := 0;
    """)
    cursor.execute(f"""
        UPDATE {TABLE_NAME} t
        JOIN (
            SELECT Name, (@rank := @rank + 1) AS new_rank
            FROM {TABLE_NAME}
            ORDER BY Rating DESC, Name ASC
        ) ranked
        ON t.Name = ranked.Name
        SET t.Ranking = ranked.new_rank;
    """)
    cnx.commit()

# Read anime names from file
def get_anime_names():
    file_path = os.path.join(os.path.dirname(__file__), 'Completed_aniinfo.txt')
    if not os.path.exists(file_path):
        messagebox.showerror("File Not Found", f"File not found: {file_path}")
        return []
    with open(file_path, 'r', encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip()]

class AnimeEntryApp(tb.Window):
    def __init__(self):
        super().__init__(themename="flatly")
        self.title("Anime Database Entry")
        self.geometry("500x480")
        self.resizable(False, False)
        self.cnx, self.cursor = get_db_cursor()
        ensure_ranking_column(self.cursor)
        update_rankings(self.cursor, self.cnx)  # Ensure all rankings are up to date on startup
        self.anime_names = get_anime_names()
        self.total = len(self.anime_names)
        self.current_index = self.find_first_unentered()
        self.create_widgets()
        self.load_anime()

    def find_first_unentered(self):
        for idx, name in enumerate(self.anime_names):
            if not anime_exists(self.cursor, name):
                return idx
        messagebox.showinfo("Done", "All anime names in the file are already in the database.")
        self.destroy()
        return 0

    def create_widgets(self):
        # Show All Anime button at the top
        top_frame = tb.Frame(self)
        top_frame.pack(fill=X, pady=(10, 0))
        show_btn = tb.Button(top_frame, text="Show All Anime", style="info.TButton", command=self.show_all_anime)
        show_btn.pack(side=LEFT, padx=20)
        # Anime name at the top
        self.name_label = tb.Label(self, text="", font=("Segoe UI", 18, "bold"), anchor=CENTER)
        self.name_label.pack(pady=(8, 8))
        self.progress = tb.Label(self, text="", font=("Segoe UI", 12, "bold"), anchor=CENTER)
        self.progress.pack(pady=(0, 12))
        self.fields = {}
        self.field_labels = {}
        self.field_order = []  # To keep track of field order for navigation
        field_info = [
            ("Rating (0-10)", "rating"),
            ("Episodes", "episodes"),
            ("Seasons", "seasons"),
            ("Anime Status", "anime_status"),
            ("Upcoming Seasons", "upcoming_seasons"),
            ("Category", "category"),
        ]
        for idx, (label, key) in enumerate(field_info):
            frame = tb.Frame(self)
            frame.pack(fill=X, padx=40, pady=3)
            lbl = tb.Label(frame, text=label, width=18, anchor=W, font=("Segoe UI", 11, "bold"))
            lbl.pack(side=LEFT)
            entry = tb.Entry(frame, width=25, font=("Segoe UI", 11))
            entry.pack(side=LEFT, fill=X, expand=True)
            self.fields[key] = entry
            self.field_labels[key] = lbl
            self.field_order.append(entry)
            # Bind arrow keys and Enter for navigation
            entry.bind('<Down>', self.focus_next_entry)
            entry.bind('<Up>', self.focus_prev_entry)
            entry.bind('<Return>', self.handle_enter)
        btn_frame = tb.Frame(self)
        btn_frame.pack(pady=24)
        self.submit_btn = tb.Button(btn_frame, text="Submit", style="success.TButton", command=self.submit, width=16)
        self.submit_btn.pack(side=LEFT, padx=16, ipadx=8, ipady=6)
        self.skip_btn = tb.Button(btn_frame, text="Skip", style="secondary.TButton", command=self.skip, width=10)
        self.skip_btn.pack(side=LEFT, padx=16, ipadx=6, ipady=6)

    def focus_next_entry(self, event):
        widget = event.widget
        if widget in self.field_order:
            idx = self.field_order.index(widget)
            if idx < len(self.field_order) - 1:
                self.field_order[idx + 1].focus_set()
        return "break"

    def focus_prev_entry(self, event):
        widget = event.widget
        if widget in self.field_order:
            idx = self.field_order.index(widget)
            if idx > 0:
                self.field_order[idx - 1].focus_set()
        return "break"

    def handle_enter(self, event):
        self.submit()
        return "break"

    def load_anime(self):
        if self.current_index >= self.total:
            messagebox.showinfo("Done", "All anime names in the file are already in the database.")
            self.cursor.close()
            self.cnx.close()
            self.destroy()
            return
        name = self.anime_names[self.current_index]
        # Skip if already in DB (shouldn't happen, but for safety)
        while anime_exists(self.cursor, name):
            self.current_index += 1
            if self.current_index >= self.total:
                messagebox.showinfo("Done", "All anime names in the file are already in the database.")
                self.cursor.close()
                self.cnx.close()
                self.destroy()
                return
            name = self.anime_names[self.current_index]
        self.progress.config(text=f"Anime {self.current_index+1} of {self.total}")
        self.name_label.config(text=name)
        for entry in self.fields.values():
            entry.delete(0, 'end')
        for lbl in self.field_labels.values():
            lbl.configure(style="TLabel")
        # Focus the first entry
        if self.field_order:
            self.field_order[0].focus_set()

    def submit(self):
        name = self.anime_names[self.current_index]
        # Input validation: check for empty fields
        empty_fields = [key for key, entry in self.fields.items() if not entry.get().strip()]
        if empty_fields:
            for key in empty_fields:
                self.field_labels[key].configure(style="danger.TLabel")
            first_empty = empty_fields[0].replace('_', ' ').title()
            messagebox.showwarning(
                "Input Warning",
                f"[{first_empty}] box is empty, please fill all boxes to submit the final result"
            )
            # Focus the first empty field
            if self.field_order:
                idx = list(self.fields.keys()).index(empty_fields[0])
                self.field_order[idx].focus_set()
            return
        try:
            rating = float(self.fields["rating"].get())
            if not (0 <= rating <= 10):
                raise ValueError
        except ValueError:
            self.field_labels["rating"].configure(style="danger.TLabel")
            messagebox.showerror("Input Error", "Rating must be a number between 0 and 10.")
            self.fields["rating"].focus_set()
            return
        try:
            episodes = int(self.fields["episodes"].get())
        except ValueError:
            self.field_labels["episodes"].configure(style="danger.TLabel")
            messagebox.showerror("Input Error", "Episodes must be an integer.")
            self.fields["episodes"].focus_set()
            return
        try:
            seasons = int(self.fields["seasons"].get())
        except ValueError:
            self.field_labels["seasons"].configure(style="danger.TLabel")
            messagebox.showerror("Input Error", "Seasons must be an integer.")
            self.fields["seasons"].focus_set()
            return
        anime_status = self.fields["anime_status"].get()
        upcoming_seasons = self.fields["upcoming_seasons"].get()
        category = self.fields["category"].get()
        data = (name, rating, episodes, seasons, anime_status, upcoming_seasons, category)
        try:
            insert_anime(self.cursor, self.cnx, data)
            update_rankings(self.cursor, self.cnx)
            # Show success message and focus first entry after closing
            messagebox.showinfo("Success", f"'{name}' added to database. Rankings updated.")
        except mysql.connector.Error as err:
            messagebox.showerror("DB Error", f"Failed to insert '{name}': {err}")
            return
        self.current_index += 1
        self.load_anime()

    def skip(self):
        self.current_index += 1
        self.load_anime()

    def show_all_anime(self):
        # Create a new window
        win = tb.Toplevel()
        win.title("All Anime List")
        win.geometry("1100x500")
        columns = ("Name", "Rating", "Episodes", "Seasons", "Anime Status", "Upcoming Seasons", "Category", "Ranking")
        tree = tb.Treeview(win, columns=columns, show="headings", height=20)
        for col in columns:
            tree.heading(col, text=col)
            if col == "Name":
                tree.column(col, width=200, anchor=W)
            elif col == "Category":
                tree.column(col, width=120, anchor=W)
            elif col == "Ranking":
                tree.column(col, width=80, anchor=CENTER)
            else:
                tree.column(col, width=110, anchor=CENTER)
        vsb = tb.Scrollbar(win, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        self.refresh_treeview(tree)

        # Context menu
        menu = tb.Menu(win, tearoff=0)
        menu.add_command(label="Update", command=lambda: self.update_selected_anime(tree, win))
        menu.add_command(label="Remove", command=lambda: self.remove_selected_anime(tree, win))

        def show_context_menu(event):
            iid = tree.identify_row(event.y)
            if iid:
                tree.selection_set(iid)
                menu.tk_popup(event.x_root, event.y_root)
        tree.bind("<Button-3>", show_context_menu)

    def refresh_treeview(self, tree):
        tree.delete(*tree.get_children())
        self.cursor.execute(f"SELECT Name, Rating, Episodes, Seasons, Anime_Status, Upcoming_seasons, Category, Ranking FROM {TABLE_NAME} ORDER BY Ranking ASC, Name ASC")
        for row in self.cursor.fetchall():
            tree.insert("", "end", values=tuple(row))

    def update_selected_anime(self, tree, parent_win):
        selected = tree.selection()
        if not selected:
            return
        values = tree.item(selected[0], "values")
        # Open update dialog
        update_win = tb.Toplevel(parent_win)
        update_win.title(f"Update Anime: {values[0]}")
        update_win.geometry("400x500")
        update_win.resizable(False, False)
        fields = ["Name", "Rating", "Episodes", "Seasons", "Anime Status", "Upcoming Seasons", "Category"]
        entries = {}
        for i, field in enumerate(fields):
            lbl = tb.Label(update_win, text=field, width=16, anchor=W, font=("Segoe UI", 10, "bold"))
            lbl.grid(row=i, column=0, padx=20, pady=10, sticky=W)
            entry = tb.Entry(update_win, width=22, font=("Segoe UI", 10))
            entry.grid(row=i, column=1, padx=10, pady=10, sticky="ew")
            entry.insert(0, values[i])
            if field == "Name":
                entry.config(state="readonly")
            entries[field] = entry
        update_win.grid_columnconfigure(1, weight=1)
        def save_update(event=None):
            try:
                rating = float(entries["Rating"].get())
                episodes = int(entries["Episodes"].get())
                seasons = int(entries["Seasons"].get())
            except ValueError:
                messagebox.showerror("Input Error", "Rating must be a number, Episodes and Seasons must be integers.", parent=update_win)
                return
            anime_status = entries["Anime Status"].get()
            upcoming_seasons = entries["Upcoming Seasons"].get()
            category = entries["Category"].get()
            name = entries["Name"].get()
            self.cursor.execute(f"""
                UPDATE {TABLE_NAME}
                SET Rating=%s, Episodes=%s, Seasons=%s, Anime_Status=%s, Upcoming_seasons=%s, Category=%s
                WHERE Name=%s
            """, (rating, episodes, seasons, anime_status, upcoming_seasons, category, name))
            self.cnx.commit()
            update_rankings(self.cursor, self.cnx)
            self.refresh_treeview(tree)
            messagebox.showinfo("Success", f"'{name}' updated.", parent=update_win)
            update_win.destroy()
        # Save button in last row, spanning both columns
        save_btn = tb.Button(update_win, text="Save", style="success.TButton", command=save_update, width=12)
        save_btn.grid(row=len(fields), column=0, columnspan=2, pady=24, padx=20, sticky="ew")
        # Bind Enter key to save_update for all entries and dialog
        for entry in entries.values():
            entry.bind('<Return>', save_update)
        update_win.bind('<Return>', save_update)
        # Focus first editable entry
        for field in fields:
            if field != "Name":
                entries[field].focus_set()
                break

    def remove_selected_anime(self, tree, parent_win):
        selected = tree.selection()
        if not selected:
            return
        values = tree.item(selected[0], "values")
        name = values[0]
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to remove '{name}'?", parent=parent_win):
            self.cursor.execute(f"DELETE FROM {TABLE_NAME} WHERE Name=%s", (name,))
            self.cnx.commit()
            update_rankings(self.cursor, self.cnx)
            self.refresh_treeview(tree)
            messagebox.showinfo("Deleted", f"'{name}' has been removed.", parent=parent_win)

if __name__ == "__main__":
    app = AnimeEntryApp()
    app.mainloop() 