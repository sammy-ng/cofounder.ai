import streamlit as st
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from tavily import TavilyClient
from typing import TypedDict
import re

# ---------------------------------------------------------
# LOAD KEYS
# ---------------------------------------------------------
load_dotenv()

# Page Config
st.set_page_config(page_title="AI CMO & Strategist", page_icon="🏛️", layout="wide")

# Initialize Session State
if "cmo_result" not in st.session_state:
    st.session_state["cmo_result"] = None

st.title("🏛️ Sarah: Chief Marketing Officer (Interactive)")
st.markdown("Generate a strategy, then chat with Sarah to refine it.")

# Tools
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)

# --- SHARED STATE ---
class AgentState(TypedDict):
    business_desc: str
    competitor: str
    budget: int
    context: str
    strategy_report: str
    execution_plan: str
    slide_html: str
    feedback: str       
    previous_run: dict 

# =========================================================
#  THE CLEANER (Updated with Regex Rescue)
# =========================================================
def extract_html_safely(full_text):
    # 1. Try to find the HTML block using Regex even if splits failed
    # We look for the start of the slide header and capture everything until the footer
    pattern = re.search(r'(<div class="slide-header">.*?<div class="slide-footer">.*?</div>)', full_text, re.DOTALL)
    
    if pattern:
        return pattern.group(1).strip()
    else:
        # Fallback: Just clean formatting
        return full_text.replace("```html", "").replace("```", "").strip()

# =========================================================
#  AGENT 1: THE RESEARCHER 
# =========================================================
def cmo_research_node(state: AgentState):
    if state.get("feedback"):
        return {"context": state["previous_run"]["context"]}

    status.update(label="Analyzing market landscape...", state="running")
    queries = [
        f"marketing channels for {state['business_desc']} 2024",
        f"customer acquisition cost for {state['business_desc']}",
        f"creative marketing ideas for {state['business_desc']}",
        f"{state['competitor']} marketing strategy weaknesses"
    ]
    combined_results = []
    for q in queries:
        try:
            results = tavily.search(query=q, max_results=2)
            combined_results.extend([r['content'] for r in results['results']])
        except:
            pass
    return {"context": "\n".join(combined_results)}

# =========================================================
#  AGENT 2: THE STRATEGIST (Bulletproof Parsing)
# =========================================================
def cmo_strategy_node(state: AgentState):
    status.update(label="Designing Strategy & Deck...", state="running")
    
    # We use a very distinct separator
    SPLIT_TOKEN = "<<SPLIT>>"
    
    task_1_instructions = """
    TASK 1: STRATEGY REPORT (Markdown)
    - Section A: The Verdict (Us vs Them).
    - Section B: Channel Allocation with rationale.
    - Section C: The "Unfair Advantage" Lever.
    """
    
    task_2_instructions = """
    TASK 2: EXECUTION PLAN (Markdown)
    - Detailed 4-Week Sprint (Week 1, Week 2, etc).
    - Specific daily/weekly actions.
    """
    
    task_3_instructions = """
    TASK 3: THE HTML SLIDE CONTENT
    Generate ONLY the inner HTML content. DO NOT write the wrapper.
    
    REQUIRED HTML STRUCTURE (Use exact classes):
    <div class="slide-header">
        <div class="slide-title">GO-TO-MARKET STRATEGY</div>
        <div class="slide-subtitle">FY2026 Q1 PLAN</div>
    </div>
    <div class="grid-2">
        <div class="content-box">
            <div class="box-title">The Opportunity</div>
            <div class="box-body">[Text]</div>
        </div>
        <div class="content-box">
            <div class="box-title">The Strategy</div>
            <div class="box-body">[Text]</div>
        </div>
    </div>
    <div class="grid-2">
        <div class="content-box">
            <div class="box-title">Key Channels</div>
            <div class="box-body"><ul><li>[Channel]: $[Amount]</li></ul></div>
        </div>
        <div class="content-box">
            <div class="box-title">The "Killer" Tactic</div>
            <div class="box-body">[Text]</div>
        </div>
    </div>
    <div class="metric-row">
        <div class="metric-card">
            <div class="metric-value">$[Total Budget]</div>
            <div class="metric-label">Monthly Spend</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">$[CAC]</div>
            <div class="metric-label">Proj. CAC</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">[Leads]</div>
            <div class="metric-label">Est. Leads/Mo</div>
        </div>
    </div>
    <div class="slide-footer">
        <div>CONFIDENTIAL STRATEGY DOC</div>
        <div>GENERATED BY AI CMO</div>
    </div>
    """

    common_instructions = f"""
    OUTPUT FORMAT INSTRUCTIONS:
    1. Write the Strategy Report.
    2. Write "{SPLIT_TOKEN}".
    3. Write the Execution Plan.
    4. Write "{SPLIT_TOKEN}".
    5. Write the HTML Code.
    
    DO NOT forget the "{SPLIT_TOKEN}" separator. It is critical.
    """

    if state.get("feedback"):
        prompt = f"""
        You are a CMO updating a strategy based on Feedback.
        ORIGINAL STRATEGY: {state['previous_run']['strategy_report']}
        ORIGINAL PLAN: {state['previous_run']['execution_plan']}
        FEEDBACK: "{state['feedback']}"
        
        INSTRUCTIONS:
        1. Rewrite Strategy Report fully (Maintain depth).
        2. Rewrite Execution Plan fully (Maintain detail).
        3. Regenerate HTML Slide.
        
        {task_3_instructions}
        
        {common_instructions}
        """
    else:
        prompt = f"""
        You are a Fortune 500 CMO.
        BUSINESS: {state['business_desc']}
        COMPETITOR: {state['competitor']}
        BUDGET: ${state['budget']}/month
        INTEL: {state['context']}
        
        {task_1_instructions}
        {task_2_instructions}
        {task_3_instructions}
        
        {common_instructions}
        """

    response = llm.invoke(prompt)
    
    # --- ROBUST PARSING LOGIC ---
    content = response.content
    
    if SPLIT_TOKEN in content:
        parts = content.split(SPLIT_TOKEN)
        report = parts[0]
        execution = parts[1] if len(parts) > 1 else "Error Parsing Execution Plan."
        # If the split worked, the HTML is in the last part
        raw_slide_content = parts[2] if len(parts) > 2 else ""
    else:
        # FALLBACK: If AI forgot the split token, we try to regex the parts
        report = "Error: The AI failed to separate the sections. Please try again."
        execution = "Error: The AI failed to separate the sections."
        raw_slide_content = content # Pass the whole thing to the extractor to find the HTML
        
    # Run the Regex Rescue to extract ONLY the HTML regardless of where it is
    clean_inner = extract_html_safely(raw_slide_content if raw_slide_content else content)
    
    if not clean_inner:
         clean_inner = "<div>Error generating slide visuals. Please click Update Strategy to try again.</div>"
    
    # --- THE WINNING CSS (Dark Cards, Blue Borders) ---
    final_slide_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
            background-color: transparent;
            margin: 0;
            padding: 20px;
            display: flex;
            justify-content: center;
        }}
        .slide-container {{
            background-color: white;
            width: 100%;
            max-width: 950px;
            padding: 40px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            border-top: 5px solid #2563eb; 
            color: #333;
        }}
        .slide-header {{
            border-bottom: 2px solid #e5e7eb;
            padding-bottom: 15px;
            margin-bottom: 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .slide-title {{
            font-size: 32px;
            font-weight: 800;
            color: #111827;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .slide-subtitle {{
            font-size: 14px;
            color: #6b7280;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .grid-2 {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 25px;
            margin-bottom: 25px;
        }}
        .content-box {{
            background-color: #f9fafb;
            padding: 20px;
            border-radius: 6px;
            border-left: 4px solid #2563eb; 
        }}
        .box-title {{
            font-size: 13px;
            font-weight: 700;
            color: #2563eb;
            margin-bottom: 8px;
            text-transform: uppercase;
        }}
        .box-body {{
            font-size: 14px;
            line-height: 1.5;
            color: #374151;
        }}
        ul {{ margin: 0; padding-left: 18px; }}
        li {{ margin-bottom: 4px; }}
        
        .metric-row {{
            display: flex;
            gap: 20px;
            margin-top: 30px;
        }}
        .metric-card {{
            background-color: #1f2937; 
            color: white;
            flex: 1;
            padding: 20px;
            border-radius: 6px;
            text-align: center;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .metric-value {{
            font-size: 28px;
            font-weight: 700;
            margin-bottom: 5px;
        }}
        .metric-label {{
            font-size: 11px;
            font-weight: 600;
            opacity: 0.9;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .slide-footer {{
            margin-top: 40px;
            border-top: 1px solid #e5e7eb;
            padding-top: 15px;
            display: flex;
            justify-content: space-between;
            font-size: 10px;
            color: #9ca3af;
            text-transform: uppercase;
        }}
    </style>
    </head>
    <body>
        <div class="slide-container">
            {clean_inner}
        </div>
    </body>
    </html>
    """
    
    return {
        "strategy_report": report, 
        "execution_plan": execution, 
        "slide_html": final_slide_html,
        "previous_run": {"strategy_report": report, "execution_plan": execution, "context": state.get("context", "")}
    }

# Build Graph
workflow = StateGraph(AgentState)
workflow.add_node("researcher", cmo_research_node)
workflow.add_node("cmo", cmo_strategy_node)
workflow.set_entry_point("researcher")
workflow.add_edge("researcher", "cmo")
workflow.add_edge("cmo", END)
app = workflow.compile()

# =========================================================
#  THE UI
# =========================================================
with st.sidebar:
    st.header("⚙️ Strategy Inputs")
    budget_input = st.slider("Monthly Budget", 1000, 50000, 5000, 1000)
    
    if st.session_state["cmo_result"]:
        st.markdown("---")
        st.subheader("💬 Give Feedback")
        user_feedback = st.text_area("Tell Sarah what to change:", placeholder="e.g. 'More events, less digital ads'")
        if st.button("🔄 Update Strategy"):
            with st.status("Refining Plan...", expanded=True) as status:
                current_state = st.session_state["cmo_result"]
                initial_state = {
                    "business_desc": "", 
                    "competitor": "",
                    "budget": budget_input,
                    "feedback": user_feedback,
                    "previous_run": current_state["previous_run"],
                    "context": current_state.get("context", "")
                }
                new_result = app.invoke(initial_state)
                st.session_state["cmo_result"] = new_result
                status.update(label="Updated!", state="complete", expanded=False)
                st.rerun()

col1, col2 = st.columns(2)
with col1:
    biz_input = st.text_area("Business Description", height=100, value="A luxury SUV rental fleet (Land Rover Defenders) in Burlingame, CA.")
with col2:
    comp_input = st.text_input("Main Competitor", value="Hertz Prestige Collection")

if not st.session_state["cmo_result"]:
    if st.button("🚀 Build Go-To-Market Plan"):
        with st.status("The CMO is thinking...", expanded=True) as status:
            initial_state = {
                "business_desc": biz_input,
                "competitor": comp_input,
                "budget": budget_input,
                "context": "",
                "feedback": None,
                "previous_run": {}
            }
            result = app.invoke(initial_state)
            st.session_state["cmo_result"] = result
            status.update(label="Complete", state="complete", expanded=False)
            st.rerun()

# Output Display
if st.session_state["cmo_result"]:
    res = st.session_state["cmo_result"]
    
    st.success("Strategy Ready. Check the tabs below.")
    
    tab1, tab2, tab3 = st.tabs(["📊 Strategy Report", "🗓️ Execution Plan", "🖥️ Pitch Slide"])
    
    with tab1:
        st.markdown(res['strategy_report'])
    with tab2:
        st.markdown(res['execution_plan'])
    with tab3:
        st.caption("Auto-generated Slide. Screenshot to use.")
        st.components.v1.html(res['slide_html'], height=900, scrolling=True)
        
    if st.button("Start Over"):
        st.session_state["cmo_result"] = None
        st.rerun()