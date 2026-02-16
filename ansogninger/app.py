import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkcalendar import DateEntry
from datetime import timedelta
from datetime import datetime
from .date_utils import parse_db_date, format_date_for_display, today_str
from .controller import AppController
from .database import JobDatabase
from . import document_generator
from . import blob_utils
from . import date_utils


DB_PATH = r"C:\Users\janop\OneDrive\Documents\Job\ansøgninger.sqlite"
OUTPUT_ROOT = r"C:\Users\janop\OneDrive\Documents\Job\ansøgninger"

BLOB_COLUMNS = ["Ansøgning", "CV", "Opslag", "Andet"]
TEXT_COLUMNS = [
    "Firma", "Addresse1", "Addresse2", "Stilling",
    "Noter", "Opslagsmedie"
]

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Ansøgninger - Database Manager")
   
        self.controller = AppController(
            db=JobDatabase(DB_PATH),
            docgen=document_generator,
            blob_utils=blob_utils,
            date_utils=date_utils
        )

        self.selected_id = None
        self.blob_data = {col: None for col in BLOB_COLUMNS}

        self.build_layout()
        self.load_table()

    # ---------------------------------------------------------
    # UI LAYOUT
    # ---------------------------------------------------------
    def build_layout(self):
        self.root.geometry("1500x700")

        # Left side: table
        table_frame = tk.Frame(self.root)
        table_frame.pack(side="left", fill="both", expand=True)

        # --- Scrollbars --- 
        vsb = ttk.Scrollbar(table_frame, orient="vertical") 
        hsb = ttk.Scrollbar(table_frame, orient="horizontal")

        self.tree = ttk.Treeview(
            table_frame,
            columns=("Id", "Firma", "Stilling", "Dato", "Opslagsmedie"),
            show="headings",
            yscrollcommand=vsb.set, 
            xscrollcommand=hsb.set
        )

        vsb.config(command=self.tree.yview) 
        hsb.config(command=self.tree.xview)

        # Layout 
        vsb.pack(side="right", fill="y") 
        hsb.pack(side="bottom", fill="x") 
        self.tree.pack(side="left", fill="both", expand=True)

        self.tree.bind("<Up>", self.on_arrow_key)
        self.tree.bind("<Down>", self.on_arrow_key)

        for col in ("Id", "Firma", "Stilling", "Dato", "Opslagsmedie"):
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c, False))

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

        # Right side: detail panel
        detail_frame = tk.Frame(self.root, padx=10, pady=10)
        detail_frame.grid_columnconfigure(2, minsize=30)
        detail_frame.pack(side="right", fill="y")

        row = 0

        # ID (read-only)
        tk.Label(detail_frame, text="ID:").grid(row=row, column=0, sticky="w")
        self.id_var = tk.StringVar()
        tk.Entry(detail_frame, textvariable=self.id_var, state="readonly").grid(row=row, column=1)
        row += 1

        # Text fields
        self.text_vars = {}
        for col in TEXT_COLUMNS:
            tk.Label(detail_frame, text=f"{col}:").grid(row=row, column=0, sticky="w")
            var = tk.StringVar()
            self.text_vars[col] = var
            tk.Entry(detail_frame, textvariable=var, width=40).grid(row=row, column=1)
            row += 1

        # Dato (Date picker)
        tk.Label(detail_frame, text="Dato:").grid(row=row, column=0, sticky="w")
        self.date_dato = DateEntry(detail_frame, date_pattern="dd-mm-yyyy")
        self.date_dato.grid(row=row, column=1, sticky="w")
        row += 1

        # Opslagsdato (Date picker)
        tk.Label(detail_frame, text="Opslagsdato:").grid(row=row, column=0, sticky="w")
        self.date_opslagsdato = DateEntry(detail_frame, date_pattern="dd-mm-yyyy")
        self.date_opslagsdato.grid(row=row, column=1, sticky="w")
        row += 1

        self.enable_date_scroll(self.date_dato)
        self.enable_date_scroll(self.date_opslagsdato)

        # Jobsamtale checkbox
        self.jobsamtale_var = tk.IntVar()
        tk.Checkbutton(detail_frame, text="Jobsamtale", variable=self.jobsamtale_var).grid(row=row, column=1, sticky="w")
        row += 1

        # BLOB section
        tk.Label(detail_frame, text="Attachments:", font=("Arial", 12, "bold")).grid(row=row, column=0, pady=10)
        row += 1

        self.blob_labels = {}

        for col in BLOB_COLUMNS:
            tk.Label(detail_frame, text=f"{col}:").grid(row=row, column=0, sticky="w")

            # Inner frame to hold Upload + Extract tightly together
            btn_frame = tk.Frame(detail_frame)
            btn_frame.grid(row=row, column=1, sticky="w")

            upload_btn = tk.Button(btn_frame, text="Upload", command=lambda c=col: self.upload_blob(c))
            upload_btn.pack(side="left")

            extract_btn = tk.Button(btn_frame, text="Extract", command=lambda c=col: self.extract_blob(c))
            extract_btn.pack(side="left", padx=(5, 0))

            status_lbl = tk.Label(btn_frame, text=" ", width=2, anchor="w")
            status_lbl.pack(side="left", padx=(5, 0))
            self.blob_labels[col] = status_lbl

            row += 1

        # Buttons
        # Bottom button bar (aligned far left)
        button_bar = tk.Frame(detail_frame)
        button_bar.grid(row=row, column=0, columnspan=4, sticky="w", pady=20)

        tk.Button(button_bar, text="New", command=self.new_record).pack(side="left", padx=(0, 10))
        tk.Button(button_bar, text="Save", command=self.save_record).pack(side="left", padx=(0, 10))
        tk.Button(button_bar, text="Delete", command=self.delete_record).pack(side="left", padx=(0, 10))
        tk.Button(button_bar, text="Refresh", command=self.load_table).pack(side="left")

    # ---------------------------------------------------------
    # TABLE LOADING
    # ---------------------------------------------------------
    def load_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        rows = self.controller.load_all()
        for row in rows:
            Id, Firma, Stilling, Dato, Opslagsmedie = row
            Dato_fmt = format_date_for_display(Dato)
            self.tree.insert("", "end", values=(Id, Firma, Stilling, Dato_fmt, Opslagsmedie))

    # ---------------------------------------------------------
    # ROW SELECTION
    # ---------------------------------------------------------
    def on_row_select(self, event):
        item = self.tree.selection()
        if not item:
            return
        row = self.tree.item(item)["values"]
        self.load_record(row[0])

    # ---------------------------------------------------------
    # LOAD RECORD INTO FORM
    # ---------------------------------------------------------
    def clear_dateentry(self, widget):
        widget.set_date(datetime.today().date())  # required to avoid internal errors
        widget.entry.delete(0, "end")             # this makes it visually empty

    def load_record(self, record_id):
        self.selected_id = record_id
        row = self.controller.load_record(record_id)
        if not row:
            return

        (
            Id, Firma, Addresse1, Addresse2, Stilling,
            Ansøgning, CV, Opslag, Andet,
            Jobsamtale, Dato, Opslagsdato, Noter, Opslagsmedie
        ) = row

        self.id_var.set(Id)
        self.text_vars["Firma"].set(Firma or "")
        self.text_vars["Addresse1"].set(Addresse1 or "")
        self.text_vars["Addresse2"].set(Addresse2 or "")
        self.text_vars["Stilling"].set(Stilling or "")

        parsed_dato = parse_db_date(Dato)
        if parsed_dato:
            self.date_dato.set_date(parsed_dato)
        else:
            self.date_dato.set_date(datetime.today().date())

        parsed_opslagsdato = parse_db_date(Opslagsdato)
        if parsed_opslagsdato:
            self.date_opslagsdato.set_date(parsed_opslagsdato)
        else:
            self.date_opslagsdato.delete(0, "end")

        self.text_vars["Noter"].set(Noter or "")
        self.text_vars["Opslagsmedie"].set(Opslagsmedie or "")

        self.jobsamtale_var.set(Jobsamtale or 0)

        # Load BLOBs
        blob_values = {
            "Ansøgning": Ansøgning,
            "CV": CV,
            "Opslag": Opslag,
            "Andet": Andet
        }

        for col, blob in blob_values.items():
            self.blob_data[col] = blob

        self.update_blob_markers()


    # ---------------------------------------------------------
    # NEW RECORD
    # ---------------------------------------------------------
    def new_record(self):
        self.selected_id = None
        self.id_var.set("")
        for col in TEXT_COLUMNS:
            self.text_vars[col].set("")
        self.jobsamtale_var.set(0)
        for col in BLOB_COLUMNS:
            self.blob_data[col] = None

        self.update_blob_markers()  # clear the A markers
        self.date_dato.set_date(parse_db_date(today_str()))
        self.date_opslagsdato.set_date(parse_db_date(today_str()))


    # ---------------------------------------------------------
    # UPLOAD BLOB
    # ---------------------------------------------------------
    def upload_blob(self, col):
        paths = filedialog.askopenfilenames(
            title="Select files to ZIP",
            filetypes=[("All files", "*.*")]
        )
        if not paths:
            return

        try:
            blob = self.controller.zip_files(paths)
            self.blob_data[col] = blob
            self.update_blob_markers()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to ZIP files:\n{e}")


    # ---------------------------------------------------------
    # EXTRACT BLOB
    # ---------------------------------------------------------
    def extract_blob(self, col):
        blob = self.blob_data[col]
        if not blob:
            messagebox.showerror("Error", "No file stored")
            return

        folder = filedialog.askdirectory(title="Select folder to extract ZIP")
        if not folder:
            return

        try:
            self.controller.unzip_blob(blob, folder)
            messagebox.showinfo("Extracted", f"Files extracted to:\n{folder}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to extract ZIP:\n{e}")


    # ---------------------------------------------------------
    # SAVE RECORD (INSERT OR UPDATE)
    # ---------------------------------------------------------
    def save_record(self):
        # Collect form data
        data = {col: self.text_vars[col].get() for col in TEXT_COLUMNS}
        data["Jobsamtale"] = self.jobsamtale_var.get()

        for col in BLOB_COLUMNS:
            data[col] = self.blob_data[col]

        data["Dato"] = self.date_dato.get()
        data["Opslagsdato"] = self.date_opslagsdato.get()

        # INSERT or UPDATE
        if self.selected_id is None:
            new_id = self.controller.save_record(self.selected_id, data)
            self.selected_id = new_id
        else:
            self.controller.save_record(self.selected_id, data)

        # Reload table
        self.load_table()

        # Reselect the saved row
        if self.selected_id is not None:
            for item in self.tree.get_children(""):
                values = self.tree.item(item)["values"]
                if values and values[0] == self.selected_id:
                    self.tree.selection_set(item)
                    self.tree.focus(item)
                    break

        # Auto-generate application folder + files
        firma = self.text_vars["Firma"].get()
        addresse = self.text_vars["Addresse1"].get()
        postnummer = self.text_vars["Addresse2"].get()
        stilling = self.text_vars["Stilling"].get()

        folder = self.controller.generate_application(firma, addresse, postnummer, stilling)

        print(f"Application generated in: {folder}")

        messagebox.showinfo("Saved", "Record saved")


    # ---------------------------------------------------------
    # DELETE RECORD
    # ---------------------------------------------------------
    def delete_record(self):
        if not self.selected_id:
            return

        if not messagebox.askyesno("Confirm", "Delete this record"):
            return

        # Delete using the database layer
        self.controller.delete_record(self.selected_id)

        # Reload UI
        self.load_table()
        self.new_record()


    # ---------------------------------------------------------
    # SORTING RECORDS
    # ---------------------------------------------------------
    def update_blob_markers(self):
        for col in BLOB_COLUMNS:
            blob = self.blob_data.get(col)
            self.blob_labels[col].config(text="A" if blob else "")

    def _get_sort_value(self, value, col):
        """Extract and convert sort value based on column type."""
        if col == "Dato":
            return self._parse_date_for_sort(value)
        elif col == "Id":
            return self._parse_id_for_sort(value)
        else:
            return value.lower() if isinstance(value, str) else value

    def _parse_date_for_sort(self, value):
        """Parse date value, returning datetime.min.date() if invalid or empty."""
        if not value:
            return datetime.min.date()
        try:
            return datetime.strptime(value, "%d-%m-%Y").date()
        except Exception:
            return datetime.min.date()

    def _parse_id_for_sort(self, value):
        """Parse ID value, returning int if possible, else string."""
        try:
            return int(value)
        except ValueError:
            return value

    def _reselect_row_after_sort(self):
        """Re-select the currently selected row by record ID after sorting."""
        if self.selected_id is None:
            return
        for item in self.tree.get_children(""):
            values = self.tree.item(item)["values"]
            if values and values[0] == self.selected_id:
                self.tree.selection_set(item)
                self.tree.focus(item)
                break

    def sort_by_column(self, col, reverse):
        data = []

        for child in self.tree.get_children(""):
            value = self.tree.set(child, col)
            sort_value = self._get_sort_value(value, col)
            data.append((sort_value, child))

        # Sort
        data.sort(reverse=reverse)

        # Reorder rows
        for index, (_, child) in enumerate(data):
            self.tree.move(child, "", index)

        # Toggle direction
        self.tree.heading(col, command=lambda: self.sort_by_column(col, not reverse))

        # Re-select the row after sorting
        self._reselect_row_after_sort()
        
    # ---------------------------------------------------------
    # ENABLE DATE SCROLLING
    # ---------------------------------------------------------
    def enable_date_scroll(self, widget):
        def on_scroll(event):
            # Scroll up = +1 day, scroll down = -1 day
            delta = 1 if event.delta > 0 else -1
            current = widget.get_date()
            new_date = current + timedelta(days=delta)
            widget.set_date(new_date)

        widget.bind("<MouseWheel>", on_scroll)          # Windows
        widget.bind("<Button-4>", lambda e: on_scroll(type("Event", (), {"delta": 120})))   # Linux scroll up
        widget.bind("<Button-5>", lambda e: on_scroll(type("Event", (), {"delta": -120})))  # Linux scroll down

    # ---------------------------------------------------------
    # HANDLE KEYBOARD NAVIGATION
    # ---------------------------------------------------------
    def on_key_move(self, event):
        # After the key press, let Treeview update selection, then load the record
        self.root.after(10, self._load_selected_after_key)

    def _load_selected_after_key(self):
        item = self.tree.selection()
        if not item:
            return
        row = self.tree.item(item)["values"]
        record_id = row[0]
        self.load_record(record_id)

    def on_arrow_key(self, event):
        # Let Treeview process the keypress first
        self.root.after(1, self._update_after_arrow)

    def _update_after_arrow(self):
        item = self.tree.focus()  # <-- this is the row under the cursor
        if not item:
            return
        self.tree.selection_set(item)
        row = self.tree.item(item)["values"]
        if row:
            self.load_record(row[0])

def main():
    root = tk.Tk()
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()

 