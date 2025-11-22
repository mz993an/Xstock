#!/usr/bin/env python
"""
股票数据分析系统主程序
用于启动应用程序
"""
import os
import sys
import pkg_resources
import importlib

# 检查PyQt5安装
try:
    from PyQt5.QtWidgets import QApplication, QMessageBox
    from PyQt5.QtGui import QIcon
except ImportError:
    print("错误: 缺少PyQt5库，请安装: pip install PyQt5")
    sys.exit(1)

# 在导入主窗口前检查必要依赖库
required_packages = {
    'pandas': 'pandas',
    'numpy': 'numpy',
    'pyarrow': 'pyarrow',
    'requests': 'requests'
}

# 收集缺少的库
missing_packages = []
for pkg_name, import_name in required_packages.items():
    try:
        importlib.import_module(import_name)
    except ImportError:
        missing_packages.append(pkg_name)

# 如果有缺失的库，但仍然继续尝试导入主窗口
from ui.main_window import MainWindow


def create_directories():
    """创建必要的目录"""
    # 数据目录
    os.makedirs("data", exist_ok=True)
    os.makedirs("data/stocks", exist_ok=True)
    os.makedirs("data/meta", exist_ok=True)
    os.makedirs("data/cache", exist_ok=True)


def main():
    """主函数"""
    # 创建必要的目录
    create_directories()
    
    # 创建应用
    app = QApplication(sys.argv)
    
    # 设置应用名称
    app.setApplicationName("股票数据分析系统")
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行应用
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
