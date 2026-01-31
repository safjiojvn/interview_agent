# 项目安装与运行指南

本文档详细说明如何从零开始安装和运行本项目。

## 📋 前置要求

### 1. Python 环境

- **Python 版本**：Python 3.10 或更高版本
- **检查 Python 版本**：
  ```bash
  python --version
  # 或
  python3 --version
  ```

如果未安装 Python，请访问 [Python 官网](https://www.python.org/downloads/) 下载安装。

### 2. 获取 DeepSeek API Key

项目使用 DeepSeek 作为 AI 模型，需要 API Key：

1. 访问 [DeepSeek 官网](https://www.deepseek.com/)
2. 注册账号并登录
3. 在控制台获取 API Key
4. 保存好 API Key，后续配置需要

---

## 🚀 快速开始（5 步完成）

### 步骤 1：克隆或下载项目

**方式一：使用 Git**
```bash
git clone <项目地址>
cd interview-agent-proto
```

**方式二：下载 ZIP 文件**
- 下载项目 ZIP 文件
- 解压到本地目录
- 进入项目目录

### 步骤 2：创建虚拟环境（推荐）

**Windows:**
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate
```

**Linux/Mac:**
```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate
```

激活成功后，命令行提示符前会显示 `(venv)`。

### 步骤 3：安装依赖

```bash
pip install -r requirements.txt
```

如果下载速度慢，可以使用国内镜像：
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 步骤 4：配置环境变量

在项目根目录创建 `.env` 文件：

**Windows:**
```bash
# 在项目根目录执行
echo DEEPSEEK_API_KEY=your_api_key_here > .env
```

**Linux/Mac:**
```bash
# 在项目根目录执行
echo "DEEPSEEK_API_KEY=your_api_key_here" > .env
```

**手动创建（推荐）：**

1. 在项目根目录创建 `.env` 文件
2. 打开文件，添加以下内容：
   ```
   DEEPSEEK_API_KEY=your_api_key_here
   ```
3. 将 `your_api_key_here` 替换为你的实际 API Key

**示例：**
```
DEEPSEEK_API_KEY=sk-1234567890abcdef
```

### 步骤 5：启动服务

```bash
python run.py
```

看到以下输出说明启动成功：
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

---

## ✅ 验证安装

### 1. 检查服务是否运行

打开浏览器访问：
- 服务信息：http://127.0.0.1:8000/
- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/health

### 2. 测试 API 接口

**方式一：使用浏览器（最简单）**

1. 访问 http://127.0.0.1:8000/docs
2. 找到 `POST /api/interview/create-session` 接口（创建会话并获取开场表述）
3. 点击 "Try it out"
4. 填写测试数据：
   ```json
   {
     "jd": "后端开发工程师，要求 Python 和分布式系统经验",
     "resume": "张三，有3年Python开发经验，熟悉微服务架构"
   }
   ```
5. 点击 "Execute" 执行
6. 查看响应结果（含 `session_id` 和 `first_question`）

**方式二：使用 curl**

```bash
curl -X POST "http://127.0.0.1:8000/api/interview/create-session" \
  -H "Content-Type: application/json" \
  -d '{
    "jd": "后端开发工程师，要求 Python 和分布式系统经验",
    "resume": "张三，有3年Python开发经验，熟悉微服务架构"
  }'
```

**方式三：使用测试脚本**

```bash
python test_api.py
```

---

## 🔧 常见问题

### Q1: `python: command not found` 或 `python不是内部或外部命令`

**解决方案：**
- Windows：确保 Python 已添加到系统 PATH
- Linux/Mac：使用 `python3` 代替 `python`

### Q2: `pip: command not found`

**解决方案：**
```bash
# Windows
python -m pip install -r requirements.txt

# Linux/Mac
python3 -m pip install -r requirements.txt
```

### Q3: 安装依赖时出错

**解决方案：**
1. 升级 pip：
   ```bash
   python -m pip install --upgrade pip
   ```
2. 使用国内镜像：
   ```bash
   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

### Q4: `DEEPSEEK_API_KEY` 未配置或无效

**错误信息：**
```
Agent 未初始化，无法生成问题。请配置 DEEPSEEK_API_KEY
```

**解决方案：**
1. 检查 `.env` 文件是否存在
2. 检查 `.env` 文件中的 API Key 是否正确
3. 确保 API Key 有效（在 DeepSeek 控制台验证）
4. 重启服务

### Q5: 端口 8000 已被占用

**错误信息：**
```
ERROR: [Errno 48] Address already in use
```

**解决方案：**

**方式一：修改端口**
编辑 `run.py`，修改端口号：
```python
uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8001,  # 改为其他端口
    reload=True,
)
```

**方式二：关闭占用端口的程序**
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <进程ID> /F

# Linux/Mac
lsof -ti:8000 | xargs kill -9
```

### Q6: 虚拟环境激活失败

**Windows:**
```bash
# 如果提示"无法加载文件"，需要设置执行策略
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Linux/Mac:**
```bash
# 确保有执行权限
chmod +x venv/bin/activate
```

---

## 📝 详细配置说明

### 环境变量配置

`.env` 文件支持以下配置：

```env
# DeepSeek API Key（必需）
DEEPSEEK_API_KEY=your_api_key_here

# 可选：自定义服务配置（如果需要）
# PORT=8000
# HOST=0.0.0.0
```

### 项目依赖说明

主要依赖包：
- `fastapi`：Web 框架
- `uvicorn`：ASGI 服务器
- `agno`：AI Agent 框架
- `pdfplumber`：PDF 解析
- `python-dotenv`：环境变量管理

完整列表见 `requirements.txt`。

---

## 🎯 下一步

安装成功后，你可以：

1. **查看 API 文档**：http://127.0.0.1:8000/docs
2. **阅读项目文档**：查看 `README.md`
3. **测试接口**：使用 `test_api.py` 或浏览器测试
4. **查看团队协作指南**：`share_api_docs.md`

---

## 📞 获取帮助

如果遇到问题：

1. 检查本文档的"常见问题"部分
2. 查看项目的 `README.md`
3. 检查服务日志输出
4. 访问 http://127.0.0.1:8000/health 查看服务状态

---

## 🔄 更新项目

如果项目有更新：

```bash
# 拉取最新代码
git pull

# 更新依赖
pip install -r requirements.txt --upgrade

# 重启服务
python run.py
```

---

**祝你使用愉快！** 🎉
