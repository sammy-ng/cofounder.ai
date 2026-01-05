import streamlit as st
import os
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from tavily import TavilyClient
from typing import TypedDict

# ---------------------------------------------------------
# LOAD KEYS FROM .ENV
# ---------------------------------------------------------
from dotenv import load_dotenv
load_dotenv()  # This reads your .env file

# No need to set OPENAI_API_KEY manually; the library finds it automatically.
# For Tavily, we grab it securely:
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Page Setup
st.set_page_config(page_title="AI Chief Marketing Officer", page_icon="🏛️", layout="wide")
st.title("🏛️ Sarah: AI Chief Marketing Officer")
st.markdown("I build comprehensive Go-To-Market strategies, not just social posts.")

# Tools
tavily = TavilyClient(api_key=TAVILY_API_KEY)
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)

# --- SHARED STATE ---
class AgentState(TypedDict):
    business_desc: str  # What we do
    competitor: str     # Who we fight
    context: str        # Research data
    cmo_report: str     # The full strategy
    channel_plan: str   # Specific channel breakdown

# =========================================================
#  AGENT 1: THE CMO RESEARCHER (The Eye of Sauron)
# =========================================================
def cmo_research_node(state: AgentState):
    status.update(label="Analyzing market landscape...", state="running")
    biz = state['business_desc']
    comp = state['competitor']
    
    # We broaden the search beyond just "reviews"
    queries = [
        f"How does {comp} acquire customers marketing strategy",
        f"marketing channels for {biz} industry trends 2024",
        f"creative marketing ideas for {biz} offline and online",
        f"{comp} partnerships sponsorships events"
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
#  AGENT 2: THE CHANNEL ARCHITECT (The Brain)
# =========================================================
def cmo_strategy_node(state: AgentState):
    status.update(label="Developing Go-To-Market Strategy...", state="running")
    
    prompt = f"""
    You are a Fortune 500 CMO (Chief Marketing Officer).
    
    MY BUSINESS: {state['business_desc']}
    COMPETITOR: {state['competitor']}
    MARKET INTEL: {state['context']}
    
    OBJECTIVE: 
    Create a comprehensive Go-To-Market Strategy. 
    You must move BEYOND social media. Consider:
    - Paid Ads (Google/Meta/LinkedIn)
    - Offline/Local (Events, Mailers, Billboards)
    - Partnerships (B2B, Affiliates)
    - Sales (Cold Outbound)
    
    OUTPUT FORMAT (Use Markdown):
    
    ## 1. The Verdict
    How does the competitor win? (e.g. "They rely on cheap prices and SEO").
    How do WE win? (e.g. "We win on white-glove service and local partnerships").
    
    ## 2. Channel Allocation (The Pie Chart)
    Recommend a budget split (must add up to 100%).
    Example: 
    - 40% Google Ads (Capture Intent)
    - 30% Local Partnerships (Concierge Referrals)
    - 30% Instagram (Brand Awareness)
    
    ## 3. The "Unfair Advantage" Tactic
    Give one HIGH-IMPACT creative idea that isn't just "buying ads." 
    (e.g., "Host a 'Supercars & Coffee' event for local tech executives").
    """
    
    response = llm.invoke(prompt)
    return {"cmo_report": response.content}

# Build the Graph
workflow = StateGraph(AgentState)
workflow.add_node("researcher", cmo_research_node)
workflow.add_node("cmo", cmo_strategy_node)
workflow.set_entry_point("researcher")
workflow.add_edge("researcher", "cmo")
workflow.add_edge("cmo", END)
app = workflow.compile()

# =========================================================
#  THE DASHBOARD UI
# =========================================================

col1, col2 = st.columns(2)

with col1:
    st.subheader("Your Business")
    biz_input = st.text_area("Describe your business", height=100, 
        value="A luxury SUV rental fleet (Land Rover Defenders) based in Burlingame, CA. Targeting tech executives and affluent tourists.")
    
with col2:
    st.subheader("The Enemy")
    comp_input = st.text_input("Main Competitor", value="Hertz Prestige Collection")

if st.button("Generate CMO Strategy"):
    with st.status("The CMO is thinking...", expanded=True) as status:
        initial_state = {
            "business_desc": biz_input,
            "competitor": comp_input,
            "context": "",
            "cmo_report": "",
            "channel_plan": ""
        }
        result = app.invoke(initial_state)
        status.update(label="Strategy Ready", state="complete", expanded=False)
    
    st.markdown("---")
    st.markdown(result['cmo_report'])