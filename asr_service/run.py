"""
启动 ASR 流式识别服务。
FunASR 的流式模型首次加载较慢（需下载/加载模型），请耐心等待。
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
    )
