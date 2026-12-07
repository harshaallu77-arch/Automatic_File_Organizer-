import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# -------------------------------------------------
# FileFlow - Smart File Organizer
# -------------------------------------------------

selected_folder = ""
undo_history = []

# Colors
BG = "#0F172A"
CARD = "#1E293B"
ACCENT = "#3B82F6"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
GREEN = "#22C55E"
ORANGE = "#F59E0B"
RED = "#EF4444"

# File categories
FILE_TYPES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg"],
    "Documents": [".pdf", ".docx", ".txt", ".doc", ".xlsx", ".xls",
                  ".pptx", ".ppt", ".csv"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"]
}

stats_labels = {}


def get_category(filename):
    """Return the category for a filename."""
    extension = os.path.splitext(filename)[1].lower()

    for category, extensions in FILE_TYPES.items():
        if extension in extensions:
            return category

    return "Others"


def get_unique_filename(destination, filename):
    """Avoid overwriting a file with the same name."""
    name, extension = os.path.splitext(filename)
    new_filename = filename
    counter = 1

    while os.path.exists(os.path.join(destination, new_filename)):
        new_filename = f"{name}_{counter}{extension}"
        counter += 1

    return new_filename


def update_statistics():
    """Count files that are directly inside the selected folder."""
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

            # Count files only, not subfolders.
            if os.path.isfile(file_path):
                counts[get_category(filename)] += 1

    except OSError as error:
        messagebox.showerror("Folder Error", str(error))
        return

    stats_labels["Total"].config(text=str(sum(counts.values())))

    for category, count in counts.items():
        stats_labels[category].config(text=str(count))


def select_folder():
    """Ask the user to choose a folder."""
    global selected_folder

    folder = filedialog.askdirectory(title="Select a folder to organize")

    if not folder:
        return

    selected_folder = folder
    folder_label.config(text=folder, fg=TEXT)
    status_label.config(text="Folder selected successfully!", fg=GREEN)

    # A new folder selection does not erase the previous undo history.
    update_statistics()


def organize_files():
    """Move files into category folders and record successful moves."""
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
    status_label.config(text="Organizing files...", fg=ACCENT)

    try:
        for index, filename in enumerate(filenames, start=1):
            source_path = os.path.join(selected_folder, filename)
            category = get_category(filename)
            destination_folder = os.path.join(selected_folder, category)

            try:
                os.makedirs(destination_folder, exist_ok=True)

                unique_name = get_unique_filename(
                    destination_folder,
                    filename
                )
                destination_path = os.path.join(
                    destination_folder,
                    unique_name
                )

                shutil.move(source_path, destination_path)

                # Record only moves that actually succeeded.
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

    update_statistics()

    if failed_count:
        status_label.config(text="Organization finished with some errors.", fg=ORANGE)
    else:
        status_label.config(text="Organization completed successfully!", fg=GREEN)

    messagebox.showinfo(
        "Organization Completed",
        f"Files organized: {moved_count}\n"
        f"Failed: {failed_count}\n\n"
        "Use 'UNDO ORGANIZATION' to restore successfully moved files."
    )


def undo_organization():
    """Restore files moved during the most recent organization run(s)."""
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
    status_label.config(text="Restoring files...", fg=ACCENT)

    # Reverse order is safer when undoing multiple moves.
    for original_path, current_path in reversed(undo_history):
        try:
            if not os.path.exists(current_path):
                # Keep the record so the user can investigate or retry.
                remaining_history.append((original_path, current_path))
                failed += 1
                continue

            if os.path.exists(original_path):
                # Never overwrite an existing original file.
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

    # Keep only entries that could not be restored.
    undo_history.clear()
    undo_history.extend(reversed(remaining_history))

    organize_button.config(state="normal")
    select_button.config(state="normal")
    undo_button.config(state="normal" if undo_history else "disabled")

    update_statistics()

    if failed:
        status_label.config(text="Undo finished with some files not restored.", fg=ORANGE)
    else:
        status_label.config(text="All files restored successfully!", fg=GREEN)

    messagebox.showinfo(
        "Undo Completed",
        f"Files restored: {restored}\n"
        f"Could not restore: {failed}"
    )


def create_stat_card(parent, title, color, row, column):
    """Create one dashboard statistic card."""
    card = tk.Frame(parent, bg=CARD, padx=15, pady=12)
    card.grid(row=row, column=column, padx=8, pady=8, sticky="nsew")

    title_label = tk.Label(
        card,
        text=title,
        font=("Arial", 11, "bold"),
        bg=CARD,
        fg=MUTED
    )
    title_label.pack(anchor="w")

    number_label = tk.Label(
        card,
        text="0",
        font=("Arial", 24, "bold"),
        bg=CARD,
        fg=color
    )
    number_label.pack(anchor="w", pady=5)

    stats_labels[title] = number_label


# -------------------------------------------------
# Main application window
# -------------------------------------------------

root = tk.Tk()
root.title("FileFlow - Smart File Organizer")
root.geometry("800x790")
root.configure(bg=BG)
root.resizable(False, False)

# Header
title = tk.Label(
    root,
    text="FILEFLOW",
    font=("Arial", 25, "bold"),
    bg=BG,
    fg=TEXT
)
title.pack(pady=(22, 5))

subtitle = tk.Label(
    root,
    text="Your smart file management assistant",
    font=("Arial", 11),
    bg=BG,
    fg=MUTED
)
subtitle.pack(pady=5)

# Main content
main_frame = tk.Frame(root, bg=BG, padx=30)
main_frame.pack(fill="both", expand=True)

# Folder selection card
folder_card = tk.Frame(main_frame, bg=CARD, padx=20, pady=18)
folder_card.pack(fill="x", pady=16)

folder_title = tk.Label(
    folder_card,
    text="SELECT YOUR FOLDER",
    font=("Arial", 13, "bold"),
    bg=CARD,
    fg=TEXT
)
folder_title.pack(anchor="w", pady=5)

folder_label = tk.Label(
    folder_card,
    text="No folder selected",
    font=("Arial", 10),
    bg=CARD,
    fg=MUTED,
    wraplength=680,
    justify="left"
)
folder_label.pack(anchor="w", pady=10)

select_button = tk.Button(
    folder_card,
    text="Browse Folder",
    font=("Arial", 11, "bold"),
    bg=ACCENT,
    fg=TEXT,
    activebackground="#2563EB",
    activeforeground=TEXT,
    relief="flat",
    padx=20,
    pady=10,
    cursor="hand2",
    command=select_folder
)
select_button.pack(anchor="w", pady=5)

# Dashboard
dashboard_title = tk.Label(
    main_frame,
    text="DASHBOARD OVERVIEW",
    font=("Arial", 14, "bold"),
    bg=BG,
    fg=TEXT
)
dashboard_title.pack(anchor="w", pady=(8, 5))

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

# Organize button
organize_button = tk.Button(
    main_frame,
    text="ORGANIZE FILES",
    font=("Arial", 14, "bold"),
    bg=GREEN,
    fg="#0F172A",
    activebackground="#16A34A",
    activeforeground="#0F172A",
    relief="flat",
    padx=20,
    pady=14,
    cursor="hand2",
    command=organize_files
)
organize_button.pack(fill="x", pady=(20, 7))

# Undo button
undo_button = tk.Button(
    main_frame,
    text="UNDO ORGANIZATION",
    font=("Arial", 12, "bold"),
    bg=ORANGE,
    fg="#0F172A",
    activebackground="#D97706",
    activeforeground="#0F172A",
    relief="flat",
    padx=20,
    pady=12,
    cursor="hand2",
    state="disabled",
    command=undo_organization
)
undo_button.pack(fill="x", pady=7)

# Progress section
progress_title = tk.Label(
    main_frame,
    text="ORGANIZATION PROGRESS",
    font=("Arial", 11, "bold"),
    bg=BG,
    fg=TEXT
)
progress_title.pack(anchor="w", pady=(12, 0))

progress_bar = ttk.Progressbar(
    main_frame,
    orient="horizontal",
    mode="determinate",
    length=700
)
progress_bar.pack(fill="x", pady=10)

count_label = tk.Label(
    main_frame,
    text="0 / 0 files",
    font=("Arial", 10),
    bg=BG,
    fg=MUTED
)
count_label.pack(anchor="e")

# Status
status_label = tk.Label(
    main_frame,
    text="Welcome to FileFlow!",
    font=("Arial", 11),
    bg=BG,
    fg=GREEN
)
status_label.pack(pady=12)

# Footer
footer = tk.Label(
    root,
    text="FileFlow | Smart File Management System",
    font=("Arial", 9),
    bg=BG,
    fg=MUTED
)
footer.pack(pady=10)

print("FileFlow starting...")
root.mainloop()
