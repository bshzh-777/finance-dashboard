import streamlit as st
import pandas as pd
from config import APP_CONFIG
from fetcher import get_and_process_balancesheet, get_and_process_income, get_and_process_cashflow, get_fina_indicator_api
from calculator import calculate_financial_indicators
from diagnoser import generate_diagnostic_report
from peer_compare import fetch_company_indicators, build_two_company_comparison

# 1. 设置网页的标题和布局
st.set_page_config(page_title="AI 财务智能诊断大屏", page_icon="💡", layout="wide")

# 2. 侧边栏：用户输入区
st.sidebar.title("⚙️ 诊断参数配置")
st.sidebar.markdown("请在下方输入参数，点击开始诊断。")

# 主要公司 + 可比公司（可选）
ts_code_input = st.sidebar.text_input("主要公司股票代码 (如 600519.SH)", value="600519.SH")
peer_ts_code_input = st.sidebar.text_input("可比公司股票代码（可留空，如 000858.SZ）", value="")
start_year = st.sidebar.number_input("起始年份", min_value=2010, max_value=2030, value=2021, step=1)
end_year = st.sidebar.number_input("结束年份", min_value=2010, max_value=2030, value=2026, step=1)

# 3. 核心触发按钮
if st.sidebar.button("🚀 开始一键智能体检", type="primary"):
    if start_year > end_year:
        st.sidebar.error("起始年份不能大于结束年份！")
    else:
        # 动态将用户网页上填的值，覆盖到后台的大脑配置中（主要公司）
        APP_CONFIG.ts_code = ts_code_input
        APP_CONFIG.years = [str(y) for y in range(int(start_year), int(end_year) + 1)]

        st.title(f"📊 {ts_code_input} 财务健康度大屏")
        
        # 4. 执行后台任务，并展示超酷的加载动画
        with st.status("正在执行深度财务体检...", expanded=True) as status:
            st.write("📥 正在向 Tushare 采购底层三大报表数据...")
            df_bs = get_and_process_balancesheet()
            df_is = get_and_process_income()
            df_cf = get_and_process_cashflow()
            df_api = get_fina_indicator_api()
            
            if df_bs.empty or df_is.empty or df_cf.empty:
                status.update(label="体检失败", state="error", expanded=False)
                st.error("获取数据失败！请检查股票代码是否正确（记得带 .SH 或 .SZ 后缀），或者稍后再试。")
                st.stop()
                
            st.write("🧮 财务部正在交叉计算所有的分析指标...")
            df_fi = calculate_financial_indicators(df_bs, df_is, df_cf, df_api)
            
            st.write("🧠 专家规则引擎正在审视红线并撰写报告...")
            diagnostic_text = generate_diagnostic_report(df_fi)
            
            status.update(label="体检圆满完成！", state="complete", expanded=False)

        # 5. 网页前端排版展示 (使用 Tab 标签页切换)
        tab1, tab2, tab3, tab4 = st.tabs([
            "📝 专家诊断结论",
            "📈 可视化仪表盘",
            "🧮 财务指标明细清单",
            "🏭 同行业可比分析（可选可比公司）",
        ])

        # Tab 1: 文字诊断报告
        with tab1:
            st.markdown("### 🤖 系统智能诊断结论")
            # 简单的文本转换，让终端纯文本在 Markdown 网页里更好看
            fmt_text = diagnostic_text.replace("=====================================================", "---").replace('\n', '\n\n')
            st.info(fmt_text)

        # Tab 2: 图表大屏
        with tab2:
            st.markdown("### 📈 核心基本面走势")
            # 准备图表数据（把列名里的年份提取出来，作为横坐标）
            chart_cols = [c for c in df_fi.columns if c.isdigit()]
            df_plot = df_fi.set_index('指标名称')[chart_cols].T
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**1. 营收与净利润增速 (YoY)**")
                if '营业收入增长率' in df_plot and '净利润增长率' in df_plot:
                    st.line_chart(df_plot[['营业收入增长率', '净利润增长率']])
                    
                st.markdown("**2. 核心资产回报率**")
                if '净资产收益率(ROE)' in df_plot and '总资产报酬率(ROA)' in df_plot:
                    st.bar_chart(df_plot[['净资产收益率(ROE)', '总资产报酬率(ROA)']])

            with col2:
                st.markdown("**3. 盈利能力漏斗 (利润率)**")
                if '毛利率' in df_plot and '营业利润率' in df_plot and '净利率' in df_plot:
                    st.line_chart(df_plot[['毛利率', '营业利润率', '净利率']])
                    
                st.markdown("**4. 债务底线监控**")
                if '资产负债率' in df_plot:
                    st.area_chart(df_plot[['资产负债率']], color="#ff6666")

        # Tab 3: 表格数据
        with tab3:
            st.markdown("### 🧾 结构化财务分析指标字典")
            st.dataframe(df_fi, use_container_width=True, height=600)

        # Tab 4: 同行业可比分析（任意两家公司；可比公司可为空）
        with tab4:
            st.markdown("### 🏭 同一维度财务指标对比分析")
            if not peer_ts_code_input.strip():
                st.info("当前未设置可比公司，请在左侧输入“可比公司股票代码”后重新点击体检按钮，即可查看两家公司对比。")
            else:
                st.markdown(
                    f"本模块以 **{ts_code_input}** 作为主要公司，"
                    f"**{peer_ts_code_input}** 作为可比公司，使用与主分析相同口径的财务指标进行对比。"
                )

                years_used = [int(y) for y in APP_CONFIG.years]

                with st.spinner("正在获取两家公司的财务指标，请稍候..."):
                    main_df = df_fi
                    peer_df = fetch_company_indicators(peer_ts_code_input, years_used)

                if peer_df.empty or main_df.empty:
                    st.error("获取主要公司或可比公司的数据失败，请检查股票代码或稍后重试。")
                else:
                    compare_df = build_two_company_comparison(
                        main_df,
                        peer_df,
                        ts_code_input,
                        peer_ts_code_input,
                    )

                    # 可选指标列表 = 两家公司共同拥有的指标名称集合
                    all_inds = sorted(
                        set(compare_df["指标名称"].unique().tolist())
                    )

                    # 预设一组常用指标，若存在则默认选中
                    default_inds = [
                        "净资产收益率(ROE)",
                        "总资产报酬率(ROA)",
                        "毛利率",
                        "净利率",
                        "资产负债率",
                    ]
                    default_inds = [i for i in default_inds if i in all_inds]

                    selected_inds = st.multiselect(
                        "请选择要对比的财务指标（可多选）",
                        options=all_inds,
                        default=default_inds or all_inds[:5],
                    )

                    if not selected_inds:
                        st.info("请至少选择一个指标进行对比。")
                    else:
                        # 选中指标的长表
                        df_sel = compare_df[compare_df["指标名称"].isin(selected_inds)]

                        # 将期间排序，保证横轴从早到晚
                        period_order = sorted(df_sel["期间"].unique().tolist())

                        for ind in selected_inds:
                            st.markdown(f"#### 📌 指标：{ind}")
                            df_ind = df_sel[df_sel["指标名称"] == ind].copy()

                            # 透视为：index=期间, columns=公司, values=数值
                            pivot_df = (
                                df_ind.pivot_table(
                                    index="期间",
                                    columns="公司",
                                    values="数值",
                                )
                                .reindex(period_order)
                            )

                            st.line_chart(pivot_df)