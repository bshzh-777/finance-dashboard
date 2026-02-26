import pandas as pd
# 新增：把全局配置对象导入进来
from config import APP_CONFIG
from fetcher import (
    get_and_process_balancesheet,
    get_and_process_income,
    get_and_process_cashflow,
    get_fina_indicator_api,
)
from calculator import calculate_financial_indicators
from exporter import save_to_excel
from diagnoser import generate_diagnostic_report
from peer_compare import fetch_company_indicators, build_two_company_comparison

# =======================================================
# 🎯 快捷配置区：以后你只需要在这里修改代码和年份！
# =======================================================
TARGET_TS_CODE = '600159.SH'   # 主要公司：在这里修改你要查询的股票代码
COMPARE_TS_CODE = ''           # 可比公司：如 '000858.SZ'，留空则不做公司间比较
TARGET_YEARS = ['2021', '2022', '2023', '2024', '2025', '2026']  # 年份区间
# =======================================================


if __name__ == "__main__":
    # 第一步：把上面的快捷配置，覆盖到系统的全局配置中（主要公司）
    APP_CONFIG.ts_code = TARGET_TS_CODE
    APP_CONFIG.years = TARGET_YEARS

    print(f"🚀 开始执行 [{TARGET_TS_CODE}] 的三大报表整合及API抓取任务...")

    # 1. 采购部：拉取主要公司数据
    df_bs = get_and_process_balancesheet()
    df_is = get_and_process_income()
    df_cf = get_and_process_cashflow()
    df_api = get_fina_indicator_api()

    # 2. 财务部：计算主要公司指标
    df_fi = pd.DataFrame()
    diagnostic_text = ""

    if not df_bs.empty and not df_is.empty and not df_cf.empty:
        print("\n📊 正在执行手工财务指标计算与交叉验证...")
        df_fi = calculate_financial_indicators(df_bs, df_is, df_cf, df_api)

        # ===============================================
        # 3. 诊断部：出具主要公司专家诊断报告
        # ===============================================
        print("\n" + "=" * 50)
        print("正在进行智能诊断，请稍候...")
        diagnostic_text = generate_diagnostic_report(df_fi)
        print(diagnostic_text)
        print("=" * 50 + "\n")

    else:
        print("\n⚠️ 警告：三大报表未全部聚齐，跳过手工指标计算模块。")

    # 4. 出餐部：导出主要公司 Excel（无论是否有可比公司，都先导出单公司完整报告）
    save_to_excel(df_bs, df_is, df_cf, df_api, df_fi, diagnostic_text)

    # 5. （可选）如设置了可比公司，则追加执行公司间财务指标比较分析
    if COMPARE_TS_CODE:
        print(f"\n🔁 检测到已设置可比公司 [{COMPARE_TS_CODE}]，开始执行公司间财务指标对比分析...")

        # 使用独立的工具函数拉取并计算可比公司指标（不会污染 APP_CONFIG 的最终状态）
        years_int = [int(y) for y in TARGET_YEARS]
        peer_df_fi = fetch_company_indicators(COMPARE_TS_CODE, years_int)

        if peer_df_fi.empty or df_fi.empty:
            print("⚠️ 无法完成公司间比较：主要公司或可比公司的指标数据为空。")
        else:
            compare_df = build_two_company_comparison(
                df_fi,
                peer_df_fi,
                TARGET_TS_CODE,
                COMPARE_TS_CODE,
            )

            # 选取最新一期进行横截面比较
            periods = sorted(compare_df["期间"].unique().tolist())
            latest_period = periods[-1]
            print(f"\n📌 最新报告期 [{latest_period}] 关键财务指标横向对比：\n")

            latest_df = compare_df[compare_df["期间"] == latest_period]
            pivot = latest_df.pivot_table(
                index="指标名称",
                columns="公司",
                values="数值",
            )

            # 控制打印长度，方便在命令行查看
            with pd.option_context("display.max_rows", 40, "display.max_columns", 3):
                print(pivot)

            print("\n✅ 公司间财务指标比较分析已在终端打印完毕。")