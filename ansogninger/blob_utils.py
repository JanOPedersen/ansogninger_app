import io
import zipfile
import os


def zip_files(paths):
    """
    Takes a list of file paths and returns a ZIP archive as bytes.
    """
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for path in paths:
            arcname = os.path.basename(path)
            zipf.write(path, arcname=arcname)

    return zip_buffer.getvalue()


def unzip_blob(blob_bytes, output_folder):
    """
    Extracts a ZIP archive (stored as bytes) into the given folder.
    """
    zip_buffer = io.BytesIO(blob_bytes)

    with zipfile.ZipFile(zip_buffer, "r") as zipf:
        zipf.extractall(output_folder)
