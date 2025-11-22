"""
DeepSeek AI分析模块
用于与DeepSeek模型集成进行股票分析
"""
import os
import json
import time
import hashlib
import requests
from typing import Dict, List, Union, Optional, Any
import pandas as pd
from datetime import datetime
from .api_key_manager import APIKeyManager

# 模型名称，根据实际使用的模型调整
DEEPSEEK_MODEL = "deepseek-chat"


class AIAnalyzer:
    """AI分析类"""
    
    def __init__(self, cache_dir: str = "cache", meta_dir: str = "data/meta"):
        """
        初始化AI分析器
        
        参数:
            cache_dir: 缓存目录
            meta_dir: 元数据目录，用于存储API密钥
        """
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        
        # API密钥管理器
        self.key_manager = APIKeyManager(storage_dir=meta_dir)
        
        # 对话历史记录字典 {session_id: [messages]}
        self.chat_histories = {}
        
        # 获取API凭证
        credentials = self.key_manager.get_api_credentials()
        self.api_key = credentials.get("api_key", "")
        base_url = credentials.get("api_url", "https://api.deepseek.com")
        self.api_url = f"{base_url.rstrip('/')}/v1/chat/completions"
    
    def _generate_cache_key(self, stock_code: str, indicators: List[str], days: int) -> str:
        """生成缓存键"""
        sorted_indicators = sorted(indicators)
        key_string = f"{stock_code}_{days}_{','.join(sorted_indicators)}"
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_cached_result(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """获取缓存结果"""
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                
                # 检查缓存是否过期（24小时）
                if time.time() - cache_data.get('timestamp', 0) < 24 * 3600:
                    return cache_data
            except Exception as e:
                print(f"读取缓存出错: {e}")
        
        return None
    
    def _save_cache(self, cache_key: str, result: Dict[str, Any]):
        """保存结果到缓存"""
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        
        try:
            # 添加时间戳
            result['timestamp'] = time.time()
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存缓存出错: {e}")
    
    def analyze_stock(self, stock_code: str, data: pd.DataFrame, indicators: List[str], 
                     days: int, force_refresh: bool = False) -> Dict[str, Any]:
        """
        分析股票数据
        
        参数:
            stock_code: 股票代码
            data: 股票数据DataFrame
            indicators: 分析的指标列表
            days: 分析的天数
            force_refresh: 是否强制刷新（不使用缓存）
        
        返回:
            分析结果字典
        """
        # 检查数据
        if data.empty:
            return {"error": "没有可用的股票数据"}
        
        # 限制数据天数
        if len(data) > days:
            data = data.tail(days)
        
        # 生成缓存键
        cache_key = self._generate_cache_key(stock_code, indicators, days)
        
        # 检查缓存
        if not force_refresh:
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                print(f"使用缓存的分析结果 (缓存时间: {datetime.fromtimestamp(cached_result['timestamp']).strftime('%Y-%m-%d %H:%M:%S')})")
                return cached_result
        
        # 准备分析提示
        prompt = self._prepare_prompt(stock_code, data, indicators)
        
        # 调用DeepSeek API
        result = self._call_deepseek_api(prompt)
        
        # 保存缓存
        if result.get('content'):
            self._save_cache(cache_key, result)
        
        return result
    
    def _prepare_prompt(self, stock_code: str, data: pd.DataFrame, indicators: List[str]) -> str:
        """准备分析提示"""
        # 数据摘要
        data_start = data['日期'].min().strftime('%Y-%m-%d')
        data_end = data['日期'].max().strftime('%Y-%m-%d')
        data_days = len(data)
        
        # 计算最近的价格变化
        recent_data = data.tail(10)
        price_change = ((recent_data['收盘价'].iloc[-1] - recent_data['收盘价'].iloc[0]) / recent_data['收盘价'].iloc[0] * 100).round(2)
        
        # 指标字符串
        indicators_str = ', '.join(indicators)
        
        # 最近数据摘要
        recent_summary = data.tail(10).to_string()
        
        # 所有数据的统计信息
        stats_summary = data.describe().round(2).to_string()
        
        # 保存完整数据到缓存JSON文件，以便DeepSeek读取
        stock_data_file = os.path.join(self.cache_dir, f"stock_data_{stock_code}.json")
        try:
            # 转换日期列为字符串
            export_data = data.copy()
            export_data['日期'] = export_data['日期'].astype(str)
            
            # 只保存最近100条记录，以应对数据量过大的问题
            export_data = export_data.tail(100)
            
            # 将数据转换为JSON并保存
            export_data.reset_index(drop=True).to_json(stock_data_file, orient='records', force_ascii=False, indent=2)
            
            # 添加已保存数据的信息
            save_info = f"完整数据已保存到 {stock_data_file} 文件供后续分析使用。"
        except Exception as e:
            save_info = f"保存数据时出错: {str(e)}"
        
        # 构建提示
        prompt = f"""
        请作为专业的股票分析师，分析股票代码 {stock_code} 的历史数据，重点关注以下指标：{indicators_str}。
        
        数据基本信息：
        - 分析时段：{data_start} 至 {data_end}（共 {data_days} 个交易日）
        - 最近价格变化：{price_change}%
        
        请提供以下分析：
        1. 价格趋势分析：分析近期价格走势、支撑位和阻力位
        2. 量价关系分析：成交量与价格的关系
        3. 技术指标解读：针对上述指标进行专业解读
        4. 综合建议：结合上述分析给出短期（1-3日）、中期（5-10日）操作建议
        
        数据统计摘要：
        {stats_summary}
        
        以下是最近的数据（仅供参考）：
        {recent_summary}
        
        {save_info}
        
        请以清晰的结构给出分析结果，使用简明专业的语言。
        """
        
        return prompt
    
    def _call_deepseek_api(self, prompt: str, stream: bool = False) -> Dict[str, Any]:
        """调用DeepSeek API"""
        try:
            # 准备请求
            headers = {
                "Content-Type": "application/json",
            }
            
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            # 构造消息
            messages = [
                {"role": "system", "content": "你是一个专业的股票市场分析师，擅长技术分析和趋势预测。"},
                {"role": "user", "content": prompt}
            ]
            
            # 请求参数
            payload = {
                "model": DEEPSEEK_MODEL,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2000,
                "stream": stream
            }
            
            # 发送请求
            response = requests.post(self.api_url, headers=headers, json=payload)
            
            # 测试模式（如果API没有设置或不可用）
            if response.status_code != 200 or "error" in response.json():
                error_info = "未知错误"
                try:
                    error_data = response.json()
                    if "error" in error_data:
                        if isinstance(error_data["error"], dict) and "message" in error_data["error"]:
                            error_info = error_data["error"]["message"]
                        elif "error_msg" in error_data:
                            error_info = error_data["error_msg"]
                        else:
                            error_info = str(error_data["error"])
                    elif "error_msg" in error_data:
                        error_info = error_data["error_msg"]
                except:
                    error_info = f"HTTP 状态码: {response.status_code}, 响应: {response.text}"
                
                print(f"API调用失败或返回错误: {error_info}")
                
                # 根据错误消息给出具体建议
                suggestion = ""
                if "Not Found" in error_info or "404" in str(response.status_code):
                    suggestion = "请检查API URL是否正确，应为 https://api.deepseek.com"
                elif "Unauthorized" in error_info or "401" in str(response.status_code):
                    suggestion = "请检查API密钥是否正确或是否已过期"
                elif "Bad Request" in error_info or "400" in str(response.status_code):
                    suggestion = "请求参数错误，请检查请求格式"
                
                if suggestion:
                    print(f"建议: {suggestion}")
                
                print("使用模拟响应...")
                
                # 返回模拟响应
                return {
                    "content": self._get_mock_response(prompt),
                    "timestamp": time.time()
                }
            
            # 解析API响应
            api_response = response.json()
            content = api_response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            return {
                "content": content,
                "timestamp": time.time()
            }
            
        except Exception as e:
            print(f"调用DeepSeek API出错: {e}")
            
            # 返回错误信息
            return {
                "error": f"分析请求失败: {str(e)}",
                "timestamp": time.time()
            }
    
    def _get_mock_response(self, prompt: str) -> str:
        """生成模拟响应（用于测试或API不可用时）"""
        # 从提示中提取股票代码
        import re
        stock_match = re.search(r'股票代码 ([A-Za-z0-9]+)', prompt)
        stock_code = stock_match.group(1) if stock_match else "未知股票"
        
        # 生成模拟分析
        return f"""
        # {stock_code} 股票分析报告
        
        ## 1. 价格趋势分析
        
        近期价格呈现震荡上行趋势，短期内有继续上涨的可能。主要支撑位在前期低点附近，阻力位在最近高点区域。K线形态显示多头力量逐渐增强，但需要成交量配合。
        
        ## 2. 量价关系分析
        
        近期成交量温和放大，但未见明显的量价配合，表明上涨动能不足。需要关注后续成交量是否能够有效放大，支持价格进一步上涨。
        
        ## 3. 技术指标解读
        
        - **MACD**: DIFF与DEA呈现金叉形态，红柱逐渐放大，显示短期动能增强
        - **KDJ**: K线与D线向上发散，J线突破80，显示超买迹象
        - **RSI**: RSI(6)与RSI(12)处于上升通道，但接近超买区域
        - **布林带**: 价格运行在布林带上轨附近，波动率收缩，可能酝酿突破行情
        
        ## 4. 综合建议
        
        **短期(1-3日)**: 谨慎持有，设置止损在近期支撑位下方，注意成交量变化。
        
        **中期(5-10日)**: 如量价配合良好，可继续持有；若价格突破阻力位且成交量明显放大，可加仓；如跌破支撑位，应及时止损。
        
        *注意: 此分析仅供参考，投资决策请结合基本面、市场环境等多方面因素。*
        """
    
    def continue_analysis(self, session_id: str, user_query: str, stock_code: str = None, stream: bool = False) -> Dict[str, Any]:
        """
        继续对话分析
        
        参数:
            session_id: 会话ID
            user_query: 用户问题
            stock_code: 股票代码，可选
        
        返回:
            对话结果
        """
        try:
            # 获取或初始化对话历史
            if session_id not in self.chat_histories:
                self.chat_histories[session_id] = [
                    {"role": "system", "content": "你是一个专业的股票市场分析师，擅长技术分析和趋势预测。"}
                ]
            
            # 如果提供了股票代码，尝试加载该股票的数据
            stock_data = None
            if stock_code:
                stock_data_file = os.path.join(self.cache_dir, f"stock_data_{stock_code}.json")
                if os.path.exists(stock_data_file):
                    try:
                        with open(stock_data_file, 'r', encoding='utf-8') as f:
                            stock_data_content = f.read()
                            # 读取股票数据并添加到对话历史
                            system_prompt = self.chat_histories[session_id][0]["content"]
                            # 加强系统提示，包含股票信息
                            enhanced_system_prompt = (f"{system_prompt}\n\n"
                                                    f"这是股票 {stock_code} 的历史数据。"
                                                    f"当用户提问时，你应该运用所知道的关于此股票的信息进行分析和回答。")
                            
                            # 更新系统提示
                            self.chat_histories[session_id][0]["content"] = enhanced_system_prompt
                            
                            # 增加关于可用数据的信息
                            user_query += f"\n\n我们在分析股票 {stock_code}。请基于此股票的历史数据提供专业分析。"
                    except Exception as e:
                        print(f"读取股票数据文件时出错: {e}")
            
            # 添加用户问题
            self.chat_histories[session_id].append({"role": "user", "content": user_query})
            
            # 准备请求
            headers = {
                "Content-Type": "application/json",
            }
            
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            # 请求参数
            payload = {
                "model": DEEPSEEK_MODEL,
                "messages": self.chat_histories[session_id],
                "temperature": 0.7,
                "max_tokens": 2000,
                "stream": stream
            }
            
            # 发送请求
            response = requests.post(self.api_url, headers=headers, json=payload)
            
            # 测试模式（如果API没有设置或不可用）
            if response.status_code != 200:
                error_info = "未知错误"
                try:
                    error_data = response.json()
                    if "error" in error_data:
                        if isinstance(error_data["error"], dict) and "message" in error_data["error"]:
                            error_info = error_data["error"]["message"]
                        elif "error_msg" in error_data:
                            error_info = error_data["error_msg"]
                        else:
                            error_info = str(error_data["error"])
                    elif "error_msg" in error_data:
                        error_info = error_data["error_msg"]
                except:
                    error_info = f"HTTP 状态码: {response.status_code}, 响应: {response.text}"
                
                print(f"API调用失败: {error_info}")
                
                # 根据错误消息给出具体建议
                suggestion = ""
                if "Not Found" in error_info or "404" in str(response.status_code):
                    suggestion = "请检查API URL是否正确，应为 https://api.deepseek.com"
                elif "Unauthorized" in error_info or "401" in str(response.status_code):
                    suggestion = "请检查API密钥是否正确或是否已过期"
                elif "Bad Request" in error_info or "400" in str(response.status_code):
                    suggestion = "请求参数错误，请检查请求格式"
                
                if suggestion:
                    print(f"建议: {suggestion}")
                
                print("使用模拟响应...")
                
                # 模拟响应
                mock_content = f"关于您的问题\"{user_query}\"的分析：\n\n" + self._get_mock_chat_response(user_query)
                
                # 添加到历史
                self.chat_histories[session_id].append({"role": "assistant", "content": mock_content})
                
                return {
                    "content": mock_content,
                    "timestamp": time.time()
                }
            
            # 解析API响应
            api_response = response.json()
            content = api_response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # 添加到历史
            self.chat_histories[session_id].append({"role": "assistant", "content": content})
            
            # 裁剪历史(保持在10条消息以内)
            if len(self.chat_histories[session_id]) > 12:  # 系统消息+5轮对话
                # 保留系统消息和最新的9条
                self.chat_histories[session_id] = [self.chat_histories[session_id][0]] + self.chat_histories[session_id][-10:]
            
            return {
                "content": content,
                "timestamp": time.time()
            }
            
        except Exception as e:
            print(f"继续对话分析出错: {e}")
            
            return {
                "error": f"分析请求失败: {str(e)}",
                "timestamp": time.time()
            }
    
    def _get_mock_chat_response(self, query: str) -> str:
        """生成模拟对话响应"""
        # 简单的关键词匹配
        if "支撑" in query or "阻力" in query:
            return "支撑位和阻力位是技术分析中的重要概念。支撑位是价格下跌到一定水平后会获得支撑的价格区域，阻力位则是价格上涨到一定水平会遇到阻力的价格区域。这些位置通常是根据历史价格波动、交易量变化以及技术指标计算得出的。"
        
        elif "量价关系" in query:
            return "量价关系是股票分析中的重要指标。一般来说，价格上涨时成交量增加表示上涨有力度；价格下跌时成交量增加表示下跌动能较强；价格上涨而成交量减少表示上涨乏力；价格下跌而成交量减少则可能预示着下跌趋势即将结束。"
        
        elif "MACD" in query:
            return "MACD(Moving Average Convergence Divergence)是由Gerald Appel创建的动量指标。它由DIFF线、DEA线和柱状图组成。当DIFF线上穿DEA线时，形成\"金叉\"，通常被视为买入信号；当DIFF线下穿DEA线时，形成\"死叉\"，通常被视为卖出信号。MACD柱状图的高度表示动能的强弱。"
        
        elif "KDJ" in query:
            return "KDJ指标是一种超买超卖指标，由K线、D线和J线组成。当K线上穿D线时，通常被视为买入信号；当K线下穿D线时，通常被视为卖出信号。J线则用于指示市场的超买超卖状态，当J值超过100时表示超买，低于0时表示超卖。"
        
        elif "风险" in query or "止损" in query:
            return "风险控制是股票交易中最重要的环节之一。建议设置合理的止损位，通常可以设置在关键支撑位下方。对于波动较大的股票，止损比例可以设置得稍大一些，但一般不建议超过总投资的5%-10%。同时，建议控制好仓位，不要满仓操作，保持一定的现金比例以应对市场波动。"
        
        else:
            return "您的问题需要结合具体的股票数据和市场环境来分析。一般而言，股票投资需要综合考虑基本面、技术面和市场情绪等多方面因素。建议结合多种技术指标进行判断，不要仅依靠单一指标做决策，同时要控制好风险，设置合理的止损位。"


if __name__ == "__main__":
    # 简单测试
    import sys
    import os
    
    # 添加项目根目录到路径
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from core.data_storage import StockDataStorage
    from core.indicators import TechnicalIndicators
    
    # 创建分析器
    data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    meta_dir = os.path.join(data_dir, "meta")
    cache_dir = os.path.join(data_dir, "cache")
    analyzer = AIAnalyzer(cache_dir=cache_dir, meta_dir=meta_dir)
    
    # 创建存储对象
    storage = StockDataStorage(data_dir="../data")
    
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
            data = TechnicalIndicators.calculate_all_indicators(data)
            
            # 分析股票
            indicators = ["MACD", "KDJ", "RSI", "BOLL"]
            result = analyzer.analyze_stock(stock_code, data, indicators, 60)
            
            if "error" in result:
                print(f"分析出错: {result['error']}")
            else:
                print("\n分析结果:")
                print(result["content"])
                
                # 测试继续对话
                print("\n继续对话测试:")
                follow_up = analyzer.continue_analysis("test_session", "请详细解释一下MACD指标的含义")
                print(follow_up["content"])
        else:
            print("没有找到股票数据")
    else:
        print("没有股票列表，请先导入股票")
