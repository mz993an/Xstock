"""
通达信数据读取模块
用于读取通达信的.day和.blk文件
"""
import os
import struct
import datetime
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Union, Optional


class TDXDataReader:
    """通达信数据读取类"""
    
    def __init__(self):
        """初始化读取器"""
        pass
    
    def read_day_file(self, file_path: str, price_format: str = "auto") -> pd.DataFrame:
        """
        读取通达信日线数据文件
        
        参数:
            file_path: 日线文件路径
            price_format: 价格格式，可选值为 "auto", "float", "int1000", "int100"
        
        返回:
            包含股票日线数据的DataFrame
        """
        data_list = []
        
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            
            # 每条记录32字节
            record_size = 32
            record_count = len(content) // record_size
            
            # 自动检测价格格式
            if price_format == "auto":
                price_format = self._detect_best_format(content)
                print(f"自动检测的价格格式: {price_format}")
            
            # 根据文件名确定股票代码
            file_name = os.path.splitext(os.path.basename(file_path))[0]
            # 尝试从文件名中提取6位股票代码
            if len(file_name) >= 6:
                # 查找文件名中的数字部分作为股票代码
                digit_part = ''.join(c for c in file_name if c.isdigit())
                if len(digit_part) >= 6:
                    stock_code = digit_part[-6:]  # 取最后6位数字
                else:
                    stock_code = file_name
            else:
                stock_code = file_name
            
            # 设置价格转换函数
            price_converter = {
                "float": lambda data, offset: struct.unpack('<f', data[offset:offset+4])[0],
                "int1000": lambda data, offset: struct.unpack('<I', data[offset:offset+4])[0] / 1000.0,
                "int100": lambda data, offset: struct.unpack('<I', data[offset:offset+4])[0] / 100.0
            }
            
            converter = price_converter.get(price_format, price_converter["int1000"])
            
            for i in range(record_count):
                offset = i * record_size
                
                try:
                    # 读取日期
                    date_int = struct.unpack('<I', content[offset:offset+4])[0]
                    year = date_int // 10000
                    month = (date_int % 10000) // 100
                    day = date_int % 100
                    
                    # 检查日期有效性
                    if not (1990 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                        continue
                    
                    date_obj = datetime.date(year, month, day)
                    
                    # 读取价格和成交数据
                    open_price = converter(content, offset + 4)
                    high_price = converter(content, offset + 8)
                    low_price = converter(content, offset + 12)
                    close_price = converter(content, offset + 16)
                    amount = struct.unpack('<f', content[offset+20:offset+24])[0]
                    volume = struct.unpack('<I', content[offset+24:offset+28])[0]
                    
                    # 添加记录 - 将价格数据乘以10以匹配通达信软件显示
                    # 通达信数据实际存储时缩小了10倍，显示时恢复10倍
                    data_list.append({
                        "股票代码": stock_code,
                        "日期": date_obj,
                        "开盘价": round(open_price * 10, 2),  # 乘以10还原实际价格
                        "最高价": round(high_price * 10, 2),  # 乘以10还原实际价格
                        "最低价": round(low_price * 10, 2),   # 乘以10还原实际价格
                        "收盘价": round(close_price * 10, 2), # 乘以10还原实际价格
                        "成交额": round(amount, 2),
                        "成交量": volume
                    })
                    
                except Exception as e:
                    print(f"解析记录 {i+1} 时出错: {e}")
                    continue
            
            # 转换为DataFrame并按日期排序
            df = pd.DataFrame(data_list)
            
            if len(df) > 0:
                df = df.sort_values("日期")
                
                # 计算涨跌幅
                df = self.calculate_price_change(df)
            
            return df
            
        except Exception as e:
            print(f"读取日线文件时出错: {e}")
            return pd.DataFrame()
    
    def _detect_best_format(self, content: bytes) -> str:
        """
        自动检测最佳价格格式
        
        参数:
            content: 文件二进制内容
        
        返回:
            检测到的价格格式: "float", "int1000", 或 "int100"
        """
        record_size = 32
        test_count = min(10, len(content) // record_size)
        
        # 格式评分
        scores = {"float": 0, "int1000": 0, "int100": 0}
        
        for i in range(test_count):
            offset = i * record_size
            
            # 检查日期合理性
            date_int = struct.unpack('<I', content[offset:offset+4])[0]
            year = date_int // 10000
            month = (date_int % 10000) // 100
            day = date_int % 100
            
            if not (1990 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                continue
            
            # 测试不同格式
            try:
                price_float = struct.unpack('<f', content[offset+4:offset+8])[0]
                price_int1000 = struct.unpack('<I', content[offset+4:offset+8])[0] / 1000.0
                price_int100 = struct.unpack('<I', content[offset+4:offset+8])[0] / 100.0
                
                # 判断价格合理性 (股票价格通常在0.1-10000范围内)
                if 0.1 <= price_float <= 10000:
                    scores["float"] += 1
                if 0.1 <= price_int1000 <= 10000:
                    scores["int1000"] += 1
                if 0.1 <= price_int100 <= 10000:
                    scores["int100"] += 1
            except:
                pass
        
        # 选择得分最高的格式
        best_format = max(scores, key=scores.get)
        
        # 如果得分都是0，使用int1000格式
        if scores[best_format] == 0:
            best_format = "int1000"
        
        print(f"格式检测结果: {scores}, 选择: {best_format}")
        return best_format
    
    def read_blk_file(self, file_path: str) -> List[str]:
        """
        读取通达信板块文件
        
        参数:
            file_path: 板块文件路径
        
        返回:
            股票代码列表
        """
        stock_codes = []
        
        try:
            # 首先尝试作为文本文件读取
            try:
                with open(file_path, 'r', encoding='gbk', errors='ignore') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            # 检查行是否包含数字
                            if any(c.isdigit() for c in line):
                                # 提取数字部分作为股票代码
                                code = ''.join(c for c in line if c.isdigit())
                                if code and len(code) >= 6:
                                    # 取最后6位作为股票代码
                                    stock_codes.append(code[-6:])
            except UnicodeDecodeError:
                # 如果不是文本文件，尝试二进制读取
                with open(file_path, 'rb') as f:
                    content = f.read()
                    
                    i = 0
                    while i + 7 <= len(content):
                        # 通达信板块文件格式: 市场代码(1字节) + 股票代码(6字节)
                        market = content[i]
                        code = content[i+1:i+7].decode('ascii', errors='ignore')
                        
                        # 过滤无效字符
                        code = ''.join(c for c in code if c.isdigit())
                        
                        if code and len(code) == 6:
                            stock_codes.append(code)
                        
                        i += 7  # 下一条记录
            
            return stock_codes
        
        except Exception as e:
            print(f"读取板块文件时出错: {e}")
            return []
    
    def calculate_price_change(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算股票涨跌幅
        
        参数:
            df: 包含价格数据的DataFrame
        
        返回:
            添加涨跌幅后的DataFrame
        """
        if "收盘价" in df.columns and len(df) > 1:
            # 计算前一天收盘价
            df["前收盘"] = df["收盘价"].shift(1)
            
            # 计算涨跌幅 (%)
            df["涨跌幅"] = ((df["收盘价"] - df["前收盘"]) / df["前收盘"] * 100).round(2)
            
            # 第一条记录的涨跌幅设为0
            df.loc[df.index[0], "涨跌幅"] = 0.0
            
            # 删除辅助列
            df = df.drop(columns=["前收盘"])
        else:
            df["涨跌幅"] = 0.0
        
        return df


if __name__ == "__main__":
    # 简单测试
    reader = TDXDataReader()
    
    # 测试参数
    day_file = input("请输入.day文件路径: ")
    if os.path.exists(day_file):
        df = reader.read_day_file(day_file)
        print(f"读取了 {len(df)} 条记录")
        print(df.head())
    else:
        print("文件不存在")
