"""
API密钥管理模块
用于安全存储和读取DeepSeek API密钥
"""
import os
import json
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class APIKeyManager:
    """API密钥管理类"""
    
    def __init__(self, storage_dir: str = "data/meta"):
        """初始化API密钥管理器"""
        self.storage_dir = storage_dir
        self.key_file = os.path.join(storage_dir, "api_key.enc")
        
        # 确保目录存在
        os.makedirs(storage_dir, exist_ok=True)
        
        # 加密密钥
        # 使用固定的salt，简化用户体验（实际生产环境中可考虑更安全的方式）
        salt = b'stock_analyzer_salt'
        self.encryption_key = self._derive_key(salt)
    
    def _derive_key(self, salt: bytes) -> bytes:
        """从固定密码派生加密密钥"""
        # 使用应用程序名称作为密码（简单实现，生产环境应更安全）
        password = b"StockAnalyzerSecretKey"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000
        )
        return base64.urlsafe_b64encode(kdf.derive(password))
    
    def save_api_key(self, api_key: str, api_url: str = None) -> bool:
        """
        保存API密钥
        
        参数:
            api_key: API密钥
            api_url: API URL（可选）
        
        返回:
            是否成功保存
        """
        try:
            # 准备数据
            data = {
                "api_key": api_key,
                "api_url": api_url or "https://api.deepseek.com"
            }
            
            # 转换为JSON字符串
            json_data = json.dumps(data)
            
            # 加密
            f = Fernet(self.encryption_key)
            encrypted_data = f.encrypt(json_data.encode('utf-8'))
            
            # 保存到文件
            with open(self.key_file, 'wb') as file:
                file.write(encrypted_data)
            
            return True
        except Exception as e:
            print(f"保存API密钥出错: {e}")
            return False
    
    def get_api_credentials(self) -> dict:
        """
        获取API凭证
        
        返回:
            包含API密钥和URL的字典，如果没有保存则返回空字典
        """
        # 默认返回值
        default_response = {
            "api_key": "",
            "api_url": "https://api.deepseek.com"
        }
        
        try:
            # 如果文件不存在，返回默认值
            if not os.path.exists(self.key_file):
                return default_response
            
            # 读取加密数据
            with open(self.key_file, 'rb') as file:
                encrypted_data = file.read()
            
            # 解密
            f = Fernet(self.encryption_key)
            decrypted_data = f.decrypt(encrypted_data)
            
            # 解析JSON
            data = json.loads(decrypted_data.decode('utf-8'))
            
            return data
        except Exception as e:
            print(f"读取API密钥出错: {e}")
            return default_response
    
    def is_key_configured(self) -> bool:
        """
        检查是否已配置API密钥
        
        返回:
            是否已配置API密钥
        """
        credentials = self.get_api_credentials()
        # 如果API密钥为空，则认为未配置
        return bool(credentials.get("api_key", ""))


if __name__ == "__main__":
    # 简单测试
    manager = APIKeyManager()
    
    # 测试保存
    test_key = input("输入测试API密钥 (留空跳过保存测试): ")
    if test_key:
        test_url = input("输入测试API URL (留空使用默认): ")
        success = manager.save_api_key(test_key, test_url or None)
        print(f"保存结果: {'成功' if success else '失败'}")
    
    # 测试读取
    credentials = manager.get_api_credentials()
    print(f"读取的API密钥: {credentials.get('api_key', '无')}")
    print(f"读取的API URL: {credentials.get('api_url', '无')}")
