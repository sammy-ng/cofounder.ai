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

# Page Config
st.set_page_config(page_title="AI VP of Marketing", page_icon="👔", layout="wide")
st.title("👔 Sarah: AI VP of Marketing")

# Sidebar for Global Settings
with st.sidebar:
    st.header("🧠 Brand Memory")
    st.info("Sarah remembers your strategy across tabs.")

# Initialize Tools
tavily = TavilyClient(api_key=TAVILY_API_KEY)
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)

# --- THE SHARED STATE ---
class AgentState(TypedDict):
    task: str           # User Input
    competitor_name: str # For Strategy Tab
    style_guide: str    # For Content Tab
    context: str        # Research Data
    draft: str          # Final Output
    critique: str       # Feedback
    revision_count: int

# =========================================================
#  AGENT 1: THE STRATEGIST (Competitor Analysis)
# =========================================================
def competitor_research_node(state: AgentState):
    status.update(label="Spying on the competition...", state="running")
    target = state['competitor_name']
    
    # We run 3 specific strategic searches
    queries = [
        f"{target} pricing and features",
        f"{target} customer reviews complaints negative feedback",
        f"{target} marketing value proposition"
    ]
    
    combined_results = []
    for q in queries:
        try:
            results = tavily.search(query=q, max_results=2)
            combined_results.extend([r['content'] for r in results['results']])
        except:
            pass
            
    return {"context": "\n".join(combined_results)}

def swot_analyst_node(state: AgentState):
    status.update(label="Building Battlecard...", state="running")
    prompt = f"""
    You are a VP of Marketing conducting a SWOT analysis.
    
    COMPETITOR: {state['competitor_name']}
    INTEL: {state['context']}
    
    INSTRUCTIONS:
    1. Analyze their Weaknesses (look for complaints, high price, missing features).
    2. Analyze their Strengths (what are they good at?).
    3. Define OUR Opportunity (How do we position against them?).
    
    OUTPUT FORMAT:
    Return a Markdown table for SWOT. 
    Then, write a specific "Attack Plan": 3 bullet points on how we steal their customers.
    """
    response = llm.invoke(prompt)
    return {"draft": response.content}

# Strategy Graph
strategy_workflow = StateGraph(AgentState)
strategy_workflow.add_node("research", competitor_research_node)
strategy_workflow.add_node("analyst", swot_analyst_node)
strategy_workflow.set_entry_point("research")
strategy_workflow.add_edge("research", "analyst")
strategy_workflow.add_edge("analyst", END)
strategy_app = strategy_workflow.compile()


# =========================================================
#  AGENT 2: THE GHOSTWRITER (Content Creation)
# =========================================================
# (This is your existing logic, simplified for the new structure)
def content_research_node(state: AgentState):
    status.update(label="Researching topic...", state="running")
    results = tavily.search(query=state['task'], max_results=3)
    return {"context": "\n".join([r['content'] for r in results['results']])}

def writer_node(state: AgentState):
    status.update(label="Writing draft...", state="running")
    prompt = f"""
    Act as a Content Creator.
    Topic: {state['task']}
    Research: {state['context']}
    Write a LinkedIn post.
    """
    response = llm.invoke(prompt)
    return {"draft": response.content}

content_workflow = StateGraph(AgentState)
content_workflow.add_node("research", content_research_node)
content_workflow.add_node("writer", writer_node)
content_workflow.set_entry_point("research")
content_workflow.add_edge("research", "writer")
content_workflow.add_edge("writer", END)
content_app = content_workflow.compile()


# =========================================================
#  THE UI (Tabs)
# =========================================================
tab_strategy, tab_content = st.tabs(["♟️ Strategy Room", "✍️ Content Studio"])

# TAB 1: STRATEGY
with tab_strategy:
    st.subheader("Competitor Battlecard Generator")
    st.markdown("Identify the enemy's weaknesses to define our positioning.")
    
    competitor = st.text_input("Competitor Name", placeholder="e.g. Salesforce, Tesla, Starbucks")
    
    if st.button("Analyze Competitor"):
        with st.status("Gathering Intelligence...", expanded=True) as status:
            state = {"competitor_name": competitor, "task": "", "context": "", "draft": ""}
            result = strategy_app.invoke(state)
            status.update(label="Battlecard Ready", state="complete", expanded=False)
        
        st.markdown(result['draft'])

# TAB 2: CONTENT
with tab_content:
    st.subheader("Viral Post Generator")
    topic = st.text_input("Topic", placeholder="e.g. Launching our new feature")
    
    if st.button("Generate Post"):
        with st.status("Creating...", expanded=True) as status:
            state = {"task": topic, "competitor_name": "", "context": "", "draft": ""}
            result = content_app.invoke(state)
            status.update(label="Done", state="complete", expanded=False)
            
        st.info(result['draft'])