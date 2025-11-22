"""
聊天输入对话框
用于提供更大的输入区域
"""
import os
import sys
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                           QPushButton, QTextEdit, QDialogButtonBox)
from PyQt5.QtCore import Qt, pyqtSignal

class ChatInputDialog(QDialog):
    """聊天输入对话框"""
    
    input_submitted = pyqtSignal(str)  # 参数: 输入的文本
    
    def __init__(self, parent=None, placeholder="请输入您的分析请求...", title="输入详细问题"):
        super().__init__(parent)
        
        # 设置窗口
        self.setWindowTitle(title)
        self.resize(600, 400)
        
        # 创建UI
        self.init_ui()
        
        # 设置占位文本
        self.text_edit.setPlaceholderText(placeholder)
    
    def init_ui(self):
        """初始化UI"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 文本编辑框
        self.text_edit = QTextEdit()
        self.text_edit.setMinimumHeight(300)
        main_layout.addWidget(self.text_edit)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)
    
    def get_text(self):
        """获取输入的文本"""
        return self.text_edit.toPlainText().strip()
    
    def accept(self):
        """确认按钮点击事件"""
        text = self.get_text()
        if text:
            self.input_submitted.emit(text)
            super().accept()
        
    def set_text(self, text):
        """设置文本"""
        self.text_edit.setPlainText(text)


if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    dialog = ChatInputDialog()
    if dialog.exec_() == QDialog.Accepted:
        print(f"输入: {dialog.get_text()}")
