import os

def write_files_to_disk(files, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    for f in files:
        path = os.path.join(output_dir, f.filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as out:
            out.write(f.content)
        print(f"Wrote {path}")