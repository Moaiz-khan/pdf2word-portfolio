from PySide6.QtWidgets import QMainWindow, QFileDialog, QListWidgetItem, QMessageBox
from PySide6.QtCore import Qt
from app.ui.main_view import MainView
from app.ui.styles import MAIN_STYLE
from app.workers.conversion_worker import ConversionWorker
import os
import sys
import subprocess

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF2Word - Fast PDF to Word Converter")
        self.setMinimumSize(700, 600)
        self.setStyleSheet(MAIN_STYLE)

        self.view = MainView()
        self.setCentralWidget(self.view)

        self.files = []  # List of file paths
        self.output_folder = None
        self.worker = None

        self.setup_connections()

    def setup_connections(self):
        self.view.drop_zone.files_dropped.connect(self.add_files)
        self.view.change_out_btn.clicked.connect(self.change_output_folder)
        self.view.convert_btn.clicked.connect(self.start_conversion)
        self.view.cancel_btn.clicked.connect(self.cancel_conversion)
        self.view.open_out_btn.clicked.connect(self.open_output_folder)
        self.view.settings_btn.clicked.connect(self.open_settings)

    def add_files(self, new_files):
        for f in new_files:
            if f not in self.files:
                self.files.append(f)
                item = QListWidgetItem(f"○ {os.path.basename(f)} (Ready)")
                item.setData(Qt.UserRole, f)
                self.view.file_list.addItem(item)

        self.update_convert_button()

    def update_convert_button(self):
        count = len(self.files)
        if count == 0:
            self.view.convert_btn.setText("Convert All")
            self.view.convert_btn.setEnabled(False)
        else:
            self.view.convert_btn.setText(f"Convert {count} PDFs")
            self.view.convert_btn.setEnabled(True)

    def change_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_folder = folder
            self.view.out_path_edit.setText(folder)

    def open_settings(self):
        # We can implement a small settings dialog later
        QMessageBox.information(self, "Settings", "Settings are automatically optimized for best layout preservation.\n\nOCR will be used automatically for scanned PDFs if Tesseract is installed.")

    def start_conversion(self):
        if not self.files:
            return

        self.view.convert_btn.setVisible(False)
        self.view.settings_btn.setEnabled(False)
        self.view.drop_zone.setEnabled(False)
        self.view.change_out_btn.setEnabled(False)
        self.view.cancel_btn.setVisible(True)
        self.view.cancel_btn.setEnabled(True)
        self.view.open_out_btn.setVisible(False)
        self.view.progress_container.setVisible(True)
        self.view.progress_bar.setValue(0)

        # Start worker
        self.worker = ConversionWorker(self.files, self.output_folder)
        self.worker.progress.connect(self.update_progress)
        self.worker.file_status.connect(self.update_file_status)
        self.worker.finished.connect(self.conversion_finished)

        self.worker.start()

    def update_progress(self, current, total, text):
        self.view.status_label.setText(text)
        if total > 0:
            val = int((current / total) * 100)
            self.view.progress_bar.setValue(val)

    def update_file_status(self, file_path, status, symbol):
        # Find item
        for i in range(self.view.file_list.count()):
            item = self.view.file_list.item(i)
            if item.data(Qt.UserRole) == file_path:
                basename = os.path.basename(file_path)
                item.setText(f"{symbol} {basename} ({status})")
                break

    def cancel_conversion(self):
        if self.worker:
            self.worker.cancel()
            self.view.cancel_btn.setEnabled(False)
            self.view.status_label.setText("Cancelling... Please wait.")

    def conversion_finished(self, success_count, fail_count):
        self.view.cancel_btn.setVisible(False)
        self.view.convert_btn.setVisible(True)
        self.view.convert_btn.setEnabled(False) # Require re-adding to convert again, or we can just keep them

        self.view.settings_btn.setEnabled(True)
        self.view.drop_zone.setEnabled(True)
        self.view.change_out_btn.setEnabled(True)
        self.view.open_out_btn.setVisible(True)

        self.view.status_label.setText(f"Completed: {success_count} success, {fail_count} failed/skipped.")

        QMessageBox.information(self, "Conversion Complete",
                              f"Conversion finished.\n\nSuccessfully converted: {success_count}\nFailed or Cancelled: {fail_count}")

    def open_output_folder(self):
        # Open the output folder (or the folder of the first file if default)
        folder = self.output_folder
        if not folder and self.files:
            folder = os.path.dirname(self.files[0])

        if folder and os.path.exists(folder):
            if os.name == 'nt':
                os.startfile(folder)
            else:
                subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', folder])
