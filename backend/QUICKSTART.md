# 快速开始指南

## 🚀 5 步快速运行

```bash
# 1. 克隆项目
git clone <项目地址>
cd interview-agent-proto

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置 API Key
# 在项目根目录创建 .env 文件，内容：
# DEEPSEEK_API_KEY=your_api_key_here

# 5. 启动服务
python run.py
```

## ✅ 验证

访问：http://127.0.0.1:8000/docs

## 📚 详细文档

- 完整安装指南：[INSTALL.md](./INSTALL.md)
- 项目说明：[README.md](./README.md)

## ⚠️ 必需配置

1. **Python 3.10+**
2. **DeepSeek API Key** - 访问 https://www.deepseek.com/ 获取
