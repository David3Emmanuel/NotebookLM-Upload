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
    
    try:
        # Create the notebook via the CLI tool and capture the output
        result = subprocess.run(["notebooklm", "create", notebook_name], 
                              check=True, capture_output=True, text=True)
        # Extract notebook ID from output
        # Format: "Created notebook: <ID> - <Name>"
        output = result.stdout.strip()
        print(f"Notebook created: {output}")
        
        # Parse notebook ID - it's between "Created notebook: " and " - "
        notebook_id = None
        if "Created notebook:" in output:
            parts = output.split("Created notebook:")[1].strip()
            notebook_id = parts.split(" - ")[0].strip()
        
        if notebook_id:
            # Set the notebook context
            subprocess.run(["notebooklm", "use", notebook_id], check=True)
            print(f"Set active notebook to: {notebook_id}")
    except subprocess.CalledProcessError as e:
        print(f"Failed to create the notebook. Make sure your session is authenticated.")
        print(f"Error: {e}")
        return

    # 2. Recursively upload contents
    # NotebookLM primarily supports PDFs, TXT, and MD for local file uploads.
    supported_extensions = {".pdf", ".txt", ".md"} 
    
    print(f"Scanning '{folder_path}' recursively for supported files...")
    
    upload_count = 0
    for root, _, files in os.walk(folder):
        for file in files:
            file_path = Path(root) / file
            
            if file_path.suffix.lower() in supported_extensions:
                print(f"Uploading: {file_path.name}...")
                try:
                    subprocess.run(["notebooklm", "source", "add", str(file_path)], check=True)
                    upload_count += 1
                except subprocess.CalledProcessError:
                    print(f"Failed to upload: {file_path.name}")

    print(f"\nUpload complete! Successfully added {upload_count} files to '{notebook_name}'.")

if __name__ == "__main__":
    # Replace with your actual folder path
    target_directory = input("Enter the path of the folder to upload to NotebookLM: ")
    upload_folder_to_notebooklm(target_directory)