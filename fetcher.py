import tushare as ts
import pandas as pd
from config import APP_CONFIG
from mappings import FIELD_MAPPINGS

# 只有真正需要获取数据时，才进行网络初始化
ts.set_token(APP_CONFIG.ts_token)
pro = ts.pro_api()

def get_and_process_balancesheet():
    dfs = []
    print("\n--- 正在拉取 资产负债表 数据 ---")
    
    fields = FIELD_MAPPINGS["balance_sheet"]["fields"]
    zh_map = FIELD_MAPPINGS["balance_sheet"]["zh_map"]
    
    for period in APP_CONFIG.quarters:
        try:
            df = pro.balancesheet(ts_code=APP_CONFIG.ts_code, period=period, report_type=APP_CONFIG.report_types[0], fields=",".join(fields))
            if not df.empty:
                df = df.drop_duplicates(subset=['end_date'], keep='first')
                dfs.append(df)
        except Exception as e: 
            print(f"  × {period} 获取失败: {e}")
        
    if not dfs: return pd.DataFrame()
    df_all = pd.concat(dfs, ignore_index=True).sort_values(by='end_date')
    for col in fields:
        if col not in df_all.columns: df_all[col] = 0
    df_all = df_all[fields]
    num_cols = [c for c in df_all.columns if c not in ["ts_code", "ann_date", "f_ann_date", "end_date", "report_type", "comp_type", "end_type", "update_flag"]]
    df_all[num_cols] = df_all[num_cols].apply(pd.to_numeric, errors='coerce').fillna(0)

    val_map = {}
    for _, row in df_all.iterrows():
        year = row['end_date']
        
        # 流动资产加总
        cur_assets_sum = row[['money_cap', 'sett_rsrv', 'loanto_oth_bank_fi', 'trad_asset', 'deriv_assets', 'notes_receiv', 'receiv_financing', 'accounts_receiv', 'prepayment', 'premium_receiv', 'reinsur_receiv', 'reinsur_res_receiv', 'oth_rcv_total', 'pur_resale_fa', 'inventories', 'contract_assets', 'hfs_assets', 'amor_exp', 'nca_within_1y', 'oth_cur_assets']].sum()
        
        # 非流动资产加总 (已更新为 fix_assets_total)
        nca_assets_sum = row[['decr_in_disbur', 'fa_avail_for_sale', 'htm_invest', 'lt_rec', 'lt_eqt_invest', 'oth_eq_invest', 'invest_real_estate', 'fix_assets_total', 'cip_total', 'const_materials', 'produc_bio_assets', 'oil_and_gas_assets', 'use_right_assets', 'intan_assets', 'r_and_d', 'goodwill', 'lt_amor_exp', 'defer_tax_assets', 'oth_illiq_fin_assets', 'oth_nca']].sum()
        
        # 流动负债加总
        cur_liab_sum = row[['st_borr', 'cb_borr', 'depos_ib_deposits', 'loan_oth_bank', 'trading_fl', 'deriv_liab', 'notes_payable', 'acct_payable', 'adv_receipts', 'contract_liab', 'sold_for_repur_fa', 'comm_payable', 'payroll_payable', 'taxes_payable', 'oth_pay_total', 'hfs_sales', 'acc_exp', 'deferred_inc', 'st_bonds_payable', 'payable_to_reinsurer', 'rsrv_insur_cont', 'acting_trading_sec', 'acting_uw_sec', 'non_cur_liab_due_1y', 'oth_cur_liab']].sum()
        
        # 非流动负债加总 (已更新为 long_pay_total)
        ncl_sum = row[['lt_borr', 'bond_payable', 'lease_liab', 'long_pay_total', 'lt_payroll_payable', 'specific_payables', 'estimated_liab', 'defer_tax_liab', 'defer_inc_non_cur_liab', 'oth_ncl']].sum()
        
        eqt_sum = row[['total_share', 'oth_eqt_tools', 'cap_rese', 'oth_comp_income', 'special_rese', 'surplus_rese', 'ordin_risk_reser', 'undistr_porfit']].sum() - row['treasury_share']
        
        diffs = [
            ("明细汇总比对：流动资产", cur_assets_sum - row['total_cur_assets']),
            ("明细汇总比对：非流动资产", nca_assets_sum - row['total_nca']),
            ("结构比对：资产总计", row['total_cur_assets'] + row['total_nca'] - row['total_assets']),
            ("明细汇总比对：流动负债", cur_liab_sum - row['total_cur_liab']),
            ("明细汇总比对：非流动负债", ncl_sum - row['total_ncl']),
            ("结构比对：负债合计", row['total_cur_liab'] + row['total_ncl'] - row['total_liab']),
            ("明细汇总比对：归母所有者权益", eqt_sum - row['total_hldr_eqy_exc_min_int']),
            ("结构比对：负债和所有者权益", row['total_liab'] + row['total_hldr_eqy_inc_min_int'] - row['total_liab_hldr_eqy']),
            ("会计恒等式比对：资产=负债+权益", row['total_liab_hldr_eqy'] - row['total_assets'])
        ]
        msgs = [f"[{name}]差{d:.0f}" for name, d in diffs if abs(d) > 1.0]
        val_map[year] = "; ".join(msgs) if msgs else "✅ 平衡无误"

    df_t = df_all.set_index('end_date').T
    df_t.index = df_t.index.map(lambda x: zh_map.get(x, x))
    
    if zh_map['update_flag'] in df_t.index:
        for year in val_map:
            if year in df_t.columns:
                df_t.at[zh_map['update_flag'], year] = val_map[year]
    return df_t

def get_and_process_income():
    dfs = []
    print("\n--- 正在拉取 利润表 数据 ---")
    
    fields = FIELD_MAPPINGS["income_statement"]["fields"]
    zh_map = FIELD_MAPPINGS["income_statement"]["zh_map"]
    
    for period in APP_CONFIG.quarters:
        try:
            df = pro.income(ts_code=APP_CONFIG.ts_code, period=period, report_type=APP_CONFIG.report_types[0], fields=",".join(fields))
            if not df.empty:
                df = df.drop_duplicates(subset=['end_date'], keep='first')
                dfs.append(df)
        except Exception as e: 
            print(f"  × {period} 获取失败: {e}")
            
    if not dfs: return pd.DataFrame()
    df_all = pd.concat(dfs, ignore_index=True).sort_values(by='end_date')
    for col in fields:
        if col not in df_all.columns: df_all[col] = 0
    df_all = df_all[fields]
    num_cols = [c for c in df_all.columns if c not in ["ts_code", "ann_date", "f_ann_date", "end_date", "report_type", "comp_type", "end_type", "update_flag"]]
    df_all[num_cols] = df_all[num_cols].apply(pd.to_numeric, errors='coerce').fillna(0)

    val_map = {}
    for _, row in df_all.iterrows():
        year = row['end_date']
        diffs = [
            ("利润总额逻辑", (row['operate_profit'] + row['non_oper_income'] - row['non_oper_exp']) - row['total_profit']),
            ("净利润逻辑", (row['total_profit'] - row['income_tax']) - row['n_income']),
            ("综合收益逻辑", (row['n_income'] + row['oth_compr_income']) - row['t_compr_income']),
            ("少数股东损益逻辑", (row['n_income_attr_p'] + row['minority_gain']) - row['n_income'])
        ]
        msgs = [f"[{name}]差{d:.0f}" for name, d in diffs if abs(d) > 1.0]
        val_map[year] = "; ".join(msgs) if msgs else "✅ 平衡无误"

    df_t = df_all.set_index('end_date').T 
    df_t.index = df_t.index.map(lambda x: zh_map.get(x, x))
    
    if zh_map['update_flag'] in df_t.index:
        for year in val_map:
            if year in df_t.columns:
                df_t.at[zh_map['update_flag'], year] = val_map[year]
    return df_t

def get_and_process_cashflow():
    dfs = []
    print("\n--- 正在拉取 现金流量表 数据 ---")
    
    fields = FIELD_MAPPINGS["cash_flow"]["fields"]
    zh_map = FIELD_MAPPINGS["cash_flow"]["zh_map"]
    
    for period in APP_CONFIG.quarters:
        try:
            df = pro.cashflow(ts_code=APP_CONFIG.ts_code, period=period, report_type=APP_CONFIG.report_types[0], fields=",".join(fields))
            if not df.empty:
                df = df.drop_duplicates(subset=['end_date'], keep='first')
                dfs.append(df)
        except Exception as e: 
            print(f"  × {period} 获取失败: {e}")
            
    if not dfs: return pd.DataFrame()
    df_all = pd.concat(dfs, ignore_index=True).sort_values(by='end_date')
    for col in fields:
        if col not in df_all.columns: df_all[col] = 0
    df_all = df_all[fields]
    num_cols = [c for c in df_all.columns if c not in ["ts_code", "ann_date", "f_ann_date", "end_date", "comp_type", "report_type", "end_type", "update_flag"]]
    df_all[num_cols] = df_all[num_cols].apply(pd.to_numeric, errors='coerce').fillna(0)

    val_map = {}
    for _, row in df_all.iterrows():
        year = row['end_date']
        diffs = [
            ("经营活动现金流逻辑", (row['c_inf_fr_operate_a'] - row['st_cash_out_act']) - row['n_cashflow_act']),
            ("投资活动现金流逻辑", (row['stot_inflows_inv_act'] - row['stot_out_inv_act']) - row['n_cashflow_inv_act']),
            ("筹资活动现金流逻辑", (row['stot_cash_in_fnc_act'] - row['stot_cashout_fnc_act']) - row['n_cash_flows_fnc_act']),
            ("现金等价物净增加逻辑", (row['n_cashflow_act'] + row['n_cashflow_inv_act'] + row['n_cash_flows_fnc_act'] + row['eff_fx_flu_cash']) - row['n_incr_cash_cash_equ'])
        ]
        msgs = [f"[{name}]差{d:.0f}" for name, d in diffs if abs(d) > 1.0]
        val_map[year] = "; ".join(msgs) if msgs else "✅ 平衡无误"

    df_t = df_all.set_index('end_date').T 
    df_t.index = df_t.index.map(lambda x: zh_map.get(x, x))
    
    if zh_map['update_flag'] in df_t.index:
        for year in val_map:
            if year in df_t.columns:
                df_t.at[zh_map['update_flag'], year] = val_map[year]
    return df_t

def get_fina_indicator_api():
    dfs = []
    api_fields = FIELD_MAPPINGS["fina_indicator"]["api_fields"]
    
    for period in APP_CONFIG.quarters:
        try:
            df = pro.fina_indicator(ts_code=APP_CONFIG.ts_code, period=period, fields=",".join(api_fields))
            if not df.empty:
                df = df.drop_duplicates(subset=['end_date'], keep='first')
                dfs.append(df)
        except Exception: pass
            
    if not dfs: return pd.DataFrame()
        
    df_all = pd.concat(dfs, ignore_index=True).sort_values(by='end_date')
    num_cols = [c for c in df_all.columns if c not in ["ts_code", "end_date"]]
    df_all[num_cols] = df_all[num_cols].apply(pd.to_numeric, errors='coerce')
    
    return df_all.set_index('end_date')