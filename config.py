import streamlit as st
from dataclasses import dataclass
from typing import List, Tuple
import warnings

warnings.filterwarnings('ignore')

@dataclass
class AnalysisConfig:
    ts_token: str
    ts_code: str
    years: List[str]
    report_types: Tuple[int, ...] = (1,)  
    timeout: int = 30
    retry_times: int = 3
    
    @property
    def quarters(self) -> List[str]:
        return [f"{y}{q}" for y in self.years for q in ['0331','0630','0930','1231']]

# 默认全局配置
APP_CONFIG = AnalysisConfig(
    # 已经修复了变量名，并且顶部已经导入了 streamlit
    ts_token=st.secrets["TS_TOKEN"], 
    ts_code='601872.SH',
    years=['2021', '2022', '2023', '2024', '2025', '2026']
)