import streamlit as st
from typing import TypedDict, List
from langgraph.graph import StateGraph, END

# --- 1. DEFINE STATE (Must be at the top) ---
class AgentState(TypedDict):
    messages: List[str]
    next_step: str

# --- 2. DEFINE NODES ---

def intake_node(state: AgentState):
    """The starting node that diagnoses the user's problem."""
    msg = """
    I am your Fractional CMO Agent. To build your strategy, I need to identify your primary bottleneck.
    
    **Which stage describes you best right now?**
    
    1. **Obscurity (Pre-Product/Launch):** "Nobody knows we exist yet."
    2. **Trust (MVP Live):** "People visit our site, but they aren't trying/buying."
    3. **Scale (Growth):** "We have customers, but we need to grow faster."
    
    *(Type 1, 2, or 3 below)*
    """
    # We return the message and set the next step to 'wait' so the router knows to listen
    return {"messages": [msg], "next_step": "wait_for_input"}

def obscurity_strategy(state: AgentState):
    """Strategy for Option 1: The Mint.com Protocol"""
    plan = """
    **Strategy: The 'Mint.com' Protocol (Content-First)**
    
    Since you are fighting obscurity, we won't sell features; we will sell value.
    
    1. **The 'Hair on Fire' Blog:** Start a blog/newsletter solving adjacent problems (e.g., if selling fintech, write about 'Saving money on student loans').
    2. **Viral Waitlist:** Build a landing page that gives 'VIP status' for early referrals.
    3. **Target:** Do not launch until you have 1,000 emails.
    """
    return {"messages": [plan], "next_step": END}

def trust_strategy(state: AgentState):
    """Strategy for Option 2: Social Proof"""
    plan = """
    **Strategy: The 'Bandwagon' Effect (Trust Building)**
    
    Your product works, but nobody wants to be the 'guinea pig'.
    
    1. **Manufacture Trust:** Give the product away for free to 5 influencers in exchange for a public review.
    2. **Case Studies:** Write one detailed story about how a beta user solved their problem.
    3. **Guarantee:** Offer a '110% money-back' guarantee to remove risk.
    """
    return {"messages": [plan], "next_step": END}

def scale_strategy(state: AgentState):
    """Strategy for Option 3: Paid & Optimization"""
    plan = """
    **Strategy: The 'Fuel on the Fire' (Scaling)**
    
    You have product-market fit. Now we pay for speed.
    
    1. **Channel Focus:** Pick ONE paid channel (Google Ads OR LinkedIn) and spend $500 to test CAC (Cost Acquisition).
    2. **Retargeting:** Install pixels to show ads to people who visited but didn't buy.
    3. **Referral Program:** Pay your existing users to bring new ones.
    """
    return {"messages": [plan], "next_step": END}

# --- 3. DEFINE ROUTER ---

def router(state: AgentState):
    """Decides which node to run next based on user input."""
    # Get the last message sent by the USER
    last_message = state["messages"][-1]
    
    # Simple logic to check what the user typed
    if "1" in last_message or "obscurity" in last_message.lower():
        return "obscurity_strategy"
    elif "2" in last_message or "trust" in last_message.lower():
        return "trust_strategy"
    elif "3" in last_message or "scale" in last_message.lower():
        return "scale_strategy"
    else:
        # If they type something random, default to Obscurity for now
        return "obscurity_strategy"

# --- 4. BUILD GRAPH ---

workflow = StateGraph(AgentState)

# Add all nodes
workflow.add_node("intake", intake_node)
workflow.add_node("obscurity_strategy", obscurity_strategy)
workflow.add_node("trust_strategy", trust_strategy)
workflow.add_node("scale_strategy", scale_strategy)

# Set entry point
workflow.set_entry_point("intake")

# Add conditional routing
# The router checks the user input and points to the right strategy node
workflow.add_conditional_edges(
    "intake",
    router,
    {
        "obscurity_strategy": "obscurity_strategy",
        "trust_strategy": "trust_strategy",
        "scale_strategy": "scale_strategy"
    }
)

# End the graph after the strategy is delivered
workflow.add_edge("obscurity_strategy", END)
workflow.add_edge("trust_strategy", END)
workflow.add_edge("scale_strategy", END)

# Compile the app
app = workflow.compile()

# --- 5. STREAMLIT UI ---

st.title("🚀 AI Fractional CMO")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state["messages"] = []
    # Trigger the first message from the agent (Intake Node)
    initial_output = app.invoke({"messages": [], "next_step": "start"})
    # Save agent's welcome message
    st.session_state["messages"].append({"role": "assistant", "content": initial_output["messages"][0]})

# Display all messages in history
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Capture User Input
if user_input := st.chat_input("Type 1, 2, or 3..."):
    # 1. Show User Message
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    # 2. Run the Agent Logic
    # We pass the user's input into the state so the Router can see it
    current_state = {"messages": [user_input], "next_step": "router_check"}
    
    # Invoke the graph (it will hit the router -> specific strategy -> END)
    output = app.invoke(current_state)
    
    # 3. Show Agent Response
    agent_response = output["messages"][0]
    st.session_state["messages"].append({"role": "assistant", "content": agent_response})
    with st.chat_message("assistant"):
        st.write(agent_response)