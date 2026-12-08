import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Pillow is optional, but it enables JPG, JPEG, WEBP and other image previews.
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    Image = None
    ImageTk = None
    PIL_AVAILABLE = False

# -------------------------------------------------
# FileFlow - Smart File Organizer + File Preview
# -------------------------------------------------

selected_folder = ""
undo_history = []
file_paths = {}
search_var = None
category_filter_var = None
image_preview_photo = None

# Colors
BG = "#0F172A"
CARD = "#1E293B"
ACCENT = "#3B82F6"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
GREEN = "#22C55E"
ORANGE = "#F59E0B"

FILE_TYPES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"],
    "Documents": [".pdf", ".docx", ".txt", ".doc", ".xlsx", ".xls",
                  ".pptx", ".ppt", ".csv"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"]
}

# These formats can be displayed as text inside the preview panel.
TEXT_PREVIEW_EXTENSIONS = {
    ".txt", ".csv", ".json", ".py", ".md", ".log", ".html", ".css",
    ".js", ".xml", ".yaml", ".yml", ".ini"
}

stats_labels = {}


def get_category(filename):
    extension = os.path.splitext(filename)[1].lower()

    for category, extensions in FILE_TYPES.items():
        if extension in extensions:
            return category

    return "Others"


def get_unique_filename(destination, filename):
    name, extension = os.path.splitext(filename)
    new_filename = filename
    counter = 1

    while os.path.exists(os.path.join(destination, new_filename)):
        new_filename = f"{name}_{counter}{extension}"
        counter += 1

    return new_filename


def update_statistics():
    if not selected_folder:
        return

    counts = {
        "Images": 0,
        "Documents": 0,
        "Videos": 0,
        "Audio": 0,
        "Others": 0
    }

    try:
        for filename in os.listdir(selected_folder):
            file_path = os.path.join(selected_folder, filename)
            if os.path.isfile(file_path):
                counts[get_category(filename)] += 1

    except OSError as error:
        messagebox.showerror("Folder Error", str(error))
        return

    stats_labels["Total"].config(text=str(sum(counts.values())))

    for category, count in counts.items():
        stats_labels[category].config(text=str(count))


def refresh_file_list():
    """Show files from the selected folder and its category subfolders."""
    global file_paths

    file_tree.delete(*file_tree.get_children())
    file_paths = {}
    clear_preview()

    if not selected_folder:
        return

    try:
        for current_root, directories, filenames in os.walk(selected_folder):
            # Avoid traversing hidden/system folders.
            directories[:] = [
                directory for directory in directories
                if not directory.startswith(".")
            ]

            for filename in sorted(filenames, key=str.lower):
                full_path = os.path.join(current_root, filename)

                if not os.path.isfile(full_path):
                    continue

                relative_path = os.path.relpath(full_path, selected_folder)
                category = get_category(filename)

                # Apply live filename/path search.
                search_text = search_var.get().strip().lower() if search_var else ""
                if search_text and search_text not in relative_path.lower():
                    continue

                # Apply category filter.
                selected_category = (
                    category_filter_var.get() if category_filter_var else "All"
                )
                if selected_category != "All" and category != selected_category:
                    continue

                try:
                    size = os.path.getsize(full_path)
                    size_text = format_file_size(size)
                except OSError:
                    size_text = "Unknown"

                item_id = file_tree.insert(
                    "",
                    "end",
                    values=(relative_path, category, size_text)
                )
                file_paths[item_id] = full_path

        if results_label.winfo_exists():
            results_label.config(text=f"{len(file_paths)} file(s) found")

    except OSError as error:
        messagebox.showerror("File List Error", str(error))


def format_file_size(size):
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    if size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    return f"{size / (1024 * 1024 * 1024):.2f} GB"


def clear_preview():
    global image_preview_photo
    image_preview_photo = None
    image_preview_label.config(image="", text="")
    image_preview_label.pack_forget()
    preview_text_frame.pack(fill="both", expand=True)
    preview_text.config(state="normal")
    preview_text.delete("1.0", "end")
    preview_text.insert("1.0", "Select a file from the list to preview its details.")
    preview_text.config(state="disabled")
    preview_info.config(text="No file selected")


def show_file_preview(event=None):
    global image_preview_photo
    selected_items = file_tree.selection()

    if not selected_items:
        clear_preview()
        return

    item_id = selected_items[0]
    path = file_paths.get(item_id)

    if not path or not os.path.isfile(path):
        clear_preview()
        return

    filename = os.path.basename(path)
    extension = os.path.splitext(filename)[1].lower()

    try:
        size = os.path.getsize(path)
        modified = os.path.getmtime(path)
        modified_text = __import__("datetime").datetime.fromtimestamp(
            modified
        ).strftime("%d-%m-%Y %I:%M %p")

        info = (
            f"Name: {filename}     "
            f"Type: {extension.upper() or 'No extension'}     "
            f"Size: {format_file_size(size)}     "
            f"Modified: {modified_text}"
        )
        preview_info.config(text=info)

        preview_text.config(state="normal")
        preview_text.delete("1.0", "end")

        # Display a scaled image inside the preview panel.
        image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        if extension in image_extensions:
            preview_text_frame.pack_forget()
            image_preview_label.pack(fill="both", expand=True, pady=5)

            if not PIL_AVAILABLE:
                image_preview_label.config(
                    image="",
                    text="Image preview needs Pillow.\n\n"
                         "Install it in PowerShell with:\n"
                         "python -m pip install Pillow",
                    fg=ORANGE
                )
            else:
                try:
                    with Image.open(path) as source_image:
                        image_copy = source_image.copy()
                    image_copy.thumbnail((420, 300))
                    image_preview_photo = ImageTk.PhotoImage(image_copy)
                    image_preview_label.config(
                        image=image_preview_photo,
                        text="",
                        fg=TEXT
                    )
                except Exception as error:
                    image_preview_label.config(
                        image="",
                        text=f"Could not display this image:\n{error}",
                        fg=ORANGE
                    )

        else:
            image_preview_label.config(image="", text="")
            image_preview_label.pack_forget()
            preview_text_frame.pack(fill="both", expand=True)

        if extension in image_extensions:
            pass
        elif extension in TEXT_PREVIEW_EXTENSIONS:
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as file:
                    content = file.read(20000)

                preview_text.insert("1.0", content or "(This file is empty.)")

                if size > 20000:
                    preview_text.insert(
                        "end",
                        "\n\n--- Preview limited to the first 20,000 characters ---"
                    )

            except OSError as error:
                preview_text.insert("1.0", f"Could not read this file:\n{error}")

        elif extension not in image_extensions:
            category = get_category(filename)
            preview_text.insert(
                "1.0",
                f"{category} file\n\n"
                "A text preview is not available for this file format.\n"
                "Click 'OPEN SELECTED FILE' to open it with the default "
                "application on your machine."
            )

        preview_text.config(state="disabled")

    except OSError as error:
        preview_info.config(text="Preview unavailable")
        preview_text.config(state="normal")
        preview_text.delete("1.0", "end")
        preview_text.insert("1.0", f"Could not preview this file:\n{error}")
        preview_text.config(state="disabled")


def open_selected_file(event=None):
    selected_items = file_tree.selection()

    if not selected_items:
        messagebox.showwarning("No File Selected", "Please select a file first.")
        return

    path = file_paths.get(selected_items[0])

    if not path or not os.path.isfile(path):
        messagebox.showerror("File Missing", "The selected file no longer exists.")
        refresh_file_list()
        return

    try:
        # os.startfile opens a file using its default Windows application.
        if hasattr(os, "startfile"):
            os.startfile(path)
        else:
            messagebox.showinfo(
                "Open File",
                "Automatic opening is configured for Windows. "
                "Please open this file from your file manager."
            )
    except OSError as error:
        messagebox.showerror("Open Error", str(error))


def select_folder():
    global selected_folder

    folder = filedialog.askdirectory(title="Select a folder to organize")

    if not folder:
        return

    selected_folder = folder
    folder_label.config(text=folder, fg=TEXT)
    status_label.config(text="Folder selected successfully!", fg=GREEN)

    update_statistics()
    refresh_file_list()


def organize_files():
    if not selected_folder:
        messagebox.showwarning("No Folder", "Please select a folder first!")
        return

    try:
        filenames = [
            name for name in os.listdir(selected_folder)
            if os.path.isfile(os.path.join(selected_folder, name))
        ]
    except OSError as error:
        messagebox.showerror("Folder Error", str(error))
        return

    total_files = len(filenames)

    if total_files == 0:
        messagebox.showinfo("Information", "There are no files to organize.")
        return

    if not messagebox.askyesno(
        "Confirm Organization",
        f"Organize {total_files} files in this folder?"
    ):
        return

    moved_count = 0
    failed_count = 0

    progress_bar["maximum"] = total_files
    progress_bar["value"] = 0
    count_label.config(text=f"0 / {total_files} files")

    organize_button.config(state="disabled")
    select_button.config(state="disabled")
    undo_button.config(state="disabled")
    open_file_button.config(state="disabled")
    status_label.config(text="Organizing files...", fg=ACCENT)

    try:
        for index, filename in enumerate(filenames, start=1):
            source_path = os.path.join(selected_folder, filename)
            category = get_category(filename)
            destination_folder = os.path.join(selected_folder, category)

            try:
                os.makedirs(destination_folder, exist_ok=True)

                unique_name = get_unique_filename(destination_folder, filename)
                destination_path = os.path.join(destination_folder, unique_name)

                shutil.move(source_path, destination_path)
                undo_history.append((source_path, destination_path))
                moved_count += 1

            except OSError as error:
                print(f"Could not move {filename}: {error}")
                failed_count += 1

            progress_bar["value"] = index
            count_label.config(text=f"{index} / {total_files} files")
            root.update_idletasks()

    finally:
        organize_button.config(state="normal")
        select_button.config(state="normal")
        undo_button.config(state="normal" if undo_history else "disabled")
        open_file_button.config(state="normal")

    update_statistics()
    refresh_file_list()

    if failed_count:
        status_label.config(
            text="Organization finished with some errors.",
            fg=ORANGE
        )
    else:
        status_label.config(text="Organization completed successfully!", fg=GREEN)

    messagebox.showinfo(
        "Organization Completed",
        f"Files organized: {moved_count}\n"
        f"Failed: {failed_count}\n\n"
        "Use 'UNDO ORGANIZATION' to restore successfully moved files."
    )


def undo_organization():
    if not undo_history:
        messagebox.showinfo("Undo", "There is no organization history to undo.")
        return

    if not messagebox.askyesno(
        "Confirm Undo",
        f"Restore {len(undo_history)} file(s) to their original locations?"
    ):
        return

    restored = 0
    failed = 0
    remaining_history = []

    undo_button.config(state="disabled")
    organize_button.config(state="disabled")
    select_button.config(state="disabled")
    open_file_button.config(state="disabled")
    status_label.config(text="Restoring files...", fg=ACCENT)

    for original_path, current_path in reversed(undo_history):
        try:
            if not os.path.exists(current_path) or os.path.exists(original_path):
                remaining_history.append((original_path, current_path))
                failed += 1
                continue

            os.makedirs(os.path.dirname(original_path), exist_ok=True)
            shutil.move(current_path, original_path)
            restored += 1

        except OSError as error:
            print(f"Could not restore {current_path}: {error}")
            remaining_history.append((original_path, current_path))
            failed += 1

        root.update_idletasks()

    undo_history.clear()
    undo_history.extend(reversed(remaining_history))

    organize_button.config(state="normal")
    select_button.config(state="normal")
    undo_button.config(state="normal" if undo_history else "disabled")
    open_file_button.config(state="normal")

    update_statistics()
    refresh_file_list()

    if failed:
        status_label.config(
            text="Undo finished with some files not restored.",
            fg=ORANGE
        )
    else:
        status_label.config(text="All files restored successfully!", fg=GREEN)

    messagebox.showinfo(
        "Undo Completed",
        f"Files restored: {restored}\n"
        f"Could not restore: {failed}"
    )


def create_stat_card(parent, title, color, row, column):
    card = tk.Frame(parent, bg=CARD, padx=13, pady=9)
    card.grid(row=row, column=column, padx=7, pady=7, sticky="nsew")

    tk.Label(
        card,
        text=title,
        font=("Arial", 10, "bold"),
        bg=CARD,
        fg=MUTED
    ).pack(anchor="w")

    number_label = tk.Label(
        card,
        text="0",
        font=("Arial", 21, "bold"),
        bg=CARD,
        fg=color
    )
    number_label.pack(anchor="w", pady=3)

    stats_labels[title] = number_label


# -------------------------------------------------
# Main window
# -------------------------------------------------

root = tk.Tk()
root.title("FileFlow - Smart File Organizer")
root.geometry("1100x900")
root.minsize(950, 780)
root.configure(bg=BG)

# Header
tk.Label(
    root,
    text="FILEFLOW",
    font=("Arial", 25, "bold"),
    bg=BG,
    fg=TEXT
).pack(pady=(15, 2))

tk.Label(
    root,
    text="Your smart file management assistant",
    font=("Arial", 11),
    bg=BG,
    fg=MUTED
).pack(pady=(0, 8))

main_frame = tk.Frame(root, bg=BG, padx=25)
main_frame.pack(fill="both", expand=True)

# Folder selection
folder_card = tk.Frame(main_frame, bg=CARD, padx=18, pady=12)
folder_card.pack(fill="x", pady=8)

tk.Label(
    folder_card,
    text="SELECT YOUR FOLDER",
    font=("Arial", 12, "bold"),
    bg=CARD,
    fg=TEXT
).pack(anchor="w")

folder_label = tk.Label(
    folder_card,
    text="No folder selected",
    font=("Arial", 10),
    bg=CARD,
    fg=MUTED,
    wraplength=950,
    justify="left"
)
folder_label.pack(anchor="w", pady=6)

select_button = tk.Button(
    folder_card,
    text="Browse Folder",
    font=("Arial", 10, "bold"),
    bg=ACCENT,
    fg=TEXT,
    activebackground="#2563EB",
    activeforeground=TEXT,
    relief="flat",
    padx=18,
    pady=8,
    cursor="hand2",
    command=select_folder
)
select_button.pack(anchor="w")

# Dashboard
tk.Label(
    main_frame,
    text="DASHBOARD OVERVIEW",
    font=("Arial", 13, "bold"),
    bg=BG,
    fg=TEXT
).pack(anchor="w", pady=(8, 2))

stats_frame = tk.Frame(main_frame, bg=BG)
stats_frame.pack(fill="x")

create_stat_card(stats_frame, "Total", ACCENT, 0, 0)
create_stat_card(stats_frame, "Images", "#F472B6", 0, 1)
create_stat_card(stats_frame, "Documents", "#FBBF24", 0, 2)
create_stat_card(stats_frame, "Videos", "#A78BFA", 1, 0)
create_stat_card(stats_frame, "Audio", "#34D399", 1, 1)
create_stat_card(stats_frame, "Others", MUTED, 1, 2)

for column in range(3):
    stats_frame.grid_columnconfigure(column, weight=1)

# File browser and preview
browser_card = tk.Frame(main_frame, bg=CARD, padx=12, pady=10)
browser_card.pack(fill="both", expand=True, pady=8)

tk.Label(
    browser_card,
    text="FILE BROWSER & PREVIEW",
    font=("Arial", 12, "bold"),
    bg=CARD,
    fg=TEXT
).pack(anchor="w", pady=(0, 8))

# Search and category filters
filter_bar = tk.Frame(browser_card, bg=CARD)
filter_bar.pack(fill="x", pady=(0, 8))

search_var = tk.StringVar()
category_filter_var = tk.StringVar(value="All")

tk.Label(
    filter_bar,
    text="Search:",
    font=("Arial", 9, "bold"),
    bg=CARD,
    fg=MUTED
).pack(side="left", padx=(0, 6))

search_entry = tk.Entry(
    filter_bar,
    textvariable=search_var,
    font=("Arial", 10),
    bg="#111827",
    fg=TEXT,
    insertbackground=TEXT,
    relief="flat",
    width=28
)
search_entry.pack(side="left", ipady=6, padx=(0, 12))
search_entry.bind("<KeyRelease>", refresh_file_list)

tk.Label(
    filter_bar,
    text="Category:",
    font=("Arial", 9, "bold"),
    bg=CARD,
    fg=MUTED
).pack(side="left", padx=(0, 6))

category_combo = ttk.Combobox(
    filter_bar,
    textvariable=category_filter_var,
    values=["All", "Images", "Documents", "Videos", "Audio", "Others"],
    state="readonly",
    width=13
)
category_combo.pack(side="left", ipady=3)
category_combo.bind("<<ComboboxSelected>>", refresh_file_list)

refresh_button = tk.Button(
    filter_bar,
    text="REFRESH",
    font=("Arial", 8, "bold"),
    bg=ACCENT,
    fg=TEXT,
    activebackground="#2563EB",
    activeforeground=TEXT,
    relief="flat",
    padx=10,
    pady=6,
    cursor="hand2",
    command=refresh_file_list
)
refresh_button.pack(side="right")

results_label = tk.Label(
    filter_bar,
    text="0 file(s) found",
    font=("Arial", 8),
    bg=CARD,
    fg=MUTED
)
results_label.pack(side="right", padx=10)

browser_body = tk.Frame(browser_card, bg=CARD)
browser_body.pack(fill="both", expand=True)

# Left: file list
list_frame = tk.Frame(browser_body, bg=CARD)
list_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

file_tree = ttk.Treeview(
    list_frame,
    columns=("name", "category", "size"),
    show="headings",
    height=8
)
file_tree.heading("name", text="File")
file_tree.heading("category", text="Category")
file_tree.heading("size", text="Size")
file_tree.column("name", width=330, minwidth=180)
file_tree.column("category", width=100, minwidth=80, anchor="center")
file_tree.column("size", width=85, minwidth=70, anchor="center")

tree_scroll = ttk.Scrollbar(
    list_frame,
    orient="vertical",
    command=file_tree.yview
)
file_tree.configure(yscrollcommand=tree_scroll.set)

file_tree.pack(side="left", fill="both", expand=True)
tree_scroll.pack(side="right", fill="y")
file_tree.bind("<<TreeviewSelect>>", show_file_preview)
file_tree.bind("<Double-1>", open_selected_file)

# Right: preview details and content
preview_frame = tk.Frame(browser_body, bg=BG, padx=10, pady=8)
preview_frame.pack(side="right", fill="both", expand=True)

tk.Label(
    preview_frame,
    text="PREVIEW",
    font=("Arial", 11, "bold"),
    bg=BG,
    fg=TEXT
).pack(anchor="w")

preview_info = tk.Label(
    preview_frame,
    text="No file selected",
    font=("Arial", 8),
    bg=BG,
    fg=MUTED,
    justify="left",
    wraplength=430
)
preview_info.pack(anchor="w", pady=5)

image_preview_label = tk.Label(
    preview_frame,
    text="",
    bg="#111827",
    fg=TEXT,
    font=("Arial", 10),
    justify="center",
    wraplength=400
)

preview_text_frame = tk.Frame(preview_frame, bg=BG)
preview_text_frame.pack(fill="both", expand=True)

preview_scroll = ttk.Scrollbar(preview_text_frame, orient="vertical")
preview_text = tk.Text(
    preview_text_frame,
    height=8,
    wrap="word",
    font=("Consolas", 9),
    bg="#111827",
    fg=TEXT,
    insertbackground=TEXT,
    relief="flat",
    padx=8,
    pady=8,
    yscrollcommand=preview_scroll.set
)
preview_scroll.config(command=preview_text.yview)
preview_text.pack(side="left", fill="both", expand=True)
preview_scroll.pack(side="right", fill="y")
preview_text.insert("1.0", "Select a file from the list to preview its details.")
preview_text.config(state="disabled")

open_file_button = tk.Button(
    preview_frame,
    text="OPEN SELECTED FILE",
    font=("Arial", 9, "bold"),
    bg=ACCENT,
    fg=TEXT,
    activebackground="#2563EB",
    activeforeground=TEXT,
    relief="flat",
    padx=12,
    pady=8,
    cursor="hand2",
    command=open_selected_file
)
open_file_button.pack(anchor="w", pady=(8, 0))

# Main actions
organize_button = tk.Button(
    main_frame,
    text="ORGANIZE FILES",
    font=("Arial", 13, "bold"),
    bg=GREEN,
    fg="#0F172A",
    activebackground="#16A34A",
    activeforeground="#0F172A",
    relief="flat",
    padx=18,
    pady=11,
    cursor="hand2",
    command=organize_files
)
organize_button.pack(fill="x", pady=(8, 4))

undo_button = tk.Button(
    main_frame,
    text="UNDO ORGANIZATION",
    font=("Arial", 11, "bold"),
    bg=ORANGE,
    fg="#0F172A",
    activebackground="#D97706",
    activeforeground="#0F172A",
    relief="flat",
    padx=18,
    pady=9,
    cursor="hand2",
    state="disabled",
    command=undo_organization
)
undo_button.pack(fill="x", pady=4)

# Progress
tk.Label(
    main_frame,
    text="ORGANIZATION PROGRESS",
    font=("Arial", 10, "bold"),
    bg=BG,
    fg=TEXT
).pack(anchor="w", pady=(7, 0))

progress_bar = ttk.Progressbar(
    main_frame,
    orient="horizontal",
    mode="determinate"
)
progress_bar.pack(fill="x", pady=5)

count_label = tk.Label(
    main_frame,
    text="0 / 0 files",
    font=("Arial", 9),
    bg=BG,
    fg=MUTED
)
count_label.pack(anchor="e")

status_label = tk.Label(
    main_frame,
    text="Welcome to FileFlow!",
    font=("Arial", 10),
    bg=BG,
    fg=GREEN
)
status_label.pack(pady=5)

tk.Label(
    root,
    text="FileFlow | Smart File Management System",
    font=("Arial", 9),
    bg=BG,
    fg=MUTED
).pack(pady=7)

print("FileFlow starting...")
root.mainloop()
print("task finished.")
