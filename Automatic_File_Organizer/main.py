import os
import shutil

def get_unique_filename(destination, filename):
    name, extension = os.path.splitext(filename)

    new_filename = filename
    counter = 1

    while os.path.exists(os.path.join(destination, new_filename)):
        new_filename = f"{name}_{counter}{extension}"
        counter += 1

    return new_filename


# Source folder
source_folder = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "test_files"
)

# File categories
file_types = {
    "Images": [".jpg", ".jpeg", ".png", ".gif"],
    "Documents": [".pdf", ".docx", ".txt"],
    "Videos": [".mp4", ".mkv", ".avi"],
    "Audio": [".mp3", ".wav"]
}

# Read all files
files = os.listdir(source_folder)

for file in files:

    file_path = os.path.join(source_folder, file)

    if os.path.isfile(file_path):

        extension = os.path.splitext(file)[1].lower()

        destination_folder = "Others"

        for folder, extensions in file_types.items():
            if extension in extensions:
                destination_folder = folder
                break

        destination = os.path.join(
            source_folder,
            destination_folder
        )

        os.makedirs(destination, exist_ok=True)

        # Generate unique filename
        unique_name = get_unique_filename(
            destination,
            file
        )

        try:
            shutil.move(
                file_path,
                os.path.join(destination, unique_name)
            )

            print(f"{file} moved to {destination_folder}")

        except PermissionError:
            print(f"Permission denied: {file}")

        except OSError as error:
            print(f"Error moving {file}: {error}")

print("File organization completed!")