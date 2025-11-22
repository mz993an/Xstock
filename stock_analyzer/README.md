# 股票数据分析系统

一个用于读取通达信数据文件、分析股票数据并结合AI技术进行智能分析的工具。

## 功能特点

- **数据导入**：支持从通达信导出的.blk和.day文件导入数据
- **数据存储**：使用高效的Parquet格式存储数据，便于分析
- **技术分析**：支持多种技术指标计算，包括MA、MACD、KDJ、RSI、布林带等
- **AI分析**：集成DeepSeek模型，提供智能分析和对话功能
- **现代界面**：使用PyQt5构建友好的用户界面

## 安装说明

### 系统要求

- Python 3.7+
- PyQt5
- pandas
- pyarrow
- numpy
- requests

### 安装依赖

```bash
pip install PyQt5 pandas pyarrow numpy requests
```

## 使用指南

### 启动程序

```bash
python main.py
```

### 数据导入

1. 切换到"数据导入"选项卡
2. 选择文件类型（板块文件或日线文件）
3. 浏览并选择文件
4. 点击"开始导入"按钮

也可以使用批量导入功能，导入整个目录下的日线文件。

### 数据分析

1. 切换到"数据分析"选项卡
2. 选择股票代码、日期范围和技术指标
3. 点击"查询"按钮
4. 可以查看数据表格，并可选择导出到CSV或Excel

### AI分析

1. 切换到"AI分析"选项卡
2. 选择股票代码、日期范围和分析天数
3. 选择需要的技术指标
4. 点击"开始分析"按钮
5. 查看分析结果，并可以在对话框中与AI助手进行互动

## 注意事项

- 第一次使用时需要先导入股票数据
- AI分析功能需要配置DeepSeek API或本地部署DeepSeek服务
- 默认使用本地缓存减少重复分析请求

## DeepSeek配置

在`ai/deepseek_analyzer.py`文件中配置DeepSeek API：

```python
# DeepSeek API参数
DEEPSEEK_API_URL = "http://127.0.0.1:8000/v1/chat/completions"  # 修改为实际API地址
DEEPSEEK_API_KEY = ""  # 如有需要，填入API密钥
```

## 目录结构

- `core/` - 核心数据处理模块
  - `tdx_reader.py` - 通达信数据读取
  - `data_storage.py` - 数据存储管理
  - `indicators.py` - 技术指标计算
- `ui/` - 用户界面模块
  - `main_window.py` - 主窗口
  - `data_import_panel.py` - 数据导入面板
  - `data_analysis_panel.py` - 数据分析面板
  - `ai_analysis_panel.py` - AI分析面板
- `ai/` - AI分析模块
  - `deepseek_analyzer.py` - DeepSeek集成
- `data/` - 数据存储目录
  - `stocks/` - 股票数据
  - `meta/` - 元数据
  - `cache/` - 缓存

## 许可协议

本项目采用MIT许可协议。
