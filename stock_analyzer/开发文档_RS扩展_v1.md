# 股票数据分析系统 - 开发文档

## 1. 项目概述

股票数据分析系统是一个用于读取通达信数据文件、分析股票数据并结合AI技术进行智能分析的工具。本文档提供了系统架构、代码组织、主要功能模块及其实现细节的详细描述，旨在帮助开发人员快速理解系统并进行后续开发。

### 1.1 核心功能

- **数据导入**：支持从通达信导出的.blk和.day文件导入数据
- **数据存储**：使用高效的Parquet格式存储数据，便于分析
- **技术分析**：支持多种技术指标计算，包括MA、MACD、KDJ、RSI、布林带等
- **日期分析**：支持按日期查看所有股票的数据
- **AI分析**：集成DeepSeek模型，提供智能分析和对话功能
- **现代界面**：使用PyQt5构建友好的用户界面

### 1.2 软件架构

系统采用模块化设计，主要分为以下几个部分：

- **核心数据处理层**：负责读取通达信数据、存储管理、技术指标计算
- **AI分析层**：集成DeepSeek模型，提供智能分析功能
- **用户界面层**：基于PyQt5的图形用户界面，提供直观的操作体验
- **数据存储层**：基于Parquet格式的高效数据存储

## 2. 代码组织结构

```
stock_analyzer/
├── main.py                 # 主程序入口
├── README.md               # 说明文档
├── ai/                     # AI分析模块
│   ├── __init__.py
│   └── deepseek_analyzer.py  # DeepSeek集成实现
├── core/                   # 核心处理模块
│   ├── __init__.py
│   ├── data_storage.py     # 数据存储管理
│   ├── indicators.py       # 技术指标计算
│   └── tdx_reader.py       # 通达信数据读取
├── data/                   # 数据存储目录
│   ├── cache/              # 缓存数据
│   ├── meta/               # 元数据
│   └── stocks/             # 股票数据
└── ui/                     # 用户界面模块
    ├── __init__.py
    ├── main_window.py      # 主窗口
    ├── data_import_panel.py  # 数据导入面板
    ├── data_analysis_panel.py  # 数据分析面板
    ├── date_analysis_panel.py  # 日期分析面板
    └── ai_analysis_panel.py  # AI分析面板
```

## 3. 核心模块详解

### 3.1 通达信数据读取 (`core/tdx_reader.py`)

通达信数据读取模块负责解析通达信的.day和.blk文件。

**主要功能**：
- 读取通达信日线数据（.day）文件
- 读取通达信板块（.blk）文件
- 自动检测价格数据格式
- 计算股票涨跌幅

**关键方法**：
- `read_day_file(file_path, price_format="auto")`: 读取日线数据文件
- `read_blk_file(file_path)`: 读取板块文件
- `calculate_price_change(df)`: 计算股票涨跌幅
- `_detect_best_format(content)`: 自动检测最佳价格格式

**实现细节**：
- 日线文件每条记录32字节，包含日期、价格和成交数据
- 支持多种价格格式解析："float", "int1000", "int100"
- 自动检测机制会尝试多种格式并选择最合适的格式

### 3.2 数据存储管理 (`core/data_storage.py`)

数据存储管理模块负责将通达信数据转换为Parquet格式并管理数据。

**主要功能**：
- 导入.blk文件中的股票列表
- 导入.day文件中的股票数据
- 存储股票数据为Parquet格式
- 提供数据查询接口

**关键方法**：
- `import_from_blk(blk_file)`: 从板块文件导入股票列表
- `import_from_day(day_file, update_only=True)`: 从日线文件导入股票数据
- `batch_import(day_dir, stock_codes=None)`: 批量导入日线数据
- `get_stock_data(stock_code, start_date=None, end_date=None)`: 获取股票数据
- `get_stock_list()`: 获取股票列表
- `get_last_update(stock_code=None)`: 获取最后更新时间

**实现细节**：
- 使用Parquet格式高效存储股票数据
- 自动创建必要的目录结构
- 支持增量更新数据，避免重复导入
- 维护元数据，包括股票列表和最后更新时间

### 3.3 技术指标计算 (`core/indicators.py`)

技术指标计算模块负责计算常用的技术分析指标。

**主要功能**：
- 计算移动平均线 (MA)
- 计算指数移动平均线 (EMA)
- 计算MACD指标
- 计算KDJ指标
- 计算RSI指标
- 计算布林带
- 计算成交量移动平均线

**关键方法**：
- `calculate_ma(df, periods=[5, 10, 20, 30, 60, 120, 250])`: 计算移动平均线
- `calculate_ema(df, periods=[5, 10, 20, 30, 60])`: 计算指数移动平均线
- `calculate_macd(df, fast_period=12, slow_period=26, signal_period=9)`: 计算MACD
- `calculate_kdj(df, period=9, k_period=3, d_period=3)`: 计算KDJ
- `calculate_rsi(df, periods=[6, 12, 24])`: 计算RSI
- `calculate_bollinger_bands(df, period=20, std_dev=2.0)`: 计算布林带
- `calculate_volume_ma(df, periods=[5, 10, 20])`: 计算成交量MA
- `calculate_all_indicators(df)`: 计算所有技术指标

**实现细节**：
- 使用pandas和numpy进行高效的数据处理
- 支持自定义参数，如周期、标准差等
- 处理边界情况和数据缺失情况

### 3.4 AI分析模块 (`ai/deepseek_analyzer.py`)

AI分析模块负责与DeepSeek模型集成进行股票分析。

**主要功能**：
- 基于股票数据和技术指标进行AI分析
- 提供交互式对话功能
- 支持本地缓存，减少重复分析

**关键方法**：
- `analyze_stock(stock_code, data, indicators, days, force_refresh=False)`: 分析股票数据
- `continue_analysis(session_id, user_query)`: 继续对话分析
- `_prepare_prompt(stock_code, data, indicators)`: 准备分析提示
- `_call_deepseek_api(prompt)`: 调用DeepSeek API

**实现细节**：
- 支持本地或云端DeepSeek API
- 使用缓存机制减少API调用次数
- 维护对话会话状态
- 提供回退机制，当API不可用时使用模拟响应

## 4. 用户界面模块

### 4.1 主窗口 (`ui/main_window.py`)

主窗口模块负责创建应用程序的主界面，包含多个功能选项卡。

**主要功能**：
- 创建主应用窗口和选项卡界面
- 提供菜单和工具栏
- 管理各个功能面板

**关键方法**：
- `setup_tabs()`: 设置选项卡
- `setup_menus()`: 设置菜单
- `setup_toolbar()`: 设置工具栏

**实现细节**：
- 使用QTabWidget管理多个功能面板
- 实现菜单和工具栏操作的处理方法
- 连接各面板的信号以更新状态栏

### 4.2 数据导入面板 (`ui/data_import_panel.py`)

数据导入面板负责实现通达信数据的导入功能。

**主要功能**：
- 支持.blk和.day文件的导入
- 支持批量导入日线文件
- 提供导入进度显示
- 管理已导入的股票

**关键类**：
- `ImportWorker`: 导入数据的工作线程
- `DataImportPanel`: 数据导入面板

**实现细节**：
- 使用多线程处理数据导入，避免界面卡顿
- 提供详细的导入日志和进度反馈
- 支持取消导入操作

### 4.3 数据分析面板 (`ui/data_analysis_panel.py`)

数据分析面板负责按股票代码分析和显示数据。

**主要功能**：
- 查询指定股票的历史数据
- 计算并显示技术指标
- 支持数据排序和筛选
- 导出数据到CSV或Excel

**关键类**：
- `AnalysisWorker`: 分析数据的工作线程
- `DataAnalysisPanel`: 数据分析面板

**实现细节**：
- 使用多线程进行数据分析和计算
- 提供可定制的查询参数，如日期范围、技术指标等
- 支持表格数据的导出功能

### 4.4 日期分析面板 (`ui/date_analysis_panel.py`)

日期分析面板负责按日期查看所有股票的数据。

**主要功能**：
- 查询指定日期的所有股票数据
- 支持按不同字段排序
- 显示数据表格
- 导出数据

**关键类**：
- `DateAnalysisWorker`: 日期分析工作线程
- `DateAnalysisPanel`: 日期分析面板

**实现细节**：
- 同时处理多只股票的数据
- 提供进度反馈，处理大量数据时保持响应性
- 支持表格交互，如点击表头进行排序

### 4.5 AI分析面板 (`ui/ai_analysis_panel.py`)

AI分析面板负责与DeepSeek模型集成进行智能分析。

**主要功能**：
- 选择股票进行AI分析
- 显示分析结果
- 提供交互式对话功能

**关键类**：
- `AnalysisThread`: AI分析线程
- `ChatThread`: 对话线程
- `AIAnalysisPanel`: AI分析面板

**实现细节**：
- 使用多线程进行AI分析，避免界面卡顿
- 维护对话历史，支持连续对话
- 提供用户友好的交互界面

## 5. 数据流和处理流程

### 5.1 数据导入流程

1. 用户选择.blk或.day文件，或指定批量导入目录
2. 系统读取文件内容，解析数据结构
3. 将数据转换为标准格式并计算派生字段（如涨跌幅）
4. 将数据保存为Parquet格式
5. 更新元数据，如股票列表和最后更新时间

### 5.2 数据分析流程

1. 用户选择股票代码、日期范围和技术指标
2. 系统从存储中读取匹配的数据
3. 计算所选的技术指标
4. 根据用户选择进行排序和过滤
5. 将结果显示在表格中

### 5.3 AI分析流程

1. 用户选择股票代码、日期范围和技术指标
2. 系统读取股票数据并计算技术指标
3. 系统构建提示信息，包含股票数据和指标信息
4. 调用DeepSeek API进行分析
5. 显示分析结果并允许用户进行后续提问

## 6. 代码规范和最佳实践

### 6.1 代码组织

- 遵循模块化设计原则，每个模块负责特定功能
- 使用类封装相关功能和数据
- 适当使用继承和组合关系

### 6.2 异常处理

- 所有外部操作（如文件IO、网络请求）使用try-except包装
- 提供有意义的错误信息给用户
- 日志记录关键操作和错误

### 6.3 多线程处理

- 使用QThread进行耗时操作，避免阻塞UI线程
- 使用信号机制与UI线程通信
- 提供取消机制

### 6.4 资源管理

- 适时关闭文件和网络连接
- 清理不再使用的临时资源
- 使用缓存减少重复计算和API调用

## 7. 依赖库和环境要求

### 7.1 核心依赖

- Python 3.7+
- PyQt5: UI框架
- pandas: 数据处理
- numpy: 数值计算
- pyarrow: Parquet文件处理
- requests: HTTP请求

### 7.2 可选依赖

- openpyxl: Excel文件导出 (.xlsx)
- xlwt: Excel 97-2003文件导出 (.xls)

### 7.3 环境配置

建议使用虚拟环境安装依赖：

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install PyQt5 pandas numpy pyarrow requests openpyxl xlwt
```

## 8. 已知问题和解决方案

### 8.1 DeepSeek API连接问题

**问题**：DeepSeek API连接失败，无法获取分析结果

**解决方案**：
- 检查API URL和API Key是否正确配置
- 尝试使用本地模拟模式进行测试
- 检查网络连接和防火墙设置

### 8.2 数据导入路径问题

**问题**：在不同目录下运行程序时数据路径错误

**解决方案**：
- 已修复为使用绝对路径方式找到data目录
- 如需自定义数据目录，可修改`main.py`中的相关路径设置

### 8.3 Excel导出依赖问题

**问题**：缺少Excel导出库导致导出失败

**解决方案**：
- 已添加Excel库检查，在缺少库时提供明确提示
- 如需Excel导出功能，请安装相关库：`pip install openpyxl xlwt`

## 9. 后续开发计划

### 9.1 优先改进事项

1. **数据可视化增强**
   - 添加K线图、技术指标图表
   - 实现更丰富的图表交互功能

2. **AI分析能力扩展**
   - 支持更多AI模型，如GPT等
   - 增加自定义分析模板
   - 实现批量AI分析功能

3. **数据源扩展**
   - 支持更多数据源，如网络API、其他格式数据文件
   - 实时数据更新功能

### 9.2 中期开发计划

1. **策略回测功能**
   - 实现交易策略定义和回测
   - 提供回测结果评估和优化

2. **多币种支持**
   - 扩展到港股、美股、数字货币等
   - 提供多币种数据对比分析

3. **用户体验优化**
   - 提供自定义主题和布局
   - 添加更多快捷操作和向导

### 9.3 长期规划

1. **策略社区**
   - 实现策略分享和订阅
   - 构建用户社区

2. **算法优化**
   - 优化大数据处理性能
   - 实现更高级的分析算法

3. **云同步**
   - 支持数据和设置的云端同步
   - 多设备数据共享

## 10. 开发贡献指南

### 10.1 开发环境设置

1. 克隆代码库
2. 创建并激活虚拟环境
3. 安装所有依赖库
4. 运行主程序进行测试

### 10.2 代码提交规范

1. 使用有意义的提交信息
2. 遵循现有的代码风格和组织结构
3. 为新功能编写单元测试
4. 更新相关文档

### 10.3 测试指南

1. 在提交前测试所有修改的功能
2. 在不同操作系统上进行测试
3. 测试边界情况和异常处理

## 11. 技术文档和资源

### 11.1 相关技术文档

- [PyQt5官方文档](https://www.riverbankcomputing.com/static/Docs/PyQt5/)
- [pandas官方文档](https://pandas.pydata.org/docs/)
- [通达信数据格式说明](http://www.tdx.com.cn/products/helpfile/tdxw/tdxw.html)

### 11.2 学习资源

- [Python GUI编程](https://doc.qt.io/qtforpython/)
- [量化交易入门](https://www.quantstart.com/articles/)
- [技术分析指标详解](https://www.investopedia.com/technical-analysis-4689657)

---

本文档由Claude AI助手生成，为股票数据分析系统提供开发指南。最后更新：2025年3月20日


## 8. 相对强弱（RS）与金叉功能扩展

### 8.1 RS 指标定义
RS(t) = P_stock(t) / P_index(t)，其中指数固定为沪深300（代码“300”）。

### 8.2 新增数据字段
- rs
- ma5, ma20
- gc_5_20（MA5 上穿 MA20）
- dc_5_20（MA5 下穿 MA20）

### 8.3 MA 计算规范
- 简单移动平均 SMA
- MA5 = rs 的最近 5 日均值（min_periods=1）
- MA20 = rs 的最近 20 日均值

### 8.4 金叉判定逻辑
- 金叉：MA5[t] > MA20[t] 且 MA5[t-1] <= MA20[t-1]
- 死叉：MA5[t] < MA20[t] 且 MA5[t-1] >= MA20[t-1]

### 8.5 按股票分析界面扩展
新增：
- 表格增加一列【金叉】，显示当日是否金叉
- 右侧空白区域新增趋势线图（RS、MA5、MA20）
- 导出支持将趋势图写入 Excel

### 8.6 按日期分析界面扩展
表格增加一列“金叉”，显示该日是否发生金叉。

### 8.7 数据导入联动
当日新增数据导入后：
1. 自动更新所有板块的 RS、MA 与金叉序列
2. UI 自动刷新

### 8.8 模块新增接口
```
calculate_rs()
calculate_ma_series()
detect_cross_fast_over_slow()
get_rs_detail()
get_signal_summary()
```

