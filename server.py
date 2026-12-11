import uvicorn, os
if __name__=="__main__":uvicorn.run("callaudit.api:app",host="127.0.0.1",port=int(os.getenv("PORT","8060")))
