@echo off
cd /d "C:\Users\HP EliteBook 840 G6\Desktop\WULMS"
"C:\Users\HP EliteBook 840 G6\anaconda3\envs\wulms\python.exe" -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
