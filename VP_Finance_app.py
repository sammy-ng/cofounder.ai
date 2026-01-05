import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

st.set_page_config(page_title="AI VP of Finance", page_icon="📈", layout="wide")

# Initialize Session State
if "financial_data" not in st.session_state:
    st.session_state["financial_data"] = None

llm = ChatOpenAI(model="gpt-4o", temperature=0)

# =========================================================
#  HELPER: STRATEGIC SLIDE
# =========================================================
def generate_strategic_slide(metrics, analysis, recommendation):
    color = "#10b981" if metrics['new_runway'] > 12 else "#ef4444"
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{ font-family: 'Helvetica Neue', Arial; background: white; padding: 30px; }}
        .header {{ border-bottom: 4px solid {color}; padding-bottom: 10px; margin-bottom: 20px; }}
        .title {{ font-size: 24px; font-weight: 800; color: #111827; text-transform: uppercase; }}
        .subtitle {{ font-size: 14px; color: #6b7280; font-weight: 600; }}
        .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }}
        .box {{ background: #f9fafb; padding: 15px; border-radius: 6px; border-left: 3px solid #d1d5db; }}
        .box-title {{ font-size: 11px; font-weight: 700; color: #374151; text-transform: uppercase; margin-bottom: 5px; }}
        .box-val {{ font-size: 18px; font-weight: 600; color: #111827; }}
        .rec-box {{ background: #fffbeb; border: 1px solid #fcd34d; padding: 15px; border-radius: 6px; }}
        .rec-title {{ color: #b45309; font-weight: 700; font-size: 12px; text-transform: uppercase; margin-bottom: 5px; }}
        .rec-body {{ font-size: 14px; color: #78350f; line-height: 1.4; }}
    </style>
    </head>
    <body>
        <div class="header">
            <div class="title">Strategic Financial Plan</div>
            <div class="subtitle">SCENARIO: {metrics['scenario_name']}</div>
        </div>
        <div class="grid">
            <div class="box">
                <div class="box-title">Cash Impact (YoY)</div>
                <div class="box-val">${metrics['savings']:,.0f}</div>
            </div>
             <div class="box">
                <div class="box-title">New Runway</div>
                <div class="box-val" style="color: {color}">{metrics['new_runway']:.1f} Months</div>
            </div>
        </div>
        <div class="rec-box">
            <div class="rec-title">VP Strategic Analysis</div>
            <div class="rec-body">{analysis}</div>
        </div>
        <br>
        <div class="rec-box" style="background: #eff6ff; border-color: #93c5fd;">
            <div class="rec-title" style="color: #1e40af;">Specific Recommendations</div>
            <div class="rec-body">{recommendation}</div>
        </div>
    </body>
    </html>
    """

# =========================================================
#  SIDEBAR: STRATEGIC CONTROLS
# =========================================================
st.title("📈 AI VP of Finance: Strategic Planner")

with st.sidebar:
    st.header("1. Data Source")
    uploaded_file = st.file_uploader("Upload 'complex_startup_expenses.csv'", type=["csv"])
    
    if uploaded_file:
        st.session_state["financial_data"] = pd.read_csv(uploaded_file)
        st.success("Financials Loaded")

    st.markdown("---")
    st.header("2. Capital Position")
    start_cash = st.number_input("Cash on Hand ($)", value=1000000, step=10000)
    
    st.markdown("---")
    st.header("3. Headcount Simulator")
    st.info("Simulate adding/removing roles.")
    
    # New Hire Logic
    hire_role = st.text_input("Role Name", value="Senior Engineer")
    hire_salary = st.number_input("Annual Salary ($)", value=150000, step=5000)
    hire_start_month = st.slider("Start Month", 1, 12, 6)
    hire_count = st.number_input("Headcount", 1, 5, 1)
    
    st.markdown("---")
    st.header("4. OpEx Levers")
    cut_marketing = st.slider("Marketing Spend Adjust (%)", -50, 50, 0)
    cut_software = st.slider("Software/Server Adjust (%)", -50, 50, 0)

# =========================================================
#  MAIN LOGIC
# =========================================================
if st.session_state["financial_data"] is not None:
    df = st.session_state["financial_data"].copy()
    
    # 1. Identify Categories
    payroll_cols = [c for c in df.columns if "Payroll" in c]
    marketing_cols = [c for c in df.columns if "Marketing" in c]
    software_cols = [c for c in df.columns if "Software" in c or "AWS" in c]
    other_cols = [c for c in df.columns if c not in payroll_cols + marketing_cols + software_cols + ["Month"]]
    
    # 2. CALCULATE BASELINE (Before changes)
    df["Base_Burn"] = df[payroll_cols + marketing_cols + software_cols + other_cols].sum(axis=1)
    
    # 3. APPLY ADJUSTMENTS (The Strategy)
    
    # A. OpEx Cuts
    for col in marketing_cols:
        df[col] = df[col] * (1 + (cut_marketing/100))
    for col in software_cols:
        df[col] = df[col] * (1 + (cut_software/100))
        
    # B. Headcount Simulation (New Hires)
    monthly_cost_per_head = (hire_salary * 1.2) / 12
    total_new_hire_cost = []
    
    for i in range(1, 13):
        if i >= hire_start_month:
            total_new_hire_cost.append(monthly_cost_per_head * hire_count)
        else:
            total_new_hire_cost.append(0)
            
    df["New_Hires_Cost"] = total_new_hire_cost
    
    # 4. CALCULATE NEW SCENARIO
    df["Projected_Burn"] = df[payroll_cols + marketing_cols + software_cols + other_cols].sum(axis=1) + df["New_Hires_Cost"]
    
    # 5. RUNWAY CALC
    base_runway = start_cash / df["Base_Burn"].mean()
    proj_runway = start_cash / df["Projected_Burn"].mean()
    
    # 6. VISUALIZATION
    st.subheader("Scenario Comparison: Base vs. Strategic Plan")
    
    months = df["Month"].tolist()
    cash_base = []
    cash_proj = []
    
    # --- NEW: Formatted Label Lists ---
    labels_base = []
    labels_proj = []
    
    curr_b = start_cash
    curr_p = start_cash
    
    for b, p in zip(df["Base_Burn"], df["Projected_Burn"]):
        curr_b -= b
        curr_p -= p
        cash_base.append(curr_b)
        cash_proj.append(curr_p)
        
        # Create text labels like "$950k"
        labels_base.append(f"${curr_b/1000:.0f}k")
        labels_proj.append(f"${curr_p/1000:.0f}k")

    fig = go.Figure()
    
    # Base Line (Grey) - Labels BELOW
    fig.add_trace(go.Scatter(
        x=months, 
        y=cash_base, 
        name='Baseline',
        mode='lines+markers+text',       # Text enabled
        text=labels_base,                # The labels
        textposition='bottom center',    # Below the line
        textfont=dict(size=10, color='gray'),
        line=dict(color='gray', width=2, dash='dot')
    ))
    
    # Strategic Line (Colored) - Labels ABOVE
    line_color = '#10b981' if cash_proj[-1] > 0 else '#ef4444'
    fig.add_trace(go.Scatter(
        x=months, 
        y=cash_proj, 
        name='Strategic Plan',
        mode='lines+markers+text',       # Text enabled
        text=labels_proj,                # The labels
        textposition='top center',       # Above the line
        textfont=dict(size=12, color=line_color, weight='bold'), # Bigger & Bolder
        line=dict(color=line_color, width=4)
    ))
    
    fig.update_layout(
        title="Cash Flow Impact Analysis",
        yaxis_title="Cash Balance ($)",
        # Move legend to bottom so it doesn't overlap labels
        legend=dict(orientation="h", y=-0.2), 
        margin=dict(t=50, b=50),
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # 7. AI STRATEGY AGENT
    if st.button("Generate VP Strategic Analysis"):
        with st.status("Analyzing Spend Composition & Strategy...", expanded=True):
            
            # Prepare Data Context for AI
            total_spend = df["Projected_Burn"].sum()
            payroll_pct = (df[payroll_cols].sum().sum() + sum(total_new_hire_cost)) / total_spend
            marketing_pct = df[marketing_cols].sum().sum() / total_spend
            software_pct = df[software_cols].sum().sum() / total_spend
            
            prompt = f"""
            Act as a VP of Finance for a startup.
            
            FINANCIAL CONTEXT:
            - Starting Cash: ${start_cash}
            - Base Runway: {base_runway:.1f} months
            - New Runway: {proj_runway:.1f} months
            
            STRATEGIC CHANGES MADE:
            - Hiring: {hire_count} x {hire_role} starting Month {hire_start_month}
            - Marketing Adjust: {cut_marketing}%
            - Software Adjust: {cut_software}%
            
            SPEND COMPOSITION (Risk Analysis):
            - Payroll: {payroll_pct:.1%} of total spend
            - Marketing: {marketing_pct:.1%} of total spend
            - Software/Infra: {software_pct:.1%} of total spend
            
            TASK 1: ANALYSIS
            Analyze the impact of these changes. Are we hiring too aggressively? Is the marketing cut dangerous?
            
            TASK 2: RECOMMENDATIONS
            Give 3 specific, tactical recommendations based on the Spend Composition. 
            (e.g., If Software is high, suggest Reserved Instances. If Payroll is high, suggest freezing hires).
            
            OUTPUT FORMAT:
            Analysis
            ---SPLIT---
            Recommendations
            """
            
            response = llm.invoke(prompt)
            parts = response.content.split("---SPLIT---")
            analysis = parts[0]
            recommendation = parts[1] if len(parts) > 1 else "No specific recommendations."
            
            # Slide Metrics
            metrics = {
                "scenario_name": "Strategic Hiring & OpEx",
                "savings": cash_proj[-1] - cash_base[-1],
                "new_runway": proj_runway
            }
            
            slide_html = generate_strategic_slide(metrics, analysis, recommendation)
            st.components.v1.html(slide_html, height=600, scrolling=True)

else:
    st.warning("Please run the 'Data Generator' script first, then upload the CSV in the sidebar.")