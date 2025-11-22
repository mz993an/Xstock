"""
API设置对话框
用于配置DeepSeek API密钥
"""
import os
import sys
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                           QPushButton, QLabel, QLineEdit, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ai.api_key_manager import APIKeyManager


class APISettingsDialog(QDialog):
    """API设置对话框"""
    
    api_updated = pyqtSignal(bool)  # 参数: 是否成功更新
    
    def __init__(self, parent=None, first_run=False):
        super().__init__(parent)
        
        # 初始化API密钥管理器
        data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        meta_dir = os.path.join(data_dir, "meta")
        self.key_manager = APIKeyManager(storage_dir=meta_dir)
        
        # 设置窗口
        self.setWindowTitle("DeepSeek API配置")
        self.resize(500, 200)
        
        # 标记是否是首次运行
        self.first_run = first_run
        
        # 创建UI
        self.init_ui()
        
        # 加载现有设置
        self.load_settings()
    
    def init_ui(self):
        """初始化UI"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 说明文本
        if self.first_run:
            intro_text = "欢迎使用AI股票分析系统！\n\n" + \
                         "要使用AI分析功能，您需要配置DeepSeek API。\n" + \
                         "请使用DeepSeek官方提供的API密钥和URL。\n\n" + \
                         "默认URL是: https://api.deepseek.com\n" + \
                         "(注意: 请保持URL格式与官方一致，不要添加额外的路径或参数)"
        else:
            intro_text = "配置DeepSeek API设置\n\n" + \
                         "请输入您从 DeepSeek 官网获取的API密钥和URL。\n" + \
                         "请保持URL格式与官方文档一致，通常为 https://api.deepseek.com"
        
        intro_label = QLabel(intro_text)
        intro_label.setWordWrap(True)
        main_layout.addWidget(intro_label)
        
        # 表单布局
        form_layout = QFormLayout()
        
        # API URL
        self.api_url_edit = QLineEdit()
        self.api_url_edit.setPlaceholderText("例如: https://api.deepseek.com")
        form_layout.addRow("API URL:", self.api_url_edit)
        
        # API密钥
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("您的DeepSeek API密钥")
        self.api_key_edit.setEchoMode(QLineEdit.Password)  # 密码模式
        form_layout.addRow("API密钥:", self.api_key_edit)
        
        main_layout.addLayout(form_layout)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 保存按钮
        self.save_button = QPushButton("保存")
        self.save_button.clicked.connect(self.on_save)
        
        # 取消按钮
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        
        # 如果是首次运行，取消按钮改为"稍后配置"
        if self.first_run:
            self.cancel_button.setText("稍后配置")
        
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.save_button)
        
        main_layout.addLayout(button_layout)
    
    def load_settings(self):
        """加载现有设置"""
        credentials = self.key_manager.get_api_credentials()
        
        self.api_url_edit.setText(credentials.get("api_url", ""))
        
        # API密钥不显示原值，但如果已配置则显示提示文本
        if credentials.get("api_key"):
            self.api_key_edit.setPlaceholderText("(已配置，留空表示不修改)")
    
    def on_save(self):
        """保存设置"""
        api_url = self.api_url_edit.text().strip()
        api_key = self.api_key_edit.text().strip()
        
        # 如果API URL为空，使用默认值
        if not api_url:
            api_url = "http://127.0.0.1:8000/v1/chat/completions"
        
        # 如果API密钥为空且不是首次配置，保留原值
        if not api_key and not self.first_run:
            credentials = self.key_manager.get_api_credentials()
            api_key = credentials.get("api_key", "")
        
        # 保存设置
        success = self.key_manager.save_api_key(api_key, api_url)
        
        if success:
            # 发送信号
            self.api_updated.emit(True)
            self.accept()
        else:
            QMessageBox.warning(self, "保存失败", "无法保存API设置，请检查文件权限")


if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    dialog = APISettingsDialog(first_run=True)
    dialog.exec_()
