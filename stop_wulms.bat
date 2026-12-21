@echo off
echo Stopping WULMS Streamlit server...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*streamlit*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo Done.
timeout /t 3 >nul
