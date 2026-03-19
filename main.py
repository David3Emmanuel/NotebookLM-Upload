import os
import subprocess
import time
from pathlib import Path


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds between retries


def run_command(args: list[str]) -> subprocess.CompletedProcess | None:
    """Run a CLI command, returning the result or None on failure."""
    try:
        return subprocess.run(args, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError:
        return None


def get_existing_notebooks() -> dict[str, str]:
    """Return a dict of {notebook_name: notebook_id} from `notebooklm list`."""
    result = run_command(["notebooklm", "list"])
    if not result:
        return {}
    notebooks = {}
    for line in result.stdout.splitlines():
        if " - " in line:
            parts = line.strip().split(" - ", 1)
            if len(parts) == 2:
                notebooks[parts[1].strip()] = parts[0].strip()
    return notebooks


def get_existing_sources(notebook_id: str) -> set[str]:
    """Return a set of source filenames already in the notebook."""
    result = run_command(["notebooklm", "source", "list", "--notebook", notebook_id])
    if not result:
        return set()
    return {Path(line.strip()).name.lower() for line in result.stdout.splitlines() if line.strip()}


def upload_with_retry(file_path: Path, retries: int = MAX_RETRIES) -> bool:
    """Try to upload a single file, retrying on failure. Returns True on success."""
    for attempt in range(1, retries + 1):
        if run_command(["notebooklm", "source", "add", str(file_path)]) is not None:
            return True
        if attempt < retries:
            print(f"  Attempt {attempt} failed. Retrying in {RETRY_DELAY}s...")
            time.sleep(RETRY_DELAY)
    return False

def upload_folder_to_notebooklm(folder_path: str):
    folder_path = folder_path.strip()
    if not folder_path:
        print("Error: Folder path cannot be empty.")
        return
    
    folder = Path(folder_path).resolve()
    
    if not folder.is_dir():
        print(f"Error: The path '{folder_path}' is not a valid directory.")
        return

    # 1. Set the notebook title to the source folder name
    notebook_name = folder.name
    print(f"Creating new NotebookLM notebook: '{notebook_name}'...")
    
    # Create the notebook via the CLI tool
    result = run_command(["notebooklm", "create", notebook_name])
    if not result:
        print(f"Failed to create the notebook. Make sure your session is authenticated.")
        return
    
    # Extract and validate notebook ID from output
    # Format: "Created notebook: <ID> - <Name>"
    output = result.stdout.strip()
    print(f"Notebook created: {output}")
    
    notebook_id = None
    if "Created notebook:" in output:
        try:
            parts = output.split("Created notebook:")[1].strip()
            if " - " in parts:
                notebook_id = parts.split(" - ")[0].strip()
        except (IndexError, AttributeError):
            pass
    
    if not notebook_id:
        print(f"Error: Could not parse notebook ID from output: {output}")
        return
    
    # Set the notebook context
    if run_command(["notebooklm", "use", notebook_id]) is None:
        print(f"Warning: Failed to set active notebook to {notebook_id}, continuing anyway...")
    else:
        print(f"Set active notebook to: {notebook_id}")

    # 2. Recursively upload contents
    print(f"Scanning '{folder_path}' recursively for supported files...")
    
    upload_count = 0
    failed_count = 0
    for root, _, files in os.walk(folder):
        for file in files:
            file_path = Path(root) / file
            
            if file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                print(f"Uploading: {file_path.name}...")
                if upload_with_retry(file_path):
                    upload_count += 1
                else:
                    print(f"Failed to upload: {file_path.name} (after {MAX_RETRIES} retries)")
                    failed_count += 1

    if failed_count > 0:
        print(f"\nUpload complete with errors! Successfully added {upload_count} files, {failed_count} failed.")
    else:
        print(f"\nUpload complete! Successfully added {upload_count} files to '{notebook_name}'.")

if __name__ == "__main__":
    # Replace with your actual folder path
    target_directory = input("Enter the path of the folder to upload to NotebookLM: ").strip()
    if not target_directory:
        print("Error: Please provide a valid folder path.")
    else:
        upload_folder_to_notebooklm(target_directory)