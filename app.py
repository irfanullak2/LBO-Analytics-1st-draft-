import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="LBO Analytics",
    layout="wide"
)

st.title("LBO Analytics Dashboard")
st.markdown("""
<style>

/* Main dashboard spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

/* KPI metric cards */
[data-testid="stMetric"] {
    background-color: #111827;
    border: 1px solid #253247;
    border-radius: 12px;
    padding: 20px;
    min-height: 110px;
}

/* Metric labels */
[data-testid="stMetricLabel"] {
    color: #94A3B8;
    font-size: 14px;
}

/* Metric values */
[data-testid="stMetricValue"] {
    font-size: 30px;
    font-weight: 600;
    color: #F1F5F9;
}

/* Navigation tabs */
[data-baseweb="tab-list"] {
    gap: 20px;
}

[data-baseweb="tab"] {
    font-size: 15px;
    font-weight: 500;
    padding: 12px 8px;
}

/* Section headings */
h2, h3 {
    font-weight: 600;
    letter-spacing: -0.5px;
}

/* Data tables */
[data-testid="stDataFrame"] {
    border: 1px solid #253247;
    border-radius: 10px;
}

/* Sidebar */
[data-testid="stSidebar"] {
    border-right: 1px solid #253247;
}

</style>
""", unsafe_allow_html=True)
st.write("AI-Powered Leveraged Buyout Analysis")
tab_overview, tab_screening, tab_forecast, tab_lbo, tab_returns, tab_scenarios, tab_risk = st.tabs([
    "Executive Overview",
    "Candidate Screening",
    "Financial Forecast",
    "LBO Model",
    "Investment Returns",
    "Scenario Analysis",
    "Risk Assessment"
])


# Define the dataset path
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "Data" / "processed"

# Load the candidate dataset
candidates = pd.read_csv(
    DATA_PATH / "screened_lbo_candidates.csv"
)

# Candidate Screening Tab
import altair as alt

with tab_screening:
    st.subheader("LBO Candidate Screening")
    st.caption("Filter the existing screened universe. Fit scores retain their original ranking methodology.")
    with st.expander("Screening filters", expanded=True):
        search = st.text_input("Search ticker", key="screen_search")
        f1, f2, f3, f4 = st.columns(4)
        min_ebitda = f1.number_input("Min. EBITDA ($M)", min_value=0.0, value=20.0, step=10.0)
        min_score = f2.number_input("Min. fit score", min_value=0.0, max_value=100.0, value=0.0, step=5.0)
        min_conversion = f3.number_input("Min. cash conversion (%)", value=60.0, step=5.0)
        min_growth = f4.number_input("Min. revenue CAGR (%)", value=float(candidates["Rev_CAGR_Pct"].min()), step=1.0)
    filtered = candidates.loc[
        candidates["Ticker"].astype(str).str.contains(search.strip(), case=False, regex=False, na=False)
        & candidates["LTM_EBITDA_M"].ge(min_ebitda)
        & candidates["LBO_Fit_Score"].ge(min_score)
        & candidates["Cash_Conversion_Pct"].ge(min_conversion)
        & candidates["Rev_CAGR_Pct"].ge(min_growth)
    ].sort_values("LBO_Fit_Score", ascending=False).reset_index(drop=True)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Candidates", len(candidates))
    m2.metric("Matching Candidates", len(filtered))
    m3.metric("Top Matching Ticker", str(filtered.iloc[0]["Ticker"]) if not filtered.empty else "N/A")
    m4.metric("Highest Fit Score", f"{filtered.iloc[0]['LBO_Fit_Score']:.1f}/100" if not filtered.empty else "N/A")
    if filtered.empty:
        st.info("No candidates match the filters. Relax the thresholds or clear the ticker search.")
    else:
        st.divider()
        left, right = st.columns(2)
        top = filtered.head(10)
        ranking = alt.Chart(top).mark_bar(color="#3B82F6", cornerRadiusEnd=4).encode(
            x=alt.X("LBO_Fit_Score:Q", title="LBO Fit Score", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("Ticker:N", sort="-x", title=None),
            tooltip=["Ticker", "LBO_Fit_Score", "LTM_EBITDA_M", "Cash_Conversion_Pct"]
        ).properties(title="Top 10 matching candidates", height=330)
        left.altair_chart(ranking, width="stretch")
        comparison = alt.Chart(filtered).mark_circle(size=85, opacity=0.8).encode(
            x=alt.X("LTM_Revenue_M:Q", title="LTM Revenue ($M)"),
            y=alt.Y("LBO_Fit_Score:Q", title="LBO Fit Score", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("Cash_Conversion_Pct:Q", title="Cash conversion (%)", scale=alt.Scale(scheme="tealblues")),
            tooltip=["Ticker", "LTM_Revenue_M", "LTM_EBITDA_M", "LBO_Fit_Score", "Cash_Conversion_Pct", "Rev_CAGR_Pct"]
        ).properties(title="Candidate comparison", height=330).interactive()
        right.altair_chart(comparison, width="stretch")
        st.subheader("Ranked candidates")
        ranked = filtered.copy()
        ranked.insert(0, "Rank", range(1, len(ranked) + 1))
        st.dataframe(ranked, hide_index=True, width="stretch", column_config={
            "LTM_Revenue_M": st.column_config.NumberColumn("LTM Revenue ($M)", format="%.1f"),
            "LTM_EBITDA_M": st.column_config.NumberColumn("LTM EBITDA ($M)", format="%.1f"),
            "EBITDA_Margin_Pct": st.column_config.NumberColumn("EBITDA Margin (%)", format="%.1f"),
            "Cash_Conversion_Pct": st.column_config.NumberColumn("Cash Conversion (%)", format="%.1f"),
            "Margin_Volatility_Pct": st.column_config.NumberColumn("Margin Volatility (%)", format="%.2f"),
            "Rev_CAGR_Pct": st.column_config.NumberColumn("Revenue CAGR (%)", format="%.1f"),
            "LBO_Fit_Score": st.column_config.NumberColumn("LBO Fit Score", format="%.1f"),
        })
        st.download_button("Download filtered candidates (CSV)", ranked.to_csv(index=False).encode("utf-8"), file_name="filtered_lbo_candidates.csv", mime="text/csv")
    st.caption("Screening filters affect this tab only. Use Company Selection in the sidebar to run an LBO analysis.")

# Company selection
st.sidebar.header("Company Selection")

selected_ticker = st.sidebar.selectbox(
    "Select a Company",
    candidates["Ticker"].tolist()
)

tab_overview.subheader(f"Company Overview: {selected_ticker}")

selected_company = candidates[
    candidates["Ticker"] == selected_ticker
]

company = selected_company.iloc[0]

col1, col2, col3, col4 = tab_overview.columns(4)

col1.metric(
    "LTM Revenue",
    f"${company['LTM_Revenue_M']:,.1f}M"
)

col2.metric(
    "LTM EBITDA",
    f"${company['LTM_EBITDA_M']:,.1f}M"
)

col3.metric(
    "EBITDA Margin",
    f"{company['EBITDA_Margin_Pct']:.1f}%"
)

col4.metric(
    "LBO Fit Score",
    f"{company['LBO_Fit_Score']:.1f}/100"
)
investment_highlights = tab_overview.container()

# LBO deal assumptions
st.sidebar.divider()
st.sidebar.header("Deal Assumptions")

entry_multiple = st.sidebar.slider(
    "Entry EV/EBITDA Multiple",
    min_value=5.0,
    max_value=20.0,
    value=10.0,
    step=0.5
)

debt_multiple = st.sidebar.slider(
    "Debt/EBITDA Multiple",
    min_value=0.0,
    max_value=entry_multiple - 0.5,
    value=4.5,
    step=0.5
)

tax_rate = st.sidebar.slider(
    "Corporate Tax Rate (%)",
    min_value=0,
    max_value=40,
    value=25,
    step=1
) / 100
# Acquisition structure
tab_overview.divider()
tab_overview.subheader("Acquisition Structure")

entry_ebitda = float(company["LTM_EBITDA_M"])

enterprise_value = entry_ebitda * entry_multiple
initial_debt = entry_ebitda * debt_multiple
initial_equity = enterprise_value - initial_debt

col1, col2, col3 = tab_overview.columns(3)

col1.metric(
    "Enterprise Value",
    f"${enterprise_value:,.1f}M"
)

col2.metric(
    "Initial Debt",
    f"${initial_debt:,.1f}M"
)

col3.metric(
    "Initial Equity",
    f"${initial_equity:,.1f}M"
)
# Capital structure visualization

capital_structure = pd.DataFrame({
    "Financing": ["Debt", "Equity"],
    "Amount": [initial_debt, initial_equity],
    "Share": [initial_debt / enterprise_value, initial_equity / enterprise_value]
})

chart = alt.Chart(capital_structure).mark_arc(
    innerRadius=80,
    outerRadius=130
).encode(
    theta=alt.Theta("Amount:Q"),
    color=alt.Color(
        "Financing:N",
        scale=alt.Scale(
            domain=["Debt", "Equity"],
            range=["#3B82F6", "#10B981"]
        )
    ),
    tooltip=["Financing", alt.Tooltip("Amount:Q", format=",.2f"), alt.Tooltip("Share:Q", format=".1%")]
).properties(
    title="Capital Structure",
    height=320
)

tab_overview.altair_chart(chart, width="stretch")
finance_cols = tab_overview.columns(2)
finance_cols[0].metric("Debt Financing", f"{initial_debt / enterprise_value:.1%}")
finance_cols[1].metric("Equity Financing", f"{initial_equity / enterprise_value:.1%}")
investment_summary = tab_overview.container()
# Load historical financial data
import torch

@st.cache_resource
def load_financial_tensor():
    return torch.load(
        DATA_PATH / "training_tensor.pt",
        map_location="cpu",
        weights_only=True
    )

financial_tensor = load_financial_tensor()

tensor_tickers = pd.read_csv(
    DATA_PATH / "tensor_tickers.csv"
)

# Find the selected company's tensor index
ticker_index = tensor_tickers.index[
    tensor_tickers["Ticker"] == selected_ticker
][0]

# Extract historical financial data
company_history = financial_tensor[ticker_index]

feature_names = [
    "Revenue",
    "EBITDA",
    "D&A",
    "CapEx",
    "Change in NWC",
    "Interest Rate",
    "Credit Spread",
    "CPI",
    "Industrial Production"
]

historical_df = pd.DataFrame(
    company_history.numpy(),
    columns=feature_names
)

historical_df.index = range(1, len(historical_df) + 1)
historical_df.index.name = "Quarter"

# AI financial forecasting
from src.lbo_model import LBOForecasterNet


@st.cache_resource
def load_forecaster():
    model = LBOForecasterNet()

    model.load_state_dict(
        torch.load(
            DATA_PATH / "best_lbo_forecaster.pt",
            map_location="cpu",
            weights_only=True
        )
    )

    model.eval()
    return model


forecaster = load_forecaster()

# Prepare the latest eight quarters
x_hist = company_history[-8:].unsqueeze(0)

# Calculate entry EBITDA from the latest four quarters
model_entry_ebitda = x_hist[:, -4:, 1].sum(dim=1)

# Generate predictions
with torch.inference_mode():
    pred_ebitda, pred_capex, pred_nwc, pred_da, pred_exit_mult = (
        forecaster(x_hist, model_entry_ebitda)
    )

# Create forecast table
forecast_df = pd.DataFrame({
    "Year": ["Year 1", "Year 2"],
    "EBITDA": pred_ebitda.squeeze(0).numpy(),
    "CapEx": pred_capex.squeeze(0).numpy(),
    "Change in NWC": pred_nwc.squeeze(0).numpy(),
    "D&A": pred_da.squeeze(0).numpy()
})

# Advanced Financial Forecast (V4)
with tab_forecast:
    st.subheader(f"Financial Forecast: {selected_ticker}")
    st.caption("Two-year model projection | Financial values in USD millions")
    ltm = float(model_entry_ebitda.item())
    y1, y2 = forecast_df['EBITDA'].tolist()
    def growth(new, old):
        return (new / old - 1) * 100 if old > 0 else None
    def pct(value):
        return f"{value:+.2f}%" if value is not None else "N/A"
    cagr = ((y2 / ltm) ** 0.5 - 1) * 100 if ltm > 0 and y2 >= 0 else None
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Year 1 EBITDA", f"${y1:,.2f}M", pct(growth(y1, ltm)))
    k2.metric("Year 2 EBITDA", f"${y2:,.2f}M", pct(growth(y2, y1)))
    k3.metric("Projected EBITDA CAGR", pct(cagr))
    k4.metric("Model-implied Exit Multiple", f"{pred_exit_mult.item():.2f}x")
    st.divider()
    st.subheader("Historical Financial Performance")
    history = historical_df.reset_index()
    history['EBITDA Margin (%)'] = (history['EBITDA'] / history['Revenue'].where(history['Revenue'] > 0)) * 100
    trend = history.melt(id_vars='Quarter', value_vars=['Revenue', 'EBITDA'], var_name='Metric', value_name='Amount')
    left, right = st.columns(2)
    left.altair_chart(alt.Chart(trend).mark_line(point=True).encode(
        x=alt.X('Quarter:O', title='Historical quarter'), y=alt.Y('Amount:Q', title='USD millions'),
        color=alt.Color('Metric:N', scale=alt.Scale(domain=['Revenue','EBITDA'], range=['#3B82F6','#10B981'])),
        tooltip=['Quarter','Metric',alt.Tooltip('Amount:Q', format=',.2f')]
    ).properties(title='Revenue & EBITDA', height=300), width="stretch")
    right.altair_chart(alt.Chart(history).mark_line(point=True, color='#10B981').encode(
        x=alt.X('Quarter:O', title='Historical quarter'), y=alt.Y('EBITDA Margin (%):Q'),
        tooltip=['Quarter',alt.Tooltip('EBITDA Margin (%):Q', format='.2f')]
    ).properties(title='EBITDA margin trend', height=300), width="stretch")
    with st.expander('Historical quarterly data'):
        st.dataframe(history.round(2), hide_index=True, width="stretch")
    st.caption('Quarter numbers are relative positions; calendar dates are not stored in the tensor.')
    st.divider()
    st.subheader('Annual EBITDA: Historical vs Forecast')
    annual = company_history[-16:, 1].reshape(4,4).sum(dim=1).tolist()
    chart_data = pd.DataFrame({'Period':['Historical Y-3','Historical Y-2','Historical Y-1','Latest LTM','Forecast Y1','Forecast Y2'], 'EBITDA':annual+[y1,y2], 'Type':['Historical']*4+['Forecast']*2})
    st.altair_chart(alt.Chart(chart_data).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
        x=alt.X('Period:N', sort=chart_data['Period'].tolist(), axis=alt.Axis(labelAngle=0), title=None),
        y=alt.Y('EBITDA:Q', title='EBITDA ($M)'), color=alt.Color('Type:N', scale=alt.Scale(domain=['Historical','Forecast'],range=['#3B82F6','#10B981'])),
        tooltip=['Period','Type',alt.Tooltip('EBITDA:Q',format=',.2f')]
    ).properties(height=330), width="stretch")
    st.subheader('Detailed Financial Forecast')
    detailed = forecast_df.copy()
    detailed['EBIT'] = detailed['EBITDA'] - detailed['D&A']
    detailed['EBITDA Growth (%)'] = [growth(y1,ltm),growth(y2,y1)]
    detailed['CapEx / EBITDA (%)'] = 100 * detailed['CapEx'] / detailed['EBITDA'].where(detailed['EBITDA'] > 0)
    st.dataframe(detailed.set_index('Year').T.round(2), width="stretch")
    st.download_button('Download financial forecast (CSV)', detailed.to_csv(index=False).encode('utf-8'), file_name=f'{selected_ticker}_financial_forecast.csv', mime='text/csv')
    st.divider()
    st.subheader('Forecast Quality & Limitations')
    if abs(ltm - entry_ebitda) > 0.1:
        st.warning('Tensor LTM EBITDA differs from screening EBITDA. Forecast growth uses tensor EBITDA; acquisition valuation uses screening EBITDA.')
    if ltm > 0 and any(abs(v - 0.01 * ltm) <= max(0.001, 0.00001 * ltm) for v in detailed['CapEx']):
        st.warning('At least one CapEx forecast is at the model minimum (1% of entry EBITDA). Review capital expenditure assumptions.')
    if (history['D&A'] == 0).any():
        st.warning('Historical D&A contains zero values. Verify whether these represent missing data.')
    st.info('Forecasts are unvalidated model estimates, not guaranteed outcomes. The exit multiple is model-implied, not an independently observed market valuation. No prediction intervals are available.')

# Additional financing assumptions

st.sidebar.divider()
st.sidebar.subheader("Financing Assumptions")

interest_rate = st.sidebar.slider(
    "Annual Interest Rate (%)",
    min_value=1.0,
    max_value=15.0,
    value=8.0,
    step=0.25
) / 100

mandatory_amortization = st.sidebar.slider(
    "Mandatory Debt Repayment (%)",
    min_value=0,
    max_value=20,
    value=5,
    step=1
) / 100

# Debt Repayment Schedule

tab_lbo.subheader("Debt Financing & Cash Flow")

ebitda_values = pred_ebitda.detach().flatten().tolist()
capex_values = pred_capex.detach().flatten().tolist()
nwc_values = pred_nwc.detach().flatten().tolist()
da_values = pred_da.detach().flatten().tolist()

starting_debt = float(initial_debt)
remaining_debt = starting_debt
cash_balance = 0.0

schedule = []

for year in range(len(ebitda_values)):

    beginning_debt = remaining_debt

    ebitda = ebitda_values[year]
    capex = capex_values[year]
    nwc = nwc_values[year]
    da = da_values[year]

    ebit = ebitda - da

    interest = beginning_debt * interest_rate

    ebt = ebit - interest

    taxes = max(0, ebt * tax_rate)

    net_income = ebt - taxes

    free_cash_flow = net_income + da - capex - nwc

    mandatory_payment = min(
        beginning_debt,
        starting_debt * mandatory_amortization
    )

    available_cash = cash_balance + free_cash_flow

    actual_repayment = min(
        beginning_debt,
        max(0, available_cash)
    )

    funding_shortfall = max(
        0, mandatory_payment - available_cash
    )

    remaining_debt = beginning_debt - actual_repayment

    cash_balance = max(
        0, available_cash - actual_repayment
    )

    mandatory_paid = min(mandatory_payment, actual_repayment)
    optional_paid = actual_repayment - mandatory_paid
    debt_service = interest + mandatory_payment
    cfads = free_cash_flow + interest

    schedule.append({
        "Year": f"Year {year + 1}",
        "Beginning Debt": beginning_debt,
        "EBITDA": ebitda,
        "D&A": da,
        "EBIT": ebit,
        "Interest Expense": interest,
        "Taxes": taxes,
        "Net Income": net_income,
        "CapEx": capex,
        "Change in NWC": nwc,
        "Free Cash Flow": free_cash_flow,
        "Mandatory Repayment": mandatory_payment,
        "Actual Repayment": actual_repayment,
        "Mandatory Paid": mandatory_paid,
        "Optional Paid": optional_paid,
        "Cash Flow Available for Debt Service": cfads,
        "Scheduled Debt Service": debt_service,
        "DSCR": cfads / debt_service if debt_service > 0 else None,
        "Interest Coverage": ebit / interest if interest > 0 else None,
        "Ending Leverage": remaining_debt / ebitda if ebitda > 0 else None,
        "Ending Debt": remaining_debt,
        "Cash Balance": cash_balance,
        "Funding Shortfall": funding_shortfall
    })

    if funding_shortfall > 0:
        tab_lbo.warning(
            f"Year {year + 1}: Funding shortfall "
            f"of ${funding_shortfall:,.2f}M. "
            "Further projections require refinancing "
            "or additional equity."
        )
        break

debt_schedule = pd.DataFrame(schedule)

total_debt_repaid = starting_debt - remaining_debt
debt_reduction_pct = total_debt_repaid / starting_debt * 100 if starting_debt > 0 else 0
shortfall = float(debt_schedule["Funding Shortfall"].sum())

def ratio_label(value):
    return f"{value:.2f}x" if pd.notna(value) else "N/A"

with tab_lbo:
    st.caption("USD millions | Beginning-of-year interest | 100% available cash sweep")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Debt Repaid", f"${total_debt_repaid:,.2f}M")
    k2.metric("Remaining Debt", f"${remaining_debt:,.2f}M")
    k3.metric("Debt Reduction", f"{debt_reduction_pct:.2f}%" if starting_debt > 0 else "N/A")
    k4.metric("Funding Shortfall", f"${shortfall:,.2f}M")
    if shortfall > 0:
        st.error("Projection stopped: scheduled debt service or operating cash needs cannot be funded.")
    else:
        st.success("No funding shortfall under the selected assumptions.")
    st.divider()
    left, right = st.columns(2)
    with left:
        st.markdown("**Debt Deleveraging**")
        debt_chart_df = pd.DataFrame({"Period": ["Acquisition"] + debt_schedule["Year"].tolist(), "Outstanding Debt": [starting_debt] + debt_schedule["Ending Debt"].tolist()})
        st.altair_chart(alt.Chart(debt_chart_df).mark_line(point=True, color="#3B82F6", strokeWidth=3).encode(x=alt.X("Period:N", sort=None, axis=alt.Axis(labelAngle=0), title=None), y=alt.Y("Outstanding Debt:Q", title="Debt ($M)", scale=alt.Scale(zero=True)), tooltip=["Period", alt.Tooltip("Outstanding Debt:Q", format=",.2f")]).properties(height=280), width="stretch")
    with right:
        st.markdown("**Mandatory vs Optional Repayment**")
        repayment = debt_schedule.melt(id_vars="Year", value_vars=["Mandatory Paid", "Optional Paid"], var_name="Type", value_name="Amount")
        st.altair_chart(alt.Chart(repayment).mark_bar().encode(x=alt.X("Year:N", sort=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("Amount:Q", title="Repayment ($M)"), color=alt.Color("Type:N", scale=alt.Scale(domain=["Mandatory Paid", "Optional Paid"], range=["#3B82F6", "#10B981"])), tooltip=["Year", "Type", alt.Tooltip("Amount:Q", format=",.2f")]).properties(height=280), width="stretch")
    st.divider()
    st.subheader("Cash Flow & Debt Service")
    flows = debt_schedule.melt(id_vars="Year", value_vars=["Cash Flow Available for Debt Service", "Scheduled Debt Service", "Free Cash Flow"], var_name="Metric", value_name="Amount")
    st.altair_chart(alt.Chart(flows).mark_bar().encode(x=alt.X("Year:N", axis=alt.Axis(labelAngle=0)), xOffset="Metric:N", y=alt.Y("Amount:Q", title="USD millions"), color="Metric:N", tooltip=["Year", "Metric", alt.Tooltip("Amount:Q", format=",.2f")]).properties(height=280), width="stretch")
    st.subheader("Credit & Leverage Metrics")
    c1, c2, c3 = st.columns(3)
    c1.metric("Minimum DSCR", ratio_label(debt_schedule["DSCR"].min()))
    c2.metric("Minimum Interest Coverage", ratio_label(debt_schedule["Interest Coverage"].min()))
    c3.metric("Latest Ending Leverage", ratio_label(debt_schedule["Ending Leverage"].iloc[-1]))
    ratios = debt_schedule.set_index("Year")[["DSCR", "Interest Coverage", "Ending Leverage"]].T
    st.dataframe(ratios.style.format("{:.2f}x", na_rep="N/A"), width="stretch")
    st.caption("DSCR = cash flow before interest / (interest + scheduled principal). Interest coverage = EBIT / interest. Ending leverage = ending debt / EBITDA. N/A indicates an undefined ratio.")
    if debt_schedule["DSCR"].lt(1).any():
        st.warning("At least one year has DSCR below 1.0x; operating cash flow alone does not cover scheduled debt service.")
    st.divider()
    st.subheader("Detailed Debt Repayment Schedule")
    financial_rows = debt_schedule.drop(columns=["DSCR", "Interest Coverage", "Ending Leverage"]).set_index("Year").T
    st.dataframe(financial_rows.style.format("{:,.2f}"), width="stretch", height= min(850, 35 * (len(financial_rows) + 1)))
    st.download_button("Download debt schedule (CSV)", debt_schedule.to_csv(index=False).encode("utf-8"), file_name=f"{selected_ticker}_debt_schedule.csv", mime="text/csv", key="download_debt_v5")
    st.caption("Simplified financing model: no refinancing, debt tranches or transaction fees. Projections stop at the first funding shortfall. Ratios are illustrative, not lender covenant tests.")

# Exit Valuation and Investment Returns

tab_returns.subheader("Exit Valuation & Investment Returns")

exit_ebitda = float(debt_schedule["EBITDA"].iloc[-1])

exit_multiple = tab_returns.number_input(
    "Exit EV/EBITDA Multiple",
    min_value=3.0,
    max_value=25.0,
    value=min(25.0, max(3.0, round(pred_exit_mult.item(), 2))),
    key=f"exit_multiple_{selected_ticker}",
    step=0.25
)

exit_ev = exit_ebitda * exit_multiple

exit_debt = float(debt_schedule["Ending Debt"].iloc[-1])
exit_cash = float(debt_schedule["Cash Balance"].iloc[-1])

exit_equity = max(exit_ev - exit_debt + exit_cash, 0)

initial_investment = initial_equity

holding_period = len(ebitda_values)
valid_returns = (initial_investment > 0 and len(debt_schedule) == holding_period
                 and not debt_schedule["Funding Shortfall"].gt(0).any())
moic = irr = equity_profit = None

col1, col2, col3 = tab_returns.columns(3)

col1.metric("Exit EBITDA", f"${exit_ebitda:,.2f}M" if valid_returns else "N/A")
col2.metric("Exit Enterprise Value", f"${exit_ev:,.2f}M" if valid_returns else "N/A")
col3.metric("Exit Equity Value", f"${exit_equity:,.2f}M" if valid_returns else "N/A")

tab_returns.divider()

if (
    initial_investment > 0
    and len(debt_schedule) == holding_period
    and not debt_schedule["Funding Shortfall"].gt(0).any()
):
    moic = exit_equity / initial_investment
    irr = (moic ** (1 / holding_period) - 1) * 100
    equity_profit = exit_equity - initial_investment

    tab_returns.subheader("Investor Returns")

    col1, col2, col3 = tab_returns.columns(3)

    col1.metric("Internal Rate of Return", f"{irr:.2f}%")
    col2.metric("MOIC", f"{moic:.2f}x")
    col3.metric("Equity Profit / Loss", f"${equity_profit:,.2f}M")

    if irr >= 20:
        tab_returns.success("Projected IRR meets the illustrative 20% target.")
    elif irr >= 0:
        tab_returns.warning("Positive return, but below the illustrative 20% target.")
    else:
        tab_returns.error("Projected investment loss.")

else:
    tab_returns.error("Investment returns cannot be calculated reliably.")
# Investment Return Targets

tab_returns.divider()
tab_returns.subheader("Investment Return Targets")

target_irr_pct = tab_returns.number_input(
    "Target Annual IRR (%)",
    min_value=0.0,
    max_value=100.0,
    value=20.0,
    step=1.0,
    key="v7_target_irr"
)

if valid_returns and exit_ebitda > 0 and holding_period > 0:

    target_growth = (1 + target_irr_pct / 100) ** holding_period

    required_exit_equity = initial_equity * target_growth

    breakeven_multiple = max(
        0.0,
        (initial_equity + exit_debt - exit_cash) / exit_ebitda
    )

    required_exit_multiple = max(
        0.0,
        (required_exit_equity + exit_debt - exit_cash) / exit_ebitda
    )

    max_entry_ev = starting_debt + (
        max(0.0, exit_ev - exit_debt + exit_cash) / target_growth
    )

    c1, c2 = tab_returns.columns(2)

    c1.metric(
        "Break-even Exit Multiple",
        f"{breakeven_multiple:.2f}x"
    )

    c2.metric(
        "Required Exit Multiple",
        f"{required_exit_multiple:.2f}x"
    )

    c3, c4 = tab_returns.columns(2)

    c3.metric(
        "Required Exit Equity",
        f"${required_exit_equity:,.2f}M"
    )

    c4.metric(
        "Maximum Acquisition EV",
        f"${max_entry_ev:,.2f}M"
    )

    if irr >= target_irr_pct:
        tab_returns.success("The selected deal meets the target IRR.")
    else:
        tab_returns.warning(
            f"Projected IRR is {target_irr_pct - irr:.2f} "
            "percentage points below the selected target."
        )

    tab_returns.caption(
        "Maximum acquisition EV assumes fixed initial debt, "
        "operating forecasts and exit financing balances."
    )

else:
    tab_returns.warning(
        "Return targets cannot be calculated for this scenario."
    )
# IRR Sensitivity Analysis

tab_returns.divider()
tab_returns.subheader("IRR Sensitivity Analysis")

tab_returns.caption(
    "Impact of entry and exit valuation multiples "
    "on annualized investment returns."
)

sensitivity_data = []

entry_range = [
    entry_multiple + i * 0.5
    for i in range(-2, 3)
]

exit_range = [
    exit_multiple + i * 0.5
    for i in range(-2, 3)
]

for entry_m in entry_range:
    for exit_m in exit_range:

        scenario_equity = (
            initial_investment
            + (entry_m - entry_multiple)
            * ((initial_investment + starting_debt)
               / entry_multiple)
        )

        scenario_exit_ev = exit_ebitda * exit_m

        scenario_exit_equity = max(
            scenario_exit_ev - exit_debt + exit_cash,
            0
        )

        if (
            scenario_equity > 0
            and exit_m > 0
            and valid_returns
        ):
            scenario_moic = (
                scenario_exit_equity / scenario_equity
            )

            scenario_irr = (
                scenario_moic ** (1 / holding_period) - 1
            ) * 100

        else:
            scenario_irr = None

        sensitivity_data.append({
            "Entry Multiple": round(entry_m, 2),
            "Exit Multiple": round(exit_m, 2),
            "IRR": scenario_irr
        })

sensitivity_df = pd.DataFrame(sensitivity_data)

sensitivity_df["IRR Label"] = sensitivity_df["IRR"].apply(
    lambda x: f"{x:.1f}%" if pd.notna(x) else "N/A"
)

heatmap = alt.Chart(sensitivity_df).mark_rect(
    cornerRadius=4
).encode(
    x=alt.X(
        "Exit Multiple:O",
        title="Exit EV/EBITDA Multiple"
    ),
    y=alt.Y(
        "Entry Multiple:O",
        title="Entry EV/EBITDA Multiple"
    ),
    color=alt.Color(
        "IRR:Q",
        scale=alt.Scale(
            scheme="redyellowgreen",
            domainMid=0
        ),
        title="IRR (%)"
    ),
    tooltip=[
        "Entry Multiple",
        "Exit Multiple",
        alt.Tooltip("IRR:Q", format=".2f")
    ]
)

labels = alt.Chart(sensitivity_df).mark_text(
    fontSize=15,
    fontWeight="bold",
    color="black"
).encode(
    x="Exit Multiple:O",
    y="Entry Multiple:O",
    text="IRR Label:N"
)

tab_returns.altair_chart(
    (heatmap + labels).properties(height=380),
    width="stretch"
)

# V6: independently recompute financing for each scenario.
def evaluate_scenario(ebitda_change, rate_change_pp, multiple_change):
    rate = max(0.0, interest_rate + rate_change_pp / 100)
    multiple = max(0.01, exit_multiple + multiple_change)
    debt, cash, shortfall = starting_debt, 0.0, 0.0
    rows = []
    for i, base_ebitda in enumerate(ebitda_values):
        ebitda = base_ebitda * (1 + ebitda_change / 100)
        interest = debt * rate
        ebt = ebitda - da_values[i] - interest
        tax = max(0, ebt * tax_rate)
        fcf = ebt - tax + da_values[i] - capex_values[i] - nwc_values[i]
        available = cash + fcf
        mandatory = min(debt, starting_debt * mandatory_amortization)
        repayment = min(debt, max(0, available))
        shortfall = max(0, mandatory - available)
        debt -= repayment
        cash = max(0, available - repayment)
        rows.append((i + 1, debt, fcf))
        if shortfall > 0:
            break
    valid = initial_investment > 0 and len(rows) == holding_period and shortfall == 0
    equity = max(0, ebitda * multiple - debt + cash) if valid else None
    moic_s = equity / initial_investment if valid else None
    return {"EBITDA change (%)": ebitda_change, "Interest rate (%)": rate * 100,
            "Exit multiple (x)": multiple, "Exit EBITDA ($M)": ebitda if valid else None,
            "Exit equity ($M)": equity, "Debt repaid ($M)": starting_debt - debt,
            "Remaining debt ($M)": debt, "Funding shortfall ($M)": shortfall,
            "MOIC (x)": moic_s, "IRR (%)": (moic_s ** (1 / holding_period) - 1) * 100 if valid else None,
            "Years modeled": len(rows), "Status": "Funded" if valid else "Incomplete / unfunded"}

with tab_scenarios:
    st.subheader("Bull, Base & Bear Scenario Analysis")
    st.caption("Illustrative stress tests, not probability-weighted forecasts. Base case uses the selected deal assumptions.")
    bear, bull = st.columns(2)
    with bear:
        st.markdown("**Bear case assumptions**")
        be = st.slider("EBITDA change (%)", -60, 0, -20, key="v6_be")
        br = st.slider("Interest rate increase (percentage points)", 0.0, 10.0, 2.0, 0.5, key="v6_br")
        bm = st.slider("Exit multiple reduction (x)", 0.0, 5.0, 1.0, 0.25, key="v6_bm")
    with bull:
        st.markdown("**Bull case assumptions**")
        ue = st.slider("EBITDA change (%)", 0, 60, 20, key="v6_ue")
        ur = st.slider("Interest rate reduction (percentage points)", 0.0, 10.0, 1.0, 0.5, key="v6_ur")
        um = st.slider("Exit multiple increase (x)", 0.0, 5.0, 1.0, 0.25, key="v6_um")
    scenario_df = pd.DataFrame([dict(Scenario=name, **evaluate_scenario(*args)) for name, args in [
        ("Bear", (be, br, -bm)), ("Base", (0, 0, 0)), ("Bull", (ue, -ur, um))]])
    st.divider()
    for col, (_, row) in zip(st.columns(3), scenario_df.iterrows()):
        with col:
            st.markdown(f"**{row['Scenario']} case**")
            st.metric("Projected IRR", f"{row['IRR (%)']:.2f}%" if pd.notna(row['IRR (%)']) else "N/A")
            st.metric("MOIC", f"{row['MOIC (x)']:.2f}x" if pd.notna(row['MOIC (x)']) else "N/A")
            if row['Status'] != 'Funded':
                st.warning("Incomplete funded projection; returns unavailable.")
    st.subheader("Scenario comparison")
    scenario_display = scenario_df.set_index("Scenario").T.copy()

    scenario_display = scenario_display.map(
        lambda value: f"{value:,.2f}"
        if isinstance(value, (int, float)) and pd.notna(value)
        else ("N/A" if pd.isna(value) else value)
    )

    st.dataframe(scenario_display, width="stretch")
    chart_data = scenario_df.dropna(subset=["IRR (%)"])
    if not chart_data.empty:
        chart = alt.Chart(chart_data).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("Scenario:N", sort=["Bear", "Base", "Bull"], title=None),
            y=alt.Y("IRR (%):Q", title="Annualized IRR (%)"),
            color=alt.Color("Scenario:N", scale=alt.Scale(domain=["Bear", "Base", "Bull"], range=["#EF4444", "#3B82F6", "#10B981"]), legend=None),
            tooltip=["Scenario", alt.Tooltip("IRR (%):Q", format=".2f")])
        target = alt.Chart(pd.DataFrame({"Target": [20]})).mark_rule(strokeDash=[5, 5], color="#94A3B8").encode(y="Target:Q")
        st.altair_chart((chart + target).properties(height=300), width="stretch")
        st.caption("Dashed line: illustrative 20% IRR target.")
    st.download_button("Download scenario comparison (CSV)", scenario_df.to_csv(index=False).encode("utf-8"), file_name=f"{selected_ticker}_scenarios.csv", mime="text/csv", key="v6_download")
    st.caption("EBITDA shocks apply to both forecast years. D&A, CapEx, working capital, entry price, initial debt and tax rate are held constant. Interest is floored at zero and exit multiple at 0.01x. Debt figures for unfunded cases reflect only the modeled period. No refinancing or additional equity is assumed.")

# Investment Risk Assessment

tab_risk.subheader("Investment Risk Assessment")

tab_risk.caption(
    "Rule-based assessment of transaction "
    "and financial risks."
)

interest_coverage = [
    float(ebit) / float(interest)
    for ebit, interest in zip(
        debt_schedule["EBIT"],
        debt_schedule["Interest Expense"]
    )
    if interest > 0
]

min_coverage = (
    min(interest_coverage)
    if interest_coverage else None
)
dscr_values = debt_schedule["DSCR"].dropna()

min_dscr = (
    float(dscr_values.min())
    if not dscr_values.empty
    else None
)

exit_leverage = (
    exit_debt / exit_ebitda
    if exit_ebitda > 0 else float("inf")
)

funding_shortfall = float(
    debt_schedule["Funding Shortfall"].sum()
)

valid_returns = (
    initial_investment > 0
    and len(debt_schedule) == holding_period
    and funding_shortfall == 0
)

risk_irr = (
    ((exit_equity / initial_investment)
     ** (1 / holding_period) - 1) * 100
    if valid_returns else None
)

def classify_risk(low_condition, moderate_condition):
    if low_condition:
        return "Low"
    elif moderate_condition:
        return "Moderate"
    return "High"

risk_data = [
    {
        "Risk Indicator": "Entry Leverage",
        "Value": f"{debt_multiple:.2f}x",
        "Risk": classify_risk(
            debt_multiple <= 4,
            debt_multiple <= 6
        )
    },
        {
        "Risk Indicator": "Interest Coverage",
        "Value": (
            f"{min_coverage:.2f}x"
            if min_coverage is not None else "N/A"
        ),
        "Risk": (
            classify_risk(
                min_coverage >= 3,
                min_coverage >= 1.5
            )
            if min_coverage is not None else "N/A"
        )
    },
        {
        "Risk Indicator": "Debt Service Coverage (DSCR)",
        "Value": (
            f"{min_dscr:.2f}x"
            if min_dscr is not None else "N/A"
        ),
        "Risk": (
            classify_risk(
                min_dscr >= 1.5,
                min_dscr >= 1.0
            )
            if min_dscr is not None
            else "N/A"
        )
    },
    {
        "Risk Indicator": "Exit Leverage",
        "Value": f"{exit_leverage:.2f}x" if valid_returns else "N/A",
        "Risk": classify_risk(
            valid_returns and exit_leverage <= 3,
            valid_returns and exit_leverage <= 5
        )
    },
    {
        "Risk Indicator": "Projected IRR",
        "Value": (
            f"{risk_irr:.2f}%"
            if risk_irr is not None else "N/A"
        ),
        "Risk": classify_risk(
            risk_irr is not None and risk_irr >= 20,
            risk_irr is not None and risk_irr >= 0
        )
    },
    {
        "Risk Indicator": "Funding Shortfall",
        "Value": f"${funding_shortfall:,.2f}M",
        "Risk": "High" if funding_shortfall > 0 else "Low"
    }
]

risk_df = pd.DataFrame(risk_data)

def risk_color(value):
    colors = {
        "Low": "background-color: #065F46; color: white",
        "Moderate": "background-color: #92400E; color: white",
        "High": "background-color: #991B1B; color: white"
    }
    return colors.get(value, "")

tab_risk.dataframe(
    risk_df.style.map(
        risk_color,
        subset=["Risk"]
    ),
    hide_index=True,
    width="stretch"
)

high_risks = int((risk_df["Risk"] == "High").sum())
moderate_risks = int((risk_df["Risk"] == "Moderate").sum())
low_risks = int((risk_df["Risk"] == "Low").sum())
na_risks = int((risk_df["Risk"] == "N/A").sum())

col1, col2, col3, col4 = tab_risk.columns(4)

col1.metric("Low Risk Indicators", low_risks)
col2.metric("Moderate Risk Indicators", moderate_risks)
col3.metric("High Risk Indicators", high_risks)
col4.metric("N/A Indicators", na_risks)

if na_risks > 0:
    tab_risk.info(
        "Some risk indicators are not applicable "
        "or cannot be calculated."
    )

if high_risks > 0:
    tab_risk.error(
        "High Risk: Transaction requires further review."
    )
elif moderate_risks > 0:
    tab_risk.warning(
        "Moderate Risk: Transaction requires careful evaluation."
    )
else:
    tab_risk.success(
        "Low Risk: All selected screening criteria satisfied."
    )

tab_risk.caption(
    "Risk classifications are illustrative and depend "
    "on unvalidated model forecasts. They do not "
    "represent a credit rating or investment recommendation."
)


# Executive Overview: populated after the shared calculations are complete.
overall_risk = "High" if high_risks else "Moderate" if moderate_risks else "Low"
with investment_highlights:
    st.divider()
    st.subheader("Investment Highlights")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Projected IRR", f"{irr:.2f}%" if valid_returns else "N/A")
    k2.metric("Equity Multiple (MOIC)", f"{moic:.2f}x" if valid_returns else "N/A")
    k3.metric("Debt Reduction", f"{debt_reduction_pct:.2f}%" if valid_returns and starting_debt > 0 else "N/A")
    k4.metric("Investment Risk", overall_risk)
    st.caption(f"{holding_period}-year projection | Exit multiple: {exit_multiple:.2f}x | Illustrative IRR target: 20%")

with investment_summary:
    st.divider()
    st.subheader("Investment Summary")
    if not valid_returns:
        st.error("Transaction requires further review: a complete funded projection is unavailable.")
        st.write(f"Funding shortfall: ${funding_shortfall:,.2f}M. Investment returns are not reported until financing is resolved.")
    else:
        if overall_risk == "High":
            st.error("High Risk: Transaction requires further review.")
        elif overall_risk == "Moderate":
            st.warning("Moderate Risk: Transaction requires careful evaluation.")
        else:
            st.success("Low Risk under the selected illustrative thresholds.")
        st.write(
            f"At an entry multiple of {entry_multiple:.2f}x and exit multiple of "
            f"{exit_multiple:.2f}x, {selected_ticker} generates a projected "
            f"annualized IRR of {irr:.2f}% and MOIC of {moic:.2f}x. "
            + ("The scenario meets the illustrative 20% IRR target." if irr >= 20 else
               "The scenario produces a projected investment loss." if irr < 0 else
               "The scenario falls below the illustrative 20% IRR target.")
        )
        st.write(f"Debt repaid: ${total_debt_repaid:,.2f}M; remaining debt: ${remaining_debt:,.2f}M.")
    st.caption("Scenario analysis based on unvalidated model forecasts; not an investment recommendation.")
