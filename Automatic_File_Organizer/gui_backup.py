import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox


selected_folder = ""


# Handle duplicate filenames
def get_unique_filename(destination, filename):
    name, extension = os.path.splitext(filename)

    new_filename = filename
    counter = 1

    while os.path.exists(os.path.join(destination, new_filename)):
        new_filename = f"{name}_{counter}{extension}"
        counter += 1

    return new_filename


# Select folder
def select_folder():
    global selected_folder

    folder = filedialog.askdirectory()

    if folder:
        selected_folder = folder
        folder_label.config(text=folder)


# Organize files
def organize_files():

    if not selected_folder:
        messagebox.showwarning(
            "Warning",
            "Please select a folder first!"
        )
        return

    file_types = {
        "Images": [".jpg", ".jpeg", ".png", ".gif"],
        "Documents": [".pdf", ".docx", ".txt"],
        "Videos": [".mp4", ".mkv", ".avi"],
        "Audio": [".mp3", ".wav"]
    }

    moved_count = 0

    try:
        files = os.listdir(selected_folder)

        for file in files:

            file_path = os.path.join(selected_folder, file)

            if os.path.isfile(file_path):

                extension = os.path.splitext(file)[1].lower()

                destination_folder = "Others"

                for folder, extensions in file_types.items():
                    if extension in extensions:
                        destination_folder = folder
                        break

                destination = os.path.join(
                    selected_folder,
                    destination_folder
                )

                os.makedirs(destination, exist_ok=True)

                unique_name = get_unique_filename(
                    destination,
                    file
                )

                try:
                    shutil.move(
                        file_path,
                        os.path.join(destination, unique_name)
                    )

                    moved_count += 1

                except (PermissionError, OSError) as error:
                    print(f"Could not move {file}: {error}")

        messagebox.showinfo(
            "Completed",
            f"File organization completed!\n\n"
            f"Files organized: {moved_count}"
        )

    except OSError as error:
        messagebox.showerror("Error", str(error))


# Main window
root = tk.Tk()

root.title("Automatic File Organizer")
root.geometry("500x300")

title = tk.Label(
    root,
    text="Automatic File Organizer",
    font=("Arial", 18, "bold")
)
title.pack(pady=20)

select_button = tk.Button(
    root,
    text="Select Folder",
    command=select_folder
)
select_button.pack(pady=10)

folder_label = tk.Label(
    root,
    text="No folder selected",
    wraplength=450
)
folder_label.pack(pady=10)

organize_button = tk.Button(
    root,
    text="Organize Files",
    command=organize_files
)
organize_button.pack(pady=20)

root.mainloop()