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

# Set up the Page
st.set_page_config(page_title="AI Ghostwriter", page_icon="👻", layout="wide")

# Sidebar for "Training Data"
with st.sidebar:
    st.header("🧠 Brand Voice Training")
    st.markdown("Paste 2-3 examples of your best posts so Sarah learns your style.")
    example_1 = st.text_area("Example Post #1", height=100, placeholder="Just shipped a new feature...")
    example_2 = st.text_area("Example Post #2", height=100, placeholder="Unpopular opinion: ...")

st.title("👻 Sarah: The Style-Aware Marketer")
st.markdown("I research topics and write content that sounds exactly like **YOU**.")

# Initialize Tools
tavily = TavilyClient(api_key=TAVILY_API_KEY)
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)

# --- THE LOGIC ---
class AgentState(TypedDict):
    task: str
    style_examples: str # The user's past posts
    style_guide: str    # The extracted rules (DNA)
    context: str        # Search results
    draft: str
    critique: str
    revision_count: int

# NODE 1: The Style Analyst (New!)
# Extracts the "DNA" of your writing
def analyze_style_node(state: AgentState):
    status.update(label="Analyzing your writing style...", state="running")
    examples = state['style_examples']
    
    if not examples:
        return {"style_guide": "Standard Professional Tone"}
    
    prompt = f"""
    You are a Linguistic Expert. Analyze these writing samples from a user:
    
    --- SAMPLES ---
    {examples}
    --- END SAMPLES ---
    
    Identify the specific writing style elements:
    1. Sentence structure (Short/punchy vs long/flowery?)
    2. Emoji usage (None? Sparse? Heavy?)
    3. Formatting (Bullet points? Line breaks?)
    4. Tone (Sarcastic? Motivational? Educational?)
    
    Output a concise "Style Guide" paragraph describing how to mimic this person.
    """
    response = llm.invoke(prompt)
    return {"style_guide": response.content}

# NODE 2: The Researcher
def research_node(state: AgentState):
    status.update(label="Browsing the web...", state="running")
    query = state['task']
    try:
        results = tavily.search(query=query, max_results=3)
        context_data = "\n".join([r['content'] for r in results['results']])
    except:
        context_data = "No search results found."
    return {"context": context_data}

# NODE 3: The Writer (Now uses the Style Guide)
def writer_node(state: AgentState):
    status.update(label="Ghostwriting...", state="running")
    prompt = f"""
    You are a Ghostwriter. 
    
    USER TASK: {state['task']}
    RESEARCH DATA: {state['context']}
    
    CRITICAL INSTRUCTION - BRAND VOICE:
    Follow this Style Guide strictly:
    {state['style_guide']}
    
    PREVIOUS CRITIQUE (If any): {state.get('critique')}
    
    Write the post now.
    """
    response = llm.invoke(prompt)
    return {"draft": response.content, "revision_count": state.get("revision_count", 0) + 1}

# NODE 4: The Critic (Checks against the Style Guide)
def critic_node(state: AgentState):
    status.update(label="Checking brand alignment...", state="running")
    draft = state['draft']
    style_guide = state['style_guide']
    
    # We ask the AI to judge if the draft matches the style guide
    prompt = f"""
    You are a Brand Guardian.
    
    STYLE GUIDE: {style_guide}
    CURRENT DRAFT: {draft}
    
    Does the draft match the Style Guide? 
    If yes, output "APPROVED".
    If no, output specific feedback on how to fix the tone/style.
    """
    response = llm.invoke(prompt)
    
    if "APPROVED" in response.content:
        return {"critique": None}
    else:
        return {"critique": response.content}

# Build Graph
workflow = StateGraph(AgentState)
workflow.add_node("style_analyst", analyze_style_node)
workflow.add_node("researcher", research_node)
workflow.add_node("writer", writer_node)
workflow.add_node("critic", critic_node)

# Flow: Style -> Research -> Write -> Critic
workflow.set_entry_point("style_analyst")
workflow.add_edge("style_analyst", "researcher")
workflow.add_edge("researcher", "writer")
workflow.add_edge("writer", "critic")

def decide_next_step(state):
    if state.get('critique') is None:
        return END
    elif state['revision_count'] > 3:
        return END
    else:
        return "writer"

workflow.add_conditional_edges("critic", decide_next_step)
app = workflow.compile()

# --- THE UI ---
user_input = st.text_input("What should I post about?", placeholder="e.g., Thoughts on AI agents")

if st.button("Generate Post"):
    # Combine the sidebar examples
    examples = f"{example_1}\n---\n{example_2}"
    
    with st.status("Starting Engine...", expanded=True) as status:
        initial_state = {
            "task": user_input,
            "style_examples": examples if len(examples) > 10 else "",
            "style_guide": "",
            "draft": "",
            "revision_count": 0,
            "critique": "",
            "context": ""
        }
        result = app.invoke(initial_state)
        status.update(label="Complete!", state="complete", expanded=False)
    
    # Show the "extracted DNA" so the user trusts the process
    with st.expander("See Extracted Style Guide"):
        st.info(result['style_guide'])
        
    st.subheader("Final Draft:")
    st.write(result['draft'])