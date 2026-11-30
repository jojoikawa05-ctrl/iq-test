"""Start YT Studio: python run.py  -> opens http://localhost:8000"""
import os, sys, threading, webbrowser
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())
import uvicorn

if __name__ == "__main__":
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, lambda: webbrowser.open("http://localhost:8000")).start()
    uvicorn.run("app:app", host="127.0.0.1", port=8000, log_level="warning")
