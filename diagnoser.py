import pandas as pd
import numpy as np

def generate_diagnostic_report(df_fi):
    """
    基于全新升级的财务分析体系(df_fi)，执行 CFO 级别的深度立体诊断。
    """
    # 严格提取 8 位纯数字的报告期列，完美避开所有中文说明列
    periods = sorted([str(c) for c in df_fi.columns if str(c).isdigit() and len(str(c)) == 8])
    
    if not periods:
        return "⚠️ 暂无数据可供诊断"
        
    latest_period = periods[-1]
    prev_period = periods[-2] if len(periods) > 1 else None

    # 工具函数：通过指标名称精准抓取浮点数
    def get_val(metric_name, period):
        try:
            val = df_fi.loc[df_fi['指标名称'] == metric_name, period].values[0]
            return float(val) if pd.notna(val) else None
        except:
            return None

    report = []
    report.append("=======================================================================")
    report.append(f" 🦅 首席财务官 (CFO) 深度诊断报告 | 报告期: {latest_period}")
    report.append("=======================================================================\n")

    # ==========================================
    # 模块一：护城河与造血测试
    # ==========================================
    report.append("【一、 护城河与造血能力测试】")
    gross_margin = get_val('毛利率', latest_period)
    ocf_to_np = get_val('净现比(利润含金量)', latest_period)
    
    # 1. 毛利率诊断（产品壁垒）
    if gross_margin is not None:
        if gross_margin > 0.4:
            report.append(f"  🟢 [强护城河] 毛利率高达 {gross_margin*100:.2f}%，产品具备较强溢价能力和市场壁垒。")
        elif gross_margin < 0.15:
            report.append(f"  🔴 [低端内卷] 毛利率仅为 {gross_margin*100:.2f}%，身处红海市场，利润空间极度微薄。")
        else:
            report.append(f"  🟡 [中等壁垒] 毛利率为 {gross_margin*100:.2f}%，处于制造业或常规商业标准区间。")

    # 2. 净现比诊断（利润真伪）
    if ocf_to_np is not None:
        if ocf_to_np < 0:
            report.append(f"  🔴 [严重失血] 净现比为负！企业账面有利润但现金流净流出，警惕“纸面富贵”及坏账暴雷风险！")
        elif ocf_to_np < 0.8:
            report.append(f"  🟡 [利润水分] 净现比仅为 {ocf_to_np:.2f}，利润未能有效转化为现金，存在一定的应收占款压力。")
        else:
            report.append(f"  🟢 [真金白银] 净现比高达 {ocf_to_np:.2f}，企业盈利质量极高，赚到的都是真钱。")

    # ==========================================
    # 模块二：生存底线与杠杆测试
    # ==========================================
    report.append("\n【二、 生存底线与债务杠杆测试】")
    debt_ratio = get_val('资产负债率', latest_period)
    current_ratio = get_val('流动比率', latest_period)
    int_debt_ratio = get_val('有息负债率', latest_period)
    
    if debt_ratio is not None and current_ratio is not None:
        # 交叉熔断规则：高负债 + 低流动性
        if debt_ratio > 0.65 and current_ratio < 1.0:
            report.append(f"  🚨 [熔断警报] 极度危险！资产负债率高达 {debt_ratio*100:.2f}% 且流动比率仅 {current_ratio:.2f}。企业短期偿债缺口巨大，面临极高的资金链断裂风险！")
        else:
            if debt_ratio > 0.6:
                report.append(f"  🟡 [杠杆偏高] 资产负债率为 {debt_ratio*100:.2f}%，整体债务负担较重。")
            else:
                report.append(f"  🟢 [杠杆健康] 资产负债率为 {debt_ratio*100:.2f}%，长期财务结构稳健。")
                
            if current_ratio >= 1.5:
                report.append(f"  🟢 [短期安全] 流动比率为 {current_ratio:.2f}，短期流动性充裕，无近期还款压力。")
            elif current_ratio < 1.0:
                report.append(f"  🔴 [短期承压] 流动比率低于1 ({current_ratio:.2f})，流动资产无法覆盖短期债务，需依赖借新还旧。")
                
    if int_debt_ratio is not None and int_debt_ratio > 0.3:
        report.append(f"  ⚠️ [刚性债务] 有息负债占总资产比例达 {int_debt_ratio*100:.2f}%，企业承担着较重的隐性利息吞噬压力。")

    # ==========================================
    # 模块三：商业模式与营运沉淀测试
    # ==========================================
    report.append("\n【三、 商业模式与资产沉淀测试】")
    ar_ratio = get_val('应收款项占比', latest_period)
    ccc = get_val('现金流转周期(CCC)', latest_period)
    
    if ar_ratio is not None:
        if ar_ratio > 0.3:
            report.append(f"  🔴 [弱势地位] 应收款项占总资产比重达 {ar_ratio*100:.2f}%！公司是典型的“垫资打工”模式，极度受制于下游客户。")
        elif ar_ratio < 0.1:
            report.append(f"  🟢 [强势地位] 应收款项占比仅 {ar_ratio*100:.2f}%，企业在产业链中话语权极强，基本现款现货。")
            
    if ccc is not None:
        if ccc < 0:
            report.append(f"  🏆 [类金融模式] 现金流转周期为 {ccc:.0f} 天（负数）。公司在占用上下游资金做生意（OPM），营运效率登峰造极。")
        elif ccc > 180:
            report.append(f"  🔴 [资金滞胀] 现金流转周期高达 {ccc:.0f} 天。资金在内部流转极慢，极大拖累了整体资本回报率。")

    # ==========================================
    # 模块四：成长陷阱与动能测试
    # ==========================================
    report.append("\n【四、 核心成长陷阱与动能评估】")
    rev_yoy = get_val('营业收入增长率', latest_period)
    np_yoy = get_val('净利润增长率', latest_period)
    rd_ratio = get_val('研发费用率', latest_period)
    
    if rev_yoy is not None and np_yoy is not None:
        if rev_yoy > 0.1 and np_yoy > 0.1 and np_yoy >= rev_yoy:
            report.append(f"  🚀 [高质量高增] 营收 (+{rev_yoy*100:.2f}%) 与净利润 (+{np_yoy*100:.2f}%) 双轮驱动，且利润增速快于营收，规模效应显现。")
        elif rev_yoy > 0 and np_yoy < 0:
            report.append(f"  🔴 [增收不增利] 营收增长 {rev_yoy*100:.2f}%，但净利润下滑 {np_yoy*100:.2f}%。陷入规模陷阱，建议排查价格战或控费失败。")
        elif rev_yoy < 0 and np_yoy < 0:
            report.append(f"  ⚠️ [全面衰退] 营收与利润双双萎缩，面临严峻的业务萎缩挑战。")

    if rd_ratio is not None:
        if rd_ratio > 0.08:
            report.append(f"  🔬 [科技驱动] 研发费用率高达 {rd_ratio*100:.2f}%，企业极度注重技术创新与未来蓄能。")
        elif rd_ratio > 0:
            report.append(f"  ⚙️ [常规投入] 研发费用率为 {rd_ratio*100:.2f}%，处于常规水平。")

    # ==========================================
    # 模块五：杜邦全景智能归因
    # ==========================================
    report.append("\n【五、 杜邦核心指标穿透归因】")
    if prev_period:
        roe_curr = get_val('净资产收益率(ROE)', latest_period)
        roe_prev = get_val('净资产收益率(ROE)', prev_period)
        
        if roe_curr is not None and roe_prev is not None:
            roe_diff = roe_curr - roe_prev
            trend = "上升" if roe_diff > 0 else "下降"
            
            report.append(f"  ▶ 本期核心 ROE 为 {roe_curr*100:.2f}%，较上一期 {trend} 了 {abs(roe_diff)*100:.2f} 个百分点。")
            
            factors = ['【杜邦】净利率', '【杜邦】总资产周转率', '【杜邦】权益乘数']
            names = ['净利率 (企业盈利空间)', '总资产周转率 (企业营运效率)', '权益乘数 (企业财务杠杆)']
            changes = {}
            
            for f_key, n_key in zip(factors, names):
                curr_val = get_val(f_key, latest_period)
                prev_val = get_val(f_key, prev_period)
                if curr_val is not None and prev_val is not None and prev_val != 0:
                    pct_change = (curr_val - prev_val) / abs(prev_val)
                    changes[n_key] = pct_change
            
            if changes:
                sorted_changes = sorted(changes.items(), key=lambda x: x[1], reverse=True)
                if roe_diff > 0:
                    driver = sorted_changes[0] 
                    report.append(f"  💡 归因定性：驱动 ROE 增长的第一引擎是【{driver[0]}】，较上期提升了 {driver[1]*100:.2f}%。")
                    if sorted_changes[-1][1] < 0:
                        report.append(f"  （注：尽管 ROE 上升，但【{sorted_changes[-1][0]}】有所恶化，需引起管理层注意。）")
                else:
                    dragger = sorted_changes[-1] 
                    report.append(f"  💡 归因定性：拖累 ROE 崩盘的头号元凶是【{dragger[0]}】，较上期恶化了 {abs(dragger[1])*100:.2f}%！")
    else:
        report.append("  ℹ️ 缺少对比期历史数据，无法执行杜邦跨期归因运算。")
        
    report_text = "\n".join(report)
    return report_text