import os
import subprocess
from pathlib import Path

def upload_folder_to_notebooklm(folder_path: str):
    folder = Path(folder_path)
    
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