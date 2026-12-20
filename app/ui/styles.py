MAIN_STYLE = """
QMainWindow {
    background-color: #F3F4F6;
}
QWidget {
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #1F2937;
}

/* Drop Zone */
#DropZone {
    background-color: #FFFFFF;
    border: 2px dashed #9CA3AF;
    border-radius: 8px;
    padding: 30px;
}
#DropZone:hover {
    border-color: #3B82F6;
    background-color: #EFF6FF;
}
#DropZoneLabel {
    font-size: 16px;
    color: #4B5563;
}

/* Buttons */
QPushButton {
    background-color: #F3F4F6;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #E5E7EB;
}
QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: white;
    border: none;
    font-weight: 600;
    font-size: 14px;
    padding: 12px 24px;
}
QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}
QPushButton#PrimaryButton:disabled {
    background-color: #93C5FD;
}
QPushButton#DangerButton {
    background-color: #DC2626;
    color: white;
    border: none;
}
QPushButton#DangerButton:hover {
    background-color: #B91C1C;
}

/* File List */
QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 6px;
    padding: 4px;
}
QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #F3F4F6;
}
QListWidget::item:selected {
    background-color: #EFF6FF;
    color: #1F2937;
}

/* Group Boxes / Frames */
QGroupBox {
    font-weight: 600;
    border: 1px solid #E5E7EB;
    border-radius: 6px;
    margin-top: 10px;
    background-color: #FFFFFF;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    left: 10px;
    color: #4B5563;
}

/* Progress Bar */
QProgressBar {
    border: 1px solid #E5E7EB;
    border-radius: 4px;
    text-align: center;
    background-color: #F3F4F6;
}
QProgressBar::chunk {
    background-color: #3B82F6;
    width: 1px;
}
"""
