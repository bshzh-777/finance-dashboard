import pandas as pd
import os
from config import APP_CONFIG

def save_to_excel(df_bs, df_is, df_cf, df_api, df_fi, diagnostic_text=""):
    """将所有处理好的数据表导出到桌面 Excel，并自动生成财务仪表盘和诊断报告"""
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    
    file_name = f"通用_三大报表及财务分析_{APP_CONFIG.ts_code}_{APP_CONFIG.years[0]}_{APP_CONFIG.years[-1]}.xlsx"
    file_path = os.path.join(desktop, file_name)
    
    print("\n📝 正在排版综合Excel报告...")
    try:
        writer = pd.ExcelWriter(file_path, engine='xlsxwriter')
        workbook = writer.book
        
        num_fmt = workbook.add_format({'num_format': '#,##0.00'})
        pct_fmt = workbook.add_format({'num_format': '0.00%'})
        
        # ==========================================
        # 1. 写入结构化财务指标 (自适应新增的【指标业务说明】列)
        # ==========================================
        if not df_fi.empty:
            df_fi.to_excel(writer, sheet_name='财务分析指标', index=False)
            ws_fi = writer.sheets['财务分析指标']
            
            # 重新规划前 4 列的信息列宽
            ws_fi.set_column(0, 0, 16) # 所属模块
            ws_fi.set_column(1, 1, 26) # 指标名称
            ws_fi.set_column(2, 2, 48) # 【新增】指标业务说明 (给足够的宽度讲故事)
            ws_fi.set_column(3, 3, 38) # 计算公式说明
            
            # 从第 4 列（即 Excel的 E 列）开始全是年份数据
            last_col_idx = df_fi.shape[1] - 1
            if last_col_idx >= 4:
                ws_fi.set_column(4, last_col_idx, 15, num_fmt) 

        # ==========================================
        # 2. 写入三大原版手工报表 
        # ==========================================
        sheets_data = {'资产负债表': df_bs, '利润表': df_is, '现金流量表': df_cf}
        for sheet_name, df_data in sheets_data.items():
            if not df_data.empty:
                df_data.to_excel(writer, sheet_name=sheet_name)
                worksheet = writer.sheets[sheet_name]
                
                worksheet.set_column(0, 0, 45) 
                last_data_col = df_data.shape[1] - 1
                worksheet.set_column(1, last_data_col, 18, num_fmt) 

        # ==========================================
        # 3. 绘制自动化原生图表看板 (Dashboard)
        # ==========================================
        if not df_fi.empty:
            dashboard = workbook.add_worksheet('📊 图表看板')
            dashboard.hide_gridlines(2) 
            
            title_format = workbook.add_format({'bold': True, 'font_size': 18, 'font_color': '#333333'})
            dashboard.write('A1', f'{APP_CONFIG.ts_code} 核心财务健康度看板 ({APP_CONFIG.years[0]}-{APP_CONFIG.years[-1]})', title_format)

            row_map = {name: i + 1 for i, name in enumerate(df_fi['指标名称'])}
            # 因为插入了一列描述，年份数据的起始索引往后顺延 1 格，变成了 4
            cat_col_start = 4
            cat_col_end = df_fi.shape[1] - 1
            cat_range = ['财务分析指标', 0, cat_col_start, 0, cat_col_end] 
            
            def add_chart(chart_type, title, metrics, position, as_percent=True):
                chart = workbook.add_chart({'type': chart_type})
                chart.set_title({'name': title})
                chart.set_size({'width': 640, 'height': 360})
                
                for metric in metrics:
                    if metric in row_map:
                        row_idx = row_map[metric]
                        chart.add_series({
                            'name':       ['财务分析指标', row_idx, 1], 
                            'categories': cat_range,                
                            'values':     ['财务分析指标', row_idx, cat_col_start, row_idx, cat_col_end], 
                            'data_labels': {'value': True, 'num_format': '0.0%'} if as_percent else {'value': True, 'num_format': '0.00'}
                        })
                chart.set_legend({'position': 'bottom'})
                dashboard.insert_chart(position, chart)

            add_chart('line', '📈 核心成长趋势 (YoY)', ['营业收入增长率', '净利润增长率'], 'A3', as_percent=True)
            add_chart('line', '✂️ 盈利质量剪刀差', ['毛利率', '营业利润率', '净利率'], 'K3', as_percent=True)
            add_chart('column', '💰 股东及资产回报', ['净资产收益率(ROE)', '总资产报酬率(ROA)'], 'A22', as_percent=True)
            add_chart('line', '⚖️ 风险底线与造血能力', ['资产负债率', '净现比(利润含金量)'], 'K22', as_percent=False) # 净现比更适合作为普通数值展示

        # ==========================================
        # 4. 写入智能诊断报告 (文本排版)
        # ==========================================
        if diagnostic_text:
            diag_sheet = workbook.add_worksheet('📝 智能诊断报告')
            diag_sheet.hide_gridlines(2) 
            
            diag_sheet.set_column('A:A', 2) 
            diag_sheet.set_column('B:B', 120) 
            
            normal_fmt = workbook.add_format({'font_size': 11, 'font_name': 'Microsoft YaHei', 'text_wrap': True, 'valign': 'vcenter'})
            title_fmt = workbook.add_format({'bold': True, 'font_size': 14, 'font_color': '#FFFFFF', 'bg_color': '#4F81BD', 'font_name': 'Microsoft YaHei', 'valign': 'vcenter'})
            header_fmt = workbook.add_format({'bold': True, 'font_size': 12, 'font_color': '#1F497D', 'font_name': 'Microsoft YaHei', 'bottom': 1, 'bottom_color': '#1F497D'})

            diag_sheet.write('B2', f'  {APP_CONFIG.ts_code} 财务体检与智能诊断专家报告  ', title_fmt)
            diag_sheet.set_row(1, 30) 
            
            lines = diagnostic_text.split('\n')
            current_row = 4
            
            for line in lines:
                if "===" in line or "🤖" in line:
                    continue
                if not line.strip():
                    current_row += 1
                    continue
                    
                if line.startswith('【'):
                    diag_sheet.write(current_row, 1, line, header_fmt)
                    diag_sheet.set_row(current_row, 25)
                else:
                    diag_sheet.write(current_row, 1, line, normal_fmt)
                    if len(line) > 60:
                        diag_sheet.set_row(current_row, 35)
                current_row += 1

        writer.close()
        print(f"\n🎉 任务圆满完成！带有可视化看板和智能诊断报告的Excel已保存至：\n👉 {file_path}")
        
    except PermissionError:
        print("\n❌ 报错啦：因为桌面上正打开着同名的 Excel 文件！请关闭 Excel 后重新运行代码。")