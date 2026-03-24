"""启动 FastAPI 服务的入口脚本。默认监听 8000，开发时可用 --reload。"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",# 服务器绑定：监听所有接口
        #port=8000,
		port=8080,
        reload=True,
    )
