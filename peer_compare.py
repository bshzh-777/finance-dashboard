import pandas as pd
from typing import List, Optional

from config import APP_CONFIG
from fetcher import (
    get_and_process_balancesheet,
    get_and_process_income,
    get_and_process_cashflow,
    get_fina_indicator_api,
)
from calculator import calculate_financial_indicators


def fetch_company_indicators(
    ts_code: str,
    years: Optional[List[int]] = None,
) -> pd.DataFrame:
    """
    基于当前项目已有的数据获取与指标计算逻辑，
    为指定股票代码拉取三大报表并计算结构化财务指标。

    通过暂时修改全局 APP_CONFIG，再在 finally 中恢复，避免破坏主流程。
    """
    # 备份全局配置，确保函数调用后能够恢复
    old_ts_code = APP_CONFIG.ts_code
    old_years = list(APP_CONFIG.years)

    try:
        APP_CONFIG.ts_code = ts_code
        if years is not None:
            APP_CONFIG.years = [str(y) for y in years]

        df_bs = get_and_process_balancesheet()
        df_is = get_and_process_income()
        df_cf = get_and_process_cashflow()
        df_api = get_fina_indicator_api()

        if df_bs.empty or df_is.empty or df_cf.empty:
            return pd.DataFrame()

        df_fi = calculate_financial_indicators(df_bs, df_is, df_cf, df_api)
        return df_fi
    finally:
        # 无论成功与否，都恢复原始配置，保证主分析流程不受影响
        APP_CONFIG.ts_code = old_ts_code
        APP_CONFIG.years = old_years


def indicators_to_long_df(df_fi: pd.DataFrame, company_label: str) -> pd.DataFrame:
    """
    将当前项目中的宽表结构 df_fi（行=指标，列=年度）转换为
    长表结构：公司 / 指标名称 / 期间 / 数值，便于后续多公司对比与可视化。
    """
    if df_fi is None or df_fi.empty:
        return pd.DataFrame(columns=["公司", "指标名称", "期间", "数值"])

    # 仅保留“纯数字的列”作为期间（如 20211231），与主项目保持一致
    period_cols = [c for c in df_fi.columns if isinstance(c, str) and c.isdigit()]
    if "指标名称" not in df_fi.columns or not period_cols:
        return pd.DataFrame(columns=["公司", "指标名称", "期间", "数值"])

    df_long = df_fi.melt(
        id_vars=["指标名称"],
        value_vars=period_cols,
        var_name="期间",
        value_name="数值",
    )
    df_long["公司"] = company_label
    return df_long[["公司", "指标名称", "期间", "数值"]]


def build_two_company_comparison(
    main_df: pd.DataFrame,
    peer_df: pd.DataFrame,
    main_label: str,
    peer_label: str,
) -> pd.DataFrame:
    """
    将主公司与可比公司两个指标表合并为统一长表。
    """
    main_long = indicators_to_long_df(main_df, main_label)
    peer_long = indicators_to_long_df(peer_df, peer_label)

    if main_long.empty or peer_long.empty:
        return pd.DataFrame(columns=["公司", "指标名称", "期间", "数值"])

    return pd.concat([main_long, peer_long], ignore_index=True)

