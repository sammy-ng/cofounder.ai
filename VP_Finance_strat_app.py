import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import json
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

# --- 1. SETUP & PERSISTENT MEMORY ---
DB_FILE = "finance_expert_profile.json"

def load_profile():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f: return json.load(f)
        except: return {}
    # Default Starting Slate
    return {"new_users": 100, "churn_rate": 0.1, "price": 50, "ad_spend": 1000, "months": 12, "last_intent": None}

def save_profile(data):
    with open(DB_FILE, "w") as f: json.dump(data, f, indent=2)

# --- 2. THE VISUAL ENGINE ---
def generate_financial_slide_html(metrics, analysis, title="Financial Summary"):
    return f"""
    <div style="font-family: 'Helvetica Neue', Arial, sans-serif; background: #f8fafc; padding: 25px; border-top: 5px solid #10b981; border-radius: 8px; color: #1e293b; border: 1px solid #e2e8f0;">
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #cbd5e1; padding-bottom: 10px; margin-bottom: 20px;">
            <div style="font-size: 20px; font-weight: 800; color: #0f172a; text-transform: uppercase;">{title}</div>
            <div style="font-size: 11px; color: #64748b; font-weight: 600;">EXIT POSITION: M{metrics.get('months', 12)}</div>
        </div>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin-bottom: 20px;">
            <div style="background: white; padding: 15px; border-radius: 6px; border: 1px solid #e2e8f0; text-align: center;">
                <div style="font-size: 18px; font-weight: 700; color: #065f46;">${metrics.get('total_rev', 0):,.0f}</div>
                <div style="font-size: 10px; color: #64748b; text-transform: uppercase;">Total Cum. Revenue</div>
            </div>
            <div style="background: white; padding: 15px; border-radius: 6px; border: 1px solid #e2e8f0; text-align: center;">
                <div style="font-size: 18px; font-weight: 700; color: #b91c1c;">${metrics.get('total_spend', 0):,.0f}</div>
                <div style="font-size: 10px; color: #64748b; text-transform: uppercase;">Total Ad Spend</div>
            </div>
            <div style="background: white; padding: 15px; border-radius: 6px; border: 1px solid #e2e8f0; text-align: center;">
                <div style="font-size: 18px; font-weight: 700; color: #0369a1;">{metrics.get('total_users', 0):,.0f}</div>
                <div style="font-size: 10px; color: #64748b; text-transform: uppercase;">Ending MAU</div>
            </div>
        </div>
        <div style="background: white; border-left: 4px solid #334155; padding: 15px; border-radius: 4px;">
            <div style="font-weight: 700; font-size: 12px; margin-bottom: 5px; text-transform: uppercase; color: #475569;">CFO Executive Analysis</div>
            <div style="font-size: 13px; line-height: 1.5; color: #334155;">{analysis}</div>
        </div>
    </div>
    """

# --- 3. THE EXPERT LOGIC ENGINE ---
def run_finance_agent(user_input):
    profile = load_profile()
    user_input_l = user_input.lower()
    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=st.secrets["OPENAI_API_KEY"])

    # --- HARD TRIGGER DETECTION ---
    is_cohort_request = any(word in user_input_l for word in ["cohort", "retention", "heatmap"])
    is_burn_request = any(word in user_input_l for word in ["burn", "runway", "cash"])
    is_numeric_update = any(char.isdigit() for char in user_input) and len(user_input) < 40
    
    # FORCED BRANCH: COHORT
    if is_cohort_request or (is_numeric_update and profile.get("last_intent") == "cohort_interview"):
        
        # INTERVIEW GATE: If no new data, ask for it but stay in this loop
        if not any(char.isdigit() for char in user_input):
            profile["last_intent"] = "cohort_interview"
            save_profile(profile)
            return ("To build your **Full Revenue & Retention Model**, please provide:\n"
                    "1. **Monthly New Users**\n2. **Monthly Churn %**\n3. **Monthly Price per User**\n4. **Monthly Ad Spend**\n5. **Timeline**")

        # DATA EXTRACTION
        extraction_prompt = f"""
        Current Specs: {profile}
        User Update: '{user_input}'
        Return a single JSON with updated values for: new_users, churn_rate, price, ad_spend, months.
        Convert percentages (60% -> 0.6) and currency ($100 -> 100).
        """
        raw_data = llm.invoke([HumanMessage(content=extraction_prompt)]).content
        data = json.loads(raw_data.replace("```json", "").replace("```", "").strip())
        
        # Update Profile
        for k, v in data.items(): profile[k] = v
        profile["last_intent"] = None
        save_profile(profile)
        
        n_users, n_months, price, ad_spend = profile['new_users'], profile['months'], profile['price'], profile['ad_spend']
        churn = profile['churn_rate']
        
        # CALCULATIONS
        retention_matrix, monthly_active_users, monthly_revenue, cumulative_revenue = [], [0]*n_months, [0]*n_months, []
        cumulative_spend = [(ad_spend * (i+1)) for i in range(n_months)]
        fig_revenue_monthly = go.Figure()

        for row in range(n_months):
            cohort_rev = []
            row_retention = [None] * n_months
            for col in range(n_months - row):
                rem = n_users * ((1 - churn) ** col)
                row_retention[row + col] = round(((1 - churn) ** col) * 100, 1)
                monthly_active_users[row + col] += rem
                rev = rem * price
                monthly_revenue[row + col] += rev
                cohort_rev.append(rev)
            retention_matrix.append(row_retention)
            fig_revenue_monthly.add_trace(go.Bar(name=f"Cohort M{row+1}", x=[f"M{i+1}" for i in range(n_months)], y=[0]*row + cohort_rev))

        curr_cum = 0
        for r in monthly_revenue:
            curr_cum += r
            cumulative_revenue.append(curr_cum)

        # Build Charts
        fig_cum = go.Figure()
        fig_cum.add_trace(go.Scatter(x=[f"M{i+1}" for i in range(n_months)], y=cumulative_revenue, name="Cum. Revenue", line=dict(color='#10b981', width=4), mode='lines+markers+text', text=[f"${v/1000:.1f}k" for v in cumulative_revenue], textposition="top left"))
        fig_cum.add_trace(go.Scatter(x=[f"M{i+1}" for i in range(n_months)], y=cumulative_spend, name="Cum. Ad Spend", line=dict(color='#ff4b4b', width=2, dash='dash')))
        
        fig_heatmap = go.Figure(data=go.Heatmap(z=retention_matrix, x=[f"Age M{i}" for i in range(n_months)], y=[f"Cohort {i+1}" for i in range(n_months)], colorscale='YlGn', texttemplate="%{z}%", showscale=False))
        for i, total in enumerate(monthly_active_users):
            fig_heatmap.add_annotation(x=f"Age M{i}", y=-0.5, text=f"<b>Total: {int(total)}</b>", showarrow=False, yshift=-20, font=dict(color="#0369a1"))
        
        metrics = {"months": n_months, "total_rev": cumulative_revenue[-1], "total_spend": cumulative_spend[-1], "total_users": monthly_active_users[-1]}
        analysis = f"Model Rerun: Price **${price}** | Churn **{churn*100:.0f}%**. Total Exit Revenue is **${cumulative_revenue[-1]:,.0f}**."
        
        return {"type": "chart", "chart": fig_heatmap, "chart_2": fig_revenue_monthly, "chart_3": fig_cum, "html": generate_financial_slide_html(metrics, analysis), "content": f"### 📊 Strategic Audit: Price ${price} | Churn {churn*100:.0f}%"}

    # DEFAULT CONSULTANT (only if no trigger found)
    return llm.invoke([HumanMessage(content=f"Persona: CFO. Answer concisely: {user_input}")]).content

# --- 4. STREAMLIT UI ---
st.set_page_config(page_title="AI VP of Finance", layout="wide")
st.title("🏦 AI VP of Finance")

if "messages" not in st.session_state: st.session_state["messages"] = []

for i, msg in enumerate(st.session_state["messages"]):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if isinstance(msg, dict) and "chart" in msg:
            st.plotly_chart(msg["chart"], use_container_width=True)
            st.plotly_chart(msg["chart_2"], use_container_width=True)
            st.plotly_chart(msg["chart_3"], use_container_width=True)
            st.components.v1.html(msg["html"], height=300)

if user_input := st.chat_input("Input metrics or 'Update price to $100'..."):
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"): st.write(user_input)
    with st.spinner("CFO processing..."): response = run_finance_agent(user_input)
    
    if isinstance(response, dict) and response.get("type") == "chart":
        new_msg = {"role": "assistant", "content": response["content"], "chart": response["chart"], "chart_2": response["chart_2"], "chart_3": response["chart_3"], "html": response["html"]}
    else:
        new_msg = {"role": "assistant", "content": response}
    st.session_state["messages"].append(new_msg)
    st.rerun()