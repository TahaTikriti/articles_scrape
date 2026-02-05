import os
import sys
import subprocess

try:
    import pypandoc
except ImportError:
    print("pypandoc not found. Installing...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pypandoc"])
    import pypandoc

def check_pandoc_installed():
    try:
        pypandoc.get_pandoc_version()
        return True
    except OSError:
        print("Pandoc not found. Installing pandoc...")
        pypandoc.download_pandoc()
        try:
            pypandoc.get_pandoc_version()
            return True
        except OSError:
            return False

ARTICLES_DIR = "sarah_abbas_articles"
OUTPUT_DIR = "sarah_abbas_articles_docx"

if not check_pandoc_installed():
    print("Pandoc could not be installed automatically. Please install it manually from https://pandoc.org/installing.html")
    sys.exit(1)

def convert_md_to_docx(md_path, docx_path):
    # Ensure output directory exists
    os.makedirs(os.path.dirname(docx_path), exist_ok=True)
    try:
        pypandoc.convert_file(md_path, 'docx', outputfile=docx_path, extra_args=[
            '--extract-media', os.path.dirname(docx_path)
        ])
        print(f"Converted: {md_path} -> {docx_path}")
    except Exception as e:
        print(f"Failed to convert {md_path}: {e}")

def main():
    for root, dirs, files in os.walk(ARTICLES_DIR):
        for file in files:
            if file.endswith('.md'):
                md_path = os.path.join(root, file)
                # Mirror the folder structure in OUTPUT_DIR
                rel_path = os.path.relpath(md_path, ARTICLES_DIR)
                docx_path = os.path.join(OUTPUT_DIR, os.path.splitext(rel_path)[0] + '.docx')
                convert_md_to_docx(md_path, docx_path)

if __name__ == "__main__":
    main()
