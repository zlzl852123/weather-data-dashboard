#######################
# Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px
import re  # ✅ 순위에서 숫자만 추출하기 위해 사용

#######################
# Page configuration
st.set_page_config(
    page_title="Weather Dashboard",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded")

alt.themes.enable("default")

#######################
# CSS styling
st.markdown("""
<style>

[data-testid="block-container"] {
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 1rem;
    padding-bottom: 0rem;
    margin-bottom: -7rem;
}

[data-testid="stVerticalBlock"] {
    padding-left: 0rem;
    padding-right: 0rem;
}

/* KPI 카드 스타일 */
[data-testid="stMetric"] {
    background-color: #393939;
    text-align: center;
    padding: 15px 0;
    border-radius: 10px;
}

/* KPI 라벨 흰색 */
[data-testid="stMetricLabel"] {
  display: flex;
  justify-content: center;
  align-items: center;
  color: white;
}

/* KPI 숫자 파란색 */
[data-testid="stMetricValue"] {
  color: #1f77b4;
  font-weight: bold;
}

/* 증감 텍스트/아이콘 흰색 */
[data-testid="stMetricDelta"] { color: white !important; }
[data-testid="stMetricDeltaIcon-Up"],
[data-testid="stMetricDeltaIcon-Down"] {
    position: relative;
    left: 38%;
    transform: translateX(-50%);
}

</style>
""", unsafe_allow_html=True)


#######################
# Load data
df_reshaped = pd.read_csv("weather-data.csv", encoding='cp949', header=1)
df_reshaped.columns = df_reshaped.columns.str.replace('\ufeff','', regex=False).str.strip()

# 수치 컬럼을 안전하게 숫자로 변환
month_cols = [f"{m}월" for m in range(1, 13)]
for c in month_cols + ["연합계"]:
    if c in df_reshaped.columns:
        df_reshaped[c] = pd.to_numeric(df_reshaped[c], errors="coerce")

#######################
# Sidebar
with st.sidebar:
    st.title("🌦️ Weather Dashboard")

    years = df_reshaped["연도"].unique()
    selected_year = st.selectbox("연도 선택", options=years)

    color_theme = st.selectbox(
        "색상 테마 선택",
        options=["Blues", "Viridis", "Plasma", "Cividis", "Inferno", "Magma"]
    )

    st.markdown("---")
    st.markdown("**데이터 출처:** 기상청 / 강수량 통계")
    st.markdown("**지표 설명**")
    st.markdown("- 연도별 월간 강수량(mm)")
    st.markdown("- 연합계 = 연간 총 강수량")
    st.markdown("- 순위 = 강수량 기준 상대 순위")


#######################
# Dashboard Main Panel
col = st.columns((1.5, 4.5, 2), gap='medium')

# ====================
# Col1: KPI 지표
# ====================
with col[0]:
    st.subheader("📌 지표 (KPI)")

    df_selected = df_reshaped[df_reshaped["연도"] == selected_year]

    if not df_selected.empty:
        total_precip = float(df_selected["연합계"].values[0])
        avg_precip = total_precip / 12.0

        # 순위 처리
        rank_raw = str(df_selected["순위"].values[0])
        digits = re.sub(r"[^0-9]", "", rank_raw)
        rank = int(digits) if digits else None

        st.metric(label="연간 총 강수량 (mm)", value=f"{total_precip:.1f}")
        st.metric(label="월평균 강수량 (mm)", value=f"{avg_precip:.1f}")
        st.metric(label="순위", value=f"{rank} 위" if rank is not None else "데이터 없음")
    else:
        st.warning("선택한 연도의 데이터가 없습니다.")


# ====================
# Col2: 라인 차트 & 히트맵
# ====================
with col[1]:
    st.subheader("📈 강수량 시각화")

    if not df_selected.empty:
        monthly_data = df_selected.melt(
            id_vars=["연도", "연합계", "순위"],
            value_vars=month_cols,
            var_name="월",
            value_name="강수량"
        )

        fig_line = px.line(
            monthly_data,
            x="월",
            y="강수량",
            title=f"{selected_year}년 월별 강수량",
            markers=True,
            template="plotly_white",
            color_discrete_sequence=["red"]
        )
        # 선/마커 스타일 및 y축 라벨 수정
        fig_line.update_traces(line=dict(width=3), marker=dict(size=6))
        fig_line.update_layout(yaxis_title="강수량 (mm)")  # ✅ y축 라벨 변경
        st.plotly_chart(fig_line, use_container_width=True)

    df_heatmap = df_reshaped.melt(
        id_vars=["연도", "연합계", "순위"],
        value_vars=month_cols,
        var_name="월",
        value_name="강수량"
    )

    fig_heatmap = px.density_heatmap(
        df_heatmap,
        x="월",
        y="연도",
        z="강수량",
        color_continuous_scale=color_theme,
        title="연도별 월별 강수량 히트맵"
    )
    fig_heatmap.update_layout(yaxis_title="연도", xaxis_title="월", coloraxis_colorbar_title="강수량 (mm)")
    st.plotly_chart(fig_heatmap, use_container_width=True)


# ====================
# Col3: Top Years & 상세
# ====================
with col[2]:
    st.subheader("🏆 상위 연도 & 상세 정보")

    top_years = (
        df_reshaped[["연도", "연합계", "순위"]]
        .sort_values("연합계", ascending=False)
        .head(5)
    )

    st.markdown("**강수량 상위 연도 (Top 5)**")
    for _, row in top_years.iterrows():
        rank_raw = str(row["순위"])
        digits = re.sub(r"[^0-9]", "", rank_raw)
        rank_disp = f"{int(digits)}" if digits else str(rank_raw)
        st.write(f"{int(row['연도'])}년 — 총 {float(row['연합계']):.1f} mm (순위 {rank_disp})")

    st.markdown("---")

    if not df_selected.empty:
        total_precip = float(df_selected["연합계"].values[0])
        avg_precip = total_precip / 12.0

        monthly_values = df_selected[month_cols].iloc[0]
        max_month = monthly_values.idxmax()
        max_value = monthly_values.max()

        rank_raw = str(df_selected["순위"].values[0])
        digits = re.sub(r"[^0-9]", "", rank_raw)
        rank_disp = f"{int(digits)} 위" if digits else "데이터 없음"

        st.markdown(f"### 📅 {selected_year}년 상세 정보")
        st.info(
            f"- **연간 총 강수량:** {total_precip:.1f} mm\n"
            f"- **월평균 강수량:** {avg_precip:.1f} mm\n"
            f"- **순위:** {rank_disp}\n"
            f"- **최고 강수량 월:** {max_month} ({max_value:.1f} mm)"
        )
    else:
        st.warning("선택한 연도의 상세 데이터를 불러올 수 없습니다.")

    st.markdown("---")
    st.caption("데이터 출처: 기상청 / 강수량 통계")

