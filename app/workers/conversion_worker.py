from PySide6.QtCore import QThread, Signal
import os
import traceback
from app.conversion.manager import ConversionManager

class ConversionWorker(QThread):
    progress = Signal(int, int, str)  # current, total, text
    file_status = Signal(str, str, str)  # file_path, status, symbol (✓, ⟳, ○, ✕)
    finished = Signal(int, int)  # success_count, fail_count

    def __init__(self, files, output_folder):
        super().__init__()
        self.files = files
        self.output_folder = output_folder
        self.is_cancelled = False

    def cancel(self):
        self.is_cancelled = True

    def run(self):
        total = len(self.files)
        success = 0
        failed = 0

        for i, file_path in enumerate(self.files):
            if self.is_cancelled:
                self.file_status.emit(file_path, "Cancelled", "✕")
                failed += 1
                continue

            basename = os.path.basename(file_path)
            self.progress.emit(i, total, f"Converting {i+1} of {total}: {basename}")
            self.file_status.emit(file_path, "Converting...", "⟳")

            try:
                manager = ConversionManager(file_path, self.output_folder)
                # Check for cancellation periodically within the manager if possible
                success_flag = manager.convert(lambda: self.is_cancelled)

                if self.is_cancelled:
                    self.file_status.emit(file_path, "Cancelled", "✕")
                    failed += 1
                elif success_flag:
                    self.file_status.emit(file_path, "Completed", "✓")
                    success += 1
                else:
                    self.file_status.emit(file_path, "Failed", "✕")
                    failed += 1

            except Exception as e:
                print(f"Error converting {file_path}: {e}")
                traceback.print_exc()
                self.file_status.emit(file_path, "Failed", "✕")
                failed += 1

        self.progress.emit(total, total, "Finished")
        self.finished.emit(success, failed)
