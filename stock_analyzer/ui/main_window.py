"""
主窗口模块
用于创建应用程序的主窗口和界面
"""
import os
import sys
import threading
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QVBoxLayout, QHBoxLayout, 
                            QWidget, QPushButton, QLabel, QStatusBar, QMessageBox, 
                            QFileDialog, QSplitter, QAction, QMenu, QToolBar)
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QThread
from PyQt5.QtGui import QIcon, QFont

# 导入子界面
from .data_import_panel import DataImportPanel
from .data_analysis_panel import DataAnalysisPanel
from .ai_analysis_panel import AIAnalysisPanel
from .date_analysis_panel import DateAnalysisPanel


class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        
        # 设置窗口
        self.setWindowTitle("股票数据分析系统")
        self.setMinimumSize(1200, 800)
        
        # 设置图标（如果有）
        # self.setWindowIcon(QIcon("icons/app.png"))
        
        # 创建中央控件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # 创建布局
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # 创建选项卡控件
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(False)  # 禁用关闭按钮
        self.tabs.setMovable(False)      # 禁止拖动选项卡
        
        # 创建面板但不直接添加（稍后添加）
        self.data_import_panel = DataImportPanel(self)
        self.data_analysis_panel = DataAnalysisPanel(self)
        self.date_analysis_panel = DateAnalysisPanel(self)
        self.ai_analysis_panel = AIAnalysisPanel(self)
        
        # 添加选项卡
        self.tabs.addTab(self.data_import_panel, "数据管理")
        self.tabs.addTab(self.data_analysis_panel, "按股票分析")
        self.tabs.addTab(self.date_analysis_panel, "按日期分析")
        self.tabs.addTab(self.ai_analysis_panel, "AI分析")
        
        # 连接信号
        self.data_import_panel.status_signal.connect(self.update_status)
        self.data_analysis_panel.status_signal.connect(self.update_status)
        self.date_analysis_panel.status_signal.connect(self.update_status)
        self.ai_analysis_panel.status_signal.connect(self.update_status)
        
        # 添加选项卡到主布局
        self.main_layout.addWidget(self.tabs)
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("就绪")
        
        # 创建菜单和工具栏
        self.setup_menus()
        self.setup_toolbar()
        
        # 显示窗口
        self.show()
    
    def setup_menus(self):
        """设置菜单"""
        # 创建菜单栏
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        # 数据管理
        import_action = QAction("数据管理", self)
        import_action.setStatusTip("数据导入和管理")
        import_action.triggered.connect(self.on_import_data)
        file_menu.addAction(import_action)
        
        # 导出数据
        export_action = QAction("导出数据", self)
        export_action.setStatusTip("导出股票数据")
        export_action.triggered.connect(self.on_export_data)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction("退出", self)
        exit_action.setStatusTip("退出应用程序")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        # 重置布局
        reset_layout_action = QAction("重置布局", self)
        reset_layout_action.setStatusTip("重置界面布局")
        reset_layout_action.triggered.connect(self.reset_layout)
        view_menu.addAction(reset_layout_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具")
        
        # 按股票分析
        stock_analysis_action = QAction("按股票分析", self)
        stock_analysis_action.setStatusTip("打开按股票分析工具")
        stock_analysis_action.triggered.connect(self.open_stock_analysis)
        tools_menu.addAction(stock_analysis_action)
        
        # 按日期分析
        date_analysis_action = QAction("按日期分析", self)
        date_analysis_action.setStatusTip("打开按日期分析工具")
        date_analysis_action.triggered.connect(self.open_date_analysis)
        tools_menu.addAction(date_analysis_action)
        
        # AI助手
        ai_assistant_action = QAction("AI助手", self)
        ai_assistant_action.setStatusTip("打开AI助手")
        ai_assistant_action.triggered.connect(self.open_ai_assistant)
        tools_menu.addAction(ai_assistant_action)
        
        # API设置
        api_settings_action = QAction("API设置", self)
        api_settings_action.setStatusTip("配置DeepSeek API密钥")
        api_settings_action.triggered.connect(self.open_api_settings)
        tools_menu.addAction(api_settings_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        # 关于
        about_action = QAction("关于", self)
        about_action.setStatusTip("关于本程序")
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def setup_toolbar(self):
        """设置工具栏"""
        # 工具栏
        self.toolbar = QToolBar("主工具栏")
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(16, 16))
        self.addToolBar(self.toolbar)
        
        # 添加工具栏按钮
        # 数据管理
        import_action = QAction("数据管理", self)
        import_action.setStatusTip("数据导入和管理")
        import_action.triggered.connect(self.on_import_data)
        self.toolbar.addAction(import_action)
        
        # 按股票分析
        stock_analyze_action = QAction("按股票分析", self)
        stock_analyze_action.setStatusTip("按股票代码分析")
        stock_analyze_action.triggered.connect(self.on_analyze_data)
        self.toolbar.addAction(stock_analyze_action)
        
        # 按日期分析
        date_analyze_action = QAction("按日期分析", self)
        date_analyze_action.setStatusTip("按日期分析股票")
        date_analyze_action.triggered.connect(self.on_date_analyze)
        self.toolbar.addAction(date_analyze_action)
        
        # AI分析
        ai_analyze_action = QAction("AI分析", self)
        ai_analyze_action.setStatusTip("使用AI分析股票")
        ai_analyze_action.triggered.connect(self.on_ai_analyze)
        self.toolbar.addAction(ai_analyze_action)
    
    def on_import_data(self):
        """数据管理菜单动作"""
        # 切换到数据管理选项卡
        self.tabs.setCurrentIndex(0)  # 数据管理选项卡
        
        # 如果想直接切换到单文件导入选项卡，可以设置内层选项卡
        self.data_import_panel.tab_widget.setCurrentIndex(0)
    
    def on_export_data(self):
        """导出数据菜单动作"""
        # 获取当前选项卡
        current_tab = self.tabs.currentWidget()
        
        # 根据当前选项卡调用相应的导出方法
        if hasattr(current_tab, 'on_export_data'):
            current_tab.on_export_data()
        else:
            QMessageBox.information(self, "导出数据", "当前页面不支持导出操作")
    
    def on_analyze_data(self):
        """按股票分析菜单动作"""
        # 切换到按股票分析选项卡
        self.tabs.setCurrentIndex(1)  # 按股票分析选项卡
    
    def on_date_analyze(self):
        """按日期分析菜单动作"""
        # 切换到按日期分析选项卡
        self.tabs.setCurrentIndex(2)  # 按日期分析选项卡
    
    def on_ai_analyze(self):
        """AI分析菜单动作"""
        # 切换到AI分析选项卡
        self.tabs.setCurrentIndex(3)  # AI分析选项卡
    
    def reset_layout(self):
        """重置界面布局"""
        # 重置各个面板的布局
        self.data_import_panel.reset_layout()
        self.data_analysis_panel.reset_layout()
        self.date_analysis_panel.reset_layout()
        self.ai_analysis_panel.reset_layout()
        
        QMessageBox.information(self, "布局重置", "界面布局已重置")
    
    def open_stock_analysis(self):
        """打开按股票分析工具"""
        # 切换到按股票分析选项卡
        self.tabs.setCurrentIndex(1)  # 按股票分析选项卡
    
    def open_date_analysis(self):
        """打开按日期分析工具"""
        # 切换到按日期分析选项卡
        self.tabs.setCurrentIndex(2)  # 按日期分析选项卡
    
    def open_ai_assistant(self):
        """打开AI助手"""
        # 切换到AI分析选项卡
        self.tabs.setCurrentIndex(3)  # AI分析选项卡
        
    def open_api_settings(self):
        """打开API设置对话框"""
        # 调用AI分析面板的API设置对话框
        self.ai_analysis_panel.show_api_settings()
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于", 
                         "股票数据分析系统 V0.1.0\n\n"
                         "本程序用于读取通达信数据文件，进行股票数据分析\n"
                         "并结合AI技术提供智能分析服务\n\n"
                         "Copyright © 2023")
    
    def update_status(self, message):
        """更新状态栏"""
        self.statusBar.showMessage(message)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    sys.exit(app.exec_())
