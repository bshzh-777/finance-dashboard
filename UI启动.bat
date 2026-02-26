@echo off
chcp 65001 >nul
title AI财务智能诊断大屏 - 引擎后台
color 0b

echo ========================================================
echo.
echo           正在启动【AI 财务智能诊断大屏】...
echo.
echo      ※ 请注意：这个黑框是软件的“发动机”，请勿关闭！
echo      ※ 网页加载完成后，将自动在浏览器中弹出...
echo.
echo ========================================================

:: 自动定位到你的项目文件夹
cd /d "C:\Users\DELL\Desktop\财务分析系统"

:: 点火启动网页
streamlit run web_ui.py

pause