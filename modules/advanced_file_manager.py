"""
Module 4: Advanced File Management (Safe, Non-Destructive)
"""
import os
import shutil

class SafeFileManager:
    def copy_file(self, src: str, dest: str):
        if os.path.exists(dest):
            return f"File {dest} exists. User permission required to overwrite."
        shutil.copy2(src, dest)
        return f"Copied {src} -> {dest}"

    def safe_move(self, src: str, dest: str):
        if os.path.exists(dest):
            return f"File {dest} exists. User permission required to move."
        shutil.move(src, dest)
        return f"Moved {src} -> {dest}"
