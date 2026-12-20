from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QListWidget, QProgressBar,
    QGroupBox, QLineEdit, QListWidgetItem, QFrame
)
from PySide6.QtCore import Qt, Signal
import os

class DropZone(QFrame):
    files_dropped = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        self.label = QLabel("Drop PDF files here\nor click Browse")
        self.label.setObjectName("DropZoneLabel")
        self.label.setAlignment(Qt.AlignCenter)

        self.browse_btn = QPushButton("Browse PDFs")
        self.browse_btn.setCursor(Qt.PointingHandCursor)
        self.browse_btn.clicked.connect(self.browse_files)

        layout.addWidget(self.label)
        layout.addWidget(self.browse_btn)
        self.setLayout(layout)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        pdf_files = [f for f in files if f.lower().endswith('.pdf')]
        if pdf_files:
            self.files_dropped.emit(pdf_files)

    def browse_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select PDF Files", "", "PDF Files (*.pdf)"
        )
        if files:
            self.files_dropped.emit(files)

class MainView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QLabel("PDF → WORD")
        header.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2937;")
        header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header)

        # Drop Zone
        self.drop_zone = DropZone()
        main_layout.addWidget(self.drop_zone)

        # File List
        files_group = QGroupBox("Files")
        files_layout = QVBoxLayout()
        self.file_list = QListWidget()
        files_layout.addWidget(self.file_list)
        files_group.setLayout(files_layout)
        main_layout.addWidget(files_group)

        # Output Section
        out_group = QGroupBox("Output Folder")
        out_layout = QHBoxLayout()
        self.out_path_edit = QLineEdit("Same folder as PDF")
        self.out_path_edit.setReadOnly(True)
        self.out_path_edit.setStyleSheet("background-color: #F9FAFB; border: 1px solid #D1D5DB; padding: 6px; border-radius: 4px;")

        self.change_out_btn = QPushButton("Change")

        out_layout.addWidget(self.out_path_edit)
        out_layout.addWidget(self.change_out_btn)
        out_group.setLayout(out_layout)
        main_layout.addWidget(out_group)

        # Progress Section (Hidden by default)
        self.progress_container = QWidget()
        progress_layout = QVBoxLayout()
        progress_layout.setContentsMargins(0, 0, 0, 0)

        self.status_label = QLabel("Status: Ready")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)

        progress_layout.addWidget(self.status_label)
        progress_layout.addWidget(self.progress_bar)
        self.progress_container.setLayout(progress_layout)
        self.progress_container.setVisible(False)
        main_layout.addWidget(self.progress_container)

        # Buttons
        btn_layout = QHBoxLayout()

        self.settings_btn = QPushButton("Settings")
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.setVisible(False)

        self.convert_btn = QPushButton("Convert All")
        self.convert_btn.setObjectName("PrimaryButton")
        self.convert_btn.setCursor(Qt.PointingHandCursor)

        self.open_out_btn = QPushButton("Open Output Folder")
        self.open_out_btn.setVisible(False)

        btn_layout.addWidget(self.settings_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.open_out_btn)
        btn_layout.addWidget(self.convert_btn)

        main_layout.addLayout(btn_layout)
        self.setLayout(main_layout)
