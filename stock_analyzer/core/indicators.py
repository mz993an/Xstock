"""
技术指标计算模块
用于计算常用的技术分析指标
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Union, Optional


class TechnicalIndicators:
    """技术指标计算类"""
    
    @staticmethod
    def calculate_ma(df: pd.DataFrame, periods: List[int] = [5, 10, 20, 30, 60, 120, 250]) -> pd.DataFrame:
        """
        计算移动平均线
        
        参数:
            df: 包含收盘价的DataFrame
            periods: 周期列表
        
        返回:
            添加了MA指标的DataFrame
        """
        if "收盘价" not in df.columns:
            print("数据中没有'收盘价'列，无法计算MA")
            return df
        
        result_df = df.copy()
        
        for period in periods:
            result_df[f'MA{period}'] = result_df['收盘价'].rolling(window=period).mean().round(2)
        
        return result_df
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, periods: List[int] = [5, 10, 20, 30, 60]) -> pd.DataFrame:
        """
        计算指数移动平均线
        
        参数:
            df: 包含收盘价的DataFrame
            periods: 周期列表
        
        返回:
            添加了EMA指标的DataFrame
        """
        if "收盘价" not in df.columns:
            print("数据中没有'收盘价'列，无法计算EMA")
            return df
        
        result_df = df.copy()
        
        for period in periods:
            result_df[f'EMA{period}'] = result_df['收盘价'].ewm(span=period, adjust=False).mean().round(2)
        
        return result_df
    
    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast_period: int = 12, slow_period: int = 26, 
                      signal_period: int = 9) -> pd.DataFrame:
        """
        计算MACD指标
        
        参数:
            df: 包含收盘价的DataFrame
            fast_period: 快线周期
            slow_period: 慢线周期
            signal_period: 信号线周期
        
        返回:
            添加了MACD指标的DataFrame
        """
        if "收盘价" not in df.columns:
            print("数据中没有'收盘价'列，无法计算MACD")
            return df
        
        result_df = df.copy()
        
        # 计算快线和慢线的EMA
        fast_ema = result_df['收盘价'].ewm(span=fast_period, adjust=False).mean()
        slow_ema = result_df['收盘价'].ewm(span=slow_period, adjust=False).mean()
        
        # 计算DIF
        result_df['MACD_DIF'] = fast_ema - slow_ema
        
        # 计算DEA
        result_df['MACD_DEA'] = result_df['MACD_DIF'].ewm(span=signal_period, adjust=False).mean()
        
        # 计算MACD柱
        result_df['MACD'] = (result_df['MACD_DIF'] - result_df['MACD_DEA']) * 2
        
        # 四舍五入
        result_df['MACD_DIF'] = result_df['MACD_DIF'].round(3)
        result_df['MACD_DEA'] = result_df['MACD_DEA'].round(3)
        result_df['MACD'] = result_df['MACD'].round(3)
        
        return result_df
    
    @staticmethod
    def calculate_kdj(df: pd.DataFrame, period: int = 9, k_period: int = 3, 
                     d_period: int = 3) -> pd.DataFrame:
        """
        计算KDJ指标
        
        参数:
            df: 包含最高价、最低价、收盘价的DataFrame
            period: RSV周期
            k_period: K值平滑周期
            d_period: D值平滑周期
        
        返回:
            添加了KDJ指标的DataFrame
        """
        required_cols = ["最高价", "最低价", "收盘价"]
        if not all(col in df.columns for col in required_cols):
            print("数据中缺少计算KDJ所需的列")
            return df
        
        result_df = df.copy()
        
        # 计算RSV
        lowest_low = result_df['最低价'].rolling(window=period).min()
        highest_high = result_df['最高价'].rolling(window=period).max()
        rsv = ((result_df['收盘价'] - lowest_low) / (highest_high - lowest_low) * 100)
        
        # 初始化K、D值
        k = pd.Series([50.0] * len(result_df))
        d = pd.Series([50.0] * len(result_df))
        
        # 计算K值和D值
        for i in range(period, len(result_df)):
            k[i] = (k[i-1] * (k_period-1) + rsv[i]) / k_period
            d[i] = (d[i-1] * (d_period-1) + k[i]) / d_period
        
        # 计算J值
        j = 3 * k - 2 * d
        
        # 添加到结果中
        result_df['KDJ_K'] = k.round(2)
        result_df['KDJ_D'] = d.round(2)
        result_df['KDJ_J'] = j.round(2)
        
        return result_df
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, periods: List[int] = [6, 12, 24]) -> pd.DataFrame:
        """
        计算RSI指标
        
        参数:
            df: 包含收盘价的DataFrame
            periods: 周期列表
        
        返回:
            添加了RSI指标的DataFrame
        """
        if "收盘价" not in df.columns:
            print("数据中没有'收盘价'列，无法计算RSI")
            return df
        
        result_df = df.copy()
        
        # 计算价格变化
        delta = result_df['收盘价'].diff()
        
        for period in periods:
            # 分离上涨和下跌
            up = delta.clip(lower=0)
            down = -1 * delta.clip(upper=0)
            
            # 计算平均上涨和下跌
            avg_up = up.rolling(window=period).mean()
            avg_down = down.rolling(window=period).mean()
            
            # 计算相对强度
            rs = avg_up / avg_down
            
            # 计算RSI
            rsi = 100 - (100 / (1 + rs))
            
            # 添加到结果
            result_df[f'RSI{period}'] = rsi.round(2)
        
        return result_df
    
    @staticmethod
    def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, 
                                 std_dev: float = 2.0) -> pd.DataFrame:
        """
        计算布林带指标
        
        参数:
            df: 包含收盘价的DataFrame
            period: 移动平均周期
            std_dev: 标准差倍数
        
        返回:
            添加了布林带指标的DataFrame
        """
        if "收盘价" not in df.columns:
            print("数据中没有'收盘价'列，无法计算布林带")
            return df
        
        result_df = df.copy()
        
        # 计算中轨（简单移动平均线）
        result_df['BOLL_MID'] = result_df['收盘价'].rolling(window=period).mean()
        
        # 计算标准差
        rolling_std = result_df['收盘价'].rolling(window=period).std()
        
        # 计算上轨和下轨
        result_df['BOLL_UPPER'] = result_df['BOLL_MID'] + (rolling_std * std_dev)
        result_df['BOLL_LOWER'] = result_df['BOLL_MID'] - (rolling_std * std_dev)
        
        # 四舍五入
        result_df['BOLL_MID'] = result_df['BOLL_MID'].round(2)
        result_df['BOLL_UPPER'] = result_df['BOLL_UPPER'].round(2)
        result_df['BOLL_LOWER'] = result_df['BOLL_LOWER'].round(2)
        
        return result_df
    
    @staticmethod
    def calculate_volume_ma(df: pd.DataFrame, periods: List[int] = [5, 10, 20]) -> pd.DataFrame:
        """
        计算成交量移动平均线
        
        参数:
            df: 包含成交量的DataFrame
            periods: 周期列表
        
        返回:
            添加了成交量MA指标的DataFrame
        """
        if "成交量" not in df.columns:
            print("数据中没有'成交量'列，无法计算成交量MA")
            return df
        
        result_df = df.copy()
        
        for period in periods:
            result_df[f'VOL_MA{period}'] = result_df['成交量'].rolling(window=period).mean().round(0)
        
        return result_df
    
    @staticmethod
    def calculate_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """
        计算所有技术指标
        
        参数:
            df: 原始数据DataFrame
        
        返回:
            添加了所有技术指标的DataFrame
        """
        result_df = df.copy()
        
        # 计算各类指标
        result_df = TechnicalIndicators.calculate_ma(result_df)
        result_df = TechnicalIndicators.calculate_ema(result_df)
        result_df = TechnicalIndicators.calculate_macd(result_df)
        result_df = TechnicalIndicators.calculate_kdj(result_df)
        result_df = TechnicalIndicators.calculate_rsi(result_df)
        result_df = TechnicalIndicators.calculate_bollinger_bands(result_df)
        result_df = TechnicalIndicators.calculate_volume_ma(result_df)
        
        return result_df


if __name__ == "__main__":
    # 简单测试
    import os
    from data_storage import StockDataStorage
    
    # 创建存储对象
    storage = StockDataStorage()
    
    # 获取股票列表
    stocks = storage.get_stock_list()
    
    if stocks:
        # 选择第一个股票进行测试
        stock_code = stocks[0]
        print(f"测试股票: {stock_code}")
        
        # 获取数据
        data = storage.get_stock_data(stock_code)
        
        if not data.empty:
            # 计算指标
            result = TechnicalIndicators.calculate_all_indicators(data)
            
            # 显示结果
            print(f"原始数据列: {data.columns.tolist()}")
            print(f"计算后列数: {len(result.columns)}")
            print(f"新增指标列: {[col for col in result.columns if col not in data.columns]}")
            print("\n样本数据:")
            print(result.tail(3))
        else:
            print("没有找到股票数据")
    else:
        print("没有股票列表，请先导入股票")
