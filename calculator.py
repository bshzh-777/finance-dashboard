import pandas as pd
import numpy as np

def get_yoy_period(period):
    """获取同比周期（去年同期）"""
    year = int(period[:4])
    return f"{year-1}{period[4:]}"

def get_avg(curr_val, prev_val):
    """计算跨期平均值，若无上期数据(或为0/NaN)则回退至当期期末值"""
    if pd.isna(prev_val) or prev_val == 0:
        return curr_val
    return (curr_val + prev_val) / 2.0

def calculate_financial_indicators(bs_df, is_df, cf_df, api_df):
    raw_cols = set(bs_df.columns) | set(is_df.columns) | set(cf_df.columns)
    all_periods = sorted([c for c in raw_cols if isinstance(c, str) and c.isdigit() and len(c) == 8])
    
    # 按照你提供的专业财务分析框架重新编排：增加“指标说明”维度
    indicators_structure = [
        # 一、 结构与占比 (Structural Analysis)
        ("一、结构与占比", "ca_ratio", "流动资产占比", "流动资产 / 总资产", "衡量资产的整体流动性及短期变现能力"),
        ("一、结构与占比", "inv_ratio", "存货占比", "存货 / 总资产", "反映资产沉淀在存货中的比例，过高易带来资产减值风险"),
        ("一、结构与占比", "ar_ratio", "应收款项占比", "(应收账款+应收票据+应收款项融资) / 总资产", "反映企业对下游客户的占款情况及坏账风险敞口"),
        ("一、结构与占比", "fa_ratio", "固定资产占比", "(固定资产+在建工程) / 总资产", "衡量企业的资产模式（重资产模式 vs 轻资产模式）"),
        ("一、结构与占比", "liab_ratio", "资产负债率", "总负债 / 总资产", "核心财务杠杆指标，评估企业长期偿债与破产风险"),
        ("一、结构与占比", "cur_liab_ratio", "流动负债占比", "流动负债 / 总负债", "反映债务的期限结构，过高意味着短期集中还款压力极大"),
        ("一、结构与占比", "equity_mult", "权益乘数", "总资产 / 所有者权益", "杜邦分析核心杠杆乘数，反映股东权益的资金放大倍数"),
        ("一、结构与占比", "sell_exp_ratio", "销售费用率", "销售费用 / 营业收入", "衡量企业获客成本与前端营销效率"),
        ("一、结构与占比", "admin_exp_ratio", "管理费用率", "管理费用 / 营业收入", "衡量企业日常行政管理与中后台组织运营效率"),
        ("一、结构与占比", "rd_exp_ratio", "研发费用率", "研发费用 / 营业收入", "反映企业对技术创新的投入力度及构筑核心竞争力的决心"),

        # 二、 盈利能力 (Profitability)
        ("二、盈利能力", "gross_margin", "毛利率", "（营业收入 - 营业成本）/ 营业收入", "产品基础获利空间，直接体现产品溢价能力与产业护城河"),
        ("二、盈利能力", "op_margin", "营业利润率", "营业利润 / 营业收入", "扣除三费等期间费用后的核心主业真实盈利能力"),
        ("二、盈利能力", "net_margin", "净利率", "净利润 / 营业收入", "经过所有成本、费用、税收洗礼后，最终留存的纯利润比例"),
        ("二、盈利能力", "roa", "总资产报酬率(ROA)", "净利润 / 平均总资产", "衡量企业利用全部资产（含负债借来的钱）赚取利润的绝对效率"),
        ("二、盈利能力", "roe", "净资产收益率(ROE)", "归母净利润 / 平均归母净资产", "巴菲特最看重的指标，衡量大股东投入资本的最终实质回报率"),
        ("二、盈利能力", "ebit_margin", "EBIT利润率", "息税前利润 / 营业收入", "剔除资本结构（利息）和税收政策影响，用于同行之间的纯粹业务对比"),
        ("二、盈利能力", "roic", "投入资本回报率(ROIC)", "税后经营利润(NOPAT) / 投入资本", "价值投资的核心，衡量企业对实际投入的带息资本的造血利用率"),

        # 三、 营运效率 (Operational Efficiency)
        ("三、营运效率", "asset_turn", "总资产周转率", "营业收入 / 平均总资产", "企业整体资产的流转速度，体现管理层驱动资产周转的功力"),
        ("三、营运效率", "inv_turn", "存货周转率", "营业成本 / 平均存货", "存货转化为销售成本的次数，越高说明产品越畅销、库存积压少"),
        ("三、营运效率", "ar_turn", "应收账款周转率", "营业收入 / 平均应收账款", "货款收回的次数，反映企业在产业链中的话语权与强势地位"),
        ("三、营运效率", "ccc", "现金流转周期(CCC)", "存货天数 + 应收天数 - 应付天数", "完成一轮“购-产-销-回款”所需垫付现金的净天数，越短资金效率越高"),

        # 四、 偿债与风险 (Solvency & Risk)
        ("四、偿债与风险", "current_ratio", "流动比率", "流动资产 / 流动负债", "短期偿债能力基础保障指标，通常认为 2.0 以上较为健康"),
        ("四、偿债与风险", "quick_ratio", "速动比率", "（流动资产 - 存货）/ 流动负债", "剔除极难变现的存货后，最真实的短期偿债底线，通常认为 > 1.0 较安全"),
        ("四、偿债与风险", "int_cover", "利息保障倍数", "EBIT / 利息费用", "衡量企业经营利润支付债务利息的安全垫，防范突发性债务违约"),
        ("四、偿债与风险", "cash_to_liab", "现金负债比", "经营现金流净额 / 总负债", "最硬核的偿债指标，衡量企业直接用自身造血的现金流偿还全部债务的能力"),
        ("四、偿债与风险", "int_debt_ratio", "有息负债率", "有息负债 / 总资产", "剔除无息应付账款等良性占款后，企业的真实刚性杠杆水平"),

        # 五、 成长能力 (Growth)
        ("五、成长能力", "rev_yoy", "营业收入增长率", "（本期营业 - 上期营业）/ 上期营业", "企业商业版图与市场规模扩张的绝对先导指标"),
        ("五、成长能力", "np_yoy", "净利润增长率", "（本期净利润 - 上期净利润）/ 上期净利润", "企业盈利扩张的速度，如远低于营收增速则可能陷入“增收不增利”的泥潭"),
        ("五、成长能力", "asset_yoy", "总资产增长率", "（本期总资产 - 上期总资产）/ 上期总资产", "反映企业整体资产规模与底盘的扩张态势"),
        ("五、成长能力", "eqt_yoy", "净资产增长率", "（本期净资产 - 上期净资产）/ 上期净资产", "反映股东真实权益与家底的内生增长或外延增厚速度"),

        # 六、 现金流质量 (Cash Flow Quality)
        ("六、现金流质量", "ocf_to_np", "净现比(利润含金量)", "经营现金流净额 / 净利润", "终极验真指标：衡量每1元账面利润背后，到底收回了多少真金白银"),
        ("六、现金流质量", "cash_to_rev", "收现比", "销售收到的现金 / 营业收入", "衡量销售端回款效率，判断财报上的营收是否只是收不回来的白条"),
        ("六、现金流质量", "fcf", "企业自由现金流(FCF)", "经营现金流净额 - 资本性支出", "企业扣除维持日常经营所需资本后，能供股东和债权人自由支配的纯粹现金净额"),

        # 七、 杜邦拆解核心 (DuPont Analysis)
        ("七、杜邦核心拆解", "dp_net_margin", "【杜邦】净利率", "净利润 / 营业收入", "杜邦因子 1：反映企业的商业模式与产品护城河深度"),
        ("七、杜邦核心拆解", "dp_asset_turn", "【杜邦】总资产周转率", "营业收入 / 平均总资产", "杜邦因子 2：反映企业的营运管理效率与资产周转快慢"),
        ("七、杜邦核心拆解", "dp_eqt_mult", "【杜邦】权益乘数", "平均总资产 / 平均归母净资产", "杜邦因子 3：反映企业的财务杠杆运用激进程度"),
    ]
    
    def safe_div(a, b):
        if pd.isna(a) or pd.isna(b) or b == 0: return np.nan
        return a / b

    def safe_extract_numeric(df, period):
        if period not in df.columns: return {}
        s = df[period]
        return pd.to_numeric(s, errors='coerce').fillna(0).to_dict()

    d_all = {}
    for period in all_periods:
        d = {}
        # 通过 fillna(0) 严防缺失键导致计算抛错
        d.update(safe_extract_numeric(bs_df, period))
        d.update(safe_extract_numeric(is_df, period))
        d.update(safe_extract_numeric(cf_df, period))
        
        # ================================
        # 核心数据的容错提取（防止因缺失而失真）
        # ================================
        # 1. 营收与成本 (如果营业收入缺失，尝试用营业总收入顶替)
        rev = d.get("营业收入", d.get("营业总收入", np.nan))
        cost = d.get("减:营业成本", d.get("营业成本", d.get("营业总成本", 0)))
        
        sell_exp = d.get("减:销售费用", 0)
        admin_exp = d.get("减:管理费用", 0)
        rd_exp = d.get("研发费用", 0)
        
        op_profit = d.get("营业利润", np.nan)
        total_profit = d.get("利润总额", np.nan)
        # ROE等涉股东指标，严格使用归母净利；涉及整体使用总净利
        np_attr = d.get("净利润(不含少数股东损益)", np.nan)
        np_total = d.get("净利润(含少数股东损益)", d.get("净利润", np_attr))
        
        # 2. 资产负债表 
        total_assets = d.get("资产总计", np.nan)
        cur_assets = d.get("流动资产合计", np.nan)
        total_liab = d.get("负债合计", np.nan)
        cur_liab = d.get("流动负债合计", np.nan)
        total_eqt_attr = d.get("股东权益合计(不含少数股东权益)", np.nan)
        total_eqt_all = d.get("股东权益合计(含少数股东权益)", np.nan)
        
        # 资产细项容错合并
        money_cap = d.get("货币资金", 0)
        inventories = d.get("存货", 0)
        # 应收大类合并
        ar_total = d.get("应收账款", 0) + d.get("应收票据", 0) + d.get("应收款项融资", 0)
        ap_total = d.get("应付账款", 0) + d.get("应付票据", 0)
        fixed_assets_sum = d.get("固定资产", 0) + d.get("在建工程", 0)
        
        # 有息负债核算
        st_borr = d.get("短期借款", 0)
        lt_borr = d.get("长期借款", 0)
        bond_pay = d.get("应付债券", 0)
        nc_due_1y = d.get("一年内到期的非流动负债", 0)
        interest_debt = st_borr + lt_borr + bond_pay + nc_due_1y
        
        # 3. 现金流与 EBIT
        int_exp = d.get("财务费用:利息费用", d.get("减:利息支出", 0))
        ebit = total_profit + int_exp if pd.notna(total_profit) else np.nan
        
        income_tax = d.get("所得税费用", 0)
        tax_rate = safe_div(income_tax, total_profit) if total_profit and total_profit > 0 else 0.25
        tax_rate = max(0, min(tax_rate, 0.5)) 
        nopat = ebit * (1 - tax_rate) if pd.notna(ebit) else np.nan
        
        invested_capital = total_assets - (cur_liab - st_borr - nc_due_1y)
        
        ocf = d.get("经营活动产生的现金流量净额", np.nan)
        capex = d.get("购建固定资产、无形资产和其他长期资产支付的现金", 0)
        fcf = ocf - capex if pd.notna(ocf) else np.nan
        cash_sales = d.get("销售商品、提供劳务收到的现金", np.nan)

        # 保存本期基础数据以供计算均值和比率
        curr_cache = {
            'rev': rev, 'np_attr': np_attr, 'np_total': np_total, 
            'assets': total_assets, 'eqt_attr': total_eqt_attr, 'eqt_total': total_eqt_all,
            'ar': ar_total, 'inv': inventories, 'ap': ap_total, 'cost': cost,
            
            # --- 一、 结构占比 ---
            'ca_ratio': safe_div(cur_assets, total_assets),
            'inv_ratio': safe_div(inventories, total_assets),
            'ar_ratio': safe_div(ar_total, total_assets),
            'fa_ratio': safe_div(fixed_assets_sum, total_assets),
            'liab_ratio': safe_div(total_liab, total_assets),
            'cur_liab_ratio': safe_div(cur_liab, total_liab),
            'sell_exp_ratio': safe_div(sell_exp, rev),
            'admin_exp_ratio': safe_div(admin_exp, rev),
            'rd_exp_ratio': safe_div(rd_exp, rev),
            
            # --- 二、 盈利能力直算项 ---
            'gross_margin': safe_div(rev - cost, rev),
            'op_margin': safe_div(op_profit, rev),
            'net_margin': safe_div(np_total, rev),
            'ebit_margin': safe_div(ebit, rev),
            
            # --- 四、 偿债风险直算项 ---
            'current_ratio': safe_div(cur_assets, cur_liab),
            'quick_ratio': safe_div(cur_assets - inventories, cur_liab),
            'int_cover': safe_div(ebit, int_exp),
            'cash_to_liab': safe_div(ocf, total_liab),
            'int_debt_ratio': safe_div(interest_debt, total_assets),
            
            # --- 六、 现金流质量直算项 ---
            'ocf_to_np': safe_div(ocf, np_total),
            'cash_to_rev': safe_div(cash_sales, rev),
            'fcf': fcf,
            
            'nopat': nopat,
            'invested_capital': invested_capital
        }
        d_all[period] = curr_cache

    # ================================
    # 第二阶段：计算需要跨期平均值和同比 YoY 的高级指标
    # ================================
    for period in all_periods:
        prev_p = get_yoy_period(period)
        curr_d = d_all[period]
        prev_d = d_all.get(prev_p, {})

        # 智能提取跨期平均值
        avg_assets = get_avg(curr_d.get('assets', 0), prev_d.get('assets', 0))
        avg_eqt_attr = get_avg(curr_d.get('eqt_attr', 0), prev_d.get('eqt_attr', 0))
        avg_ar = get_avg(curr_d.get('ar', 0), prev_d.get('ar', 0))
        avg_inv = get_avg(curr_d.get('inv', 0), prev_d.get('inv', 0))
        avg_ap = get_avg(curr_d.get('ap', 0), prev_d.get('ap', 0))

        # --- 补全平均值相关计算 ---
        curr_d['equity_mult'] = safe_div(avg_assets, avg_eqt_attr)
        curr_d['dp_eqt_mult'] = curr_d['equity_mult'] # 杜邦共用
        
        curr_d['roa'] = safe_div(curr_d.get('np_total', 0), avg_assets)
        curr_d['roe'] = safe_div(curr_d.get('np_attr', 0), avg_eqt_attr)
        curr_d['roic'] = safe_div(curr_d.get('nopat', 0), curr_d.get('invested_capital', 0))
        
        curr_d['asset_turn'] = safe_div(curr_d.get('rev', 0), avg_assets)
        curr_d['dp_asset_turn'] = curr_d['asset_turn'] # 杜邦共用
        curr_d['dp_net_margin'] = curr_d['net_margin'] # 杜邦共用
        
        # 营运周转天数
        curr_d['inv_turn'] = safe_div(curr_d.get('cost', 0), avg_inv)
        inv_days = safe_div(365, curr_d.get('inv_turn', np.nan))
        
        curr_d['ar_turn'] = safe_div(curr_d.get('rev', 0), avg_ar)
        ar_days = safe_div(365, curr_d.get('ar_turn', np.nan))
        
        ap_turn = safe_div(curr_d.get('cost', 0), avg_ap)
        ap_days = safe_div(365, ap_turn)
        
        curr_d['ccc'] = inv_days + ar_days - ap_days if pd.notna(inv_days) and pd.notna(ar_days) and pd.notna(ap_days) else np.nan

        # --- 同比 YoY 计算 ---
        def calc_yoy(base_key):
            curr_v = curr_d.get(base_key, np.nan)
            prev_v = prev_d.get(base_key, np.nan)
            if pd.notna(curr_v) and pd.notna(prev_v) and prev_v != 0:
                return (curr_v - prev_v) / abs(prev_v)
            return np.nan

        curr_d['rev_yoy'] = calc_yoy('rev')
        curr_d['np_yoy'] = calc_yoy('np_total')
        curr_d['asset_yoy'] = calc_yoy('assets')
        curr_d['eqt_yoy'] = calc_yoy('eqt_attr')

    # 组装最终结果，包含指标说明
    result_list = []
    for module_name, eng_key, zh_name, formula, desc in indicators_structure:
        row_data = {"所属模块": module_name, "指标名称": zh_name, "指标业务说明": desc, "计算公式": formula}
        for period in all_periods:
            row_data[period] = d_all[period].get(eng_key, np.nan)
        result_list.append(row_data)

    return pd.DataFrame(result_list)