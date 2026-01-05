import streamlit as st
import json
import os
import requests
from langchain_openai import ChatOpenAI
from openai import OpenAI
from langchain_core.messages import HumanMessage

# --- 1. SETUP MEMORY ---
DB_FILE = "company_profile.json"

def load_profile():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_profile(key, value):
    data = load_profile()
    data[key] = value
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)

# --- 2. CORE LOGIC ENGINE ---
def run_agent_logic(user_input):
    profile = load_profile()
    strategy = profile.get("selected_strategy", "Unknown")
    current_plan = profile.get("action_plan", [])
    completed_tasks = profile.get("completed_tasks", [])
    
    user_input_lower = user_input.lower()
    llm_strict = ChatOpenAI(model="gpt-4o", temperature=0, api_key=st.secrets["OPENAI_API_KEY"])
    llm_creative = ChatOpenAI(model="gpt-4o", temperature=0.7, api_key=st.secrets["OPENAI_API_KEY"])

    # --- PRIORITY 1: COMPLETION LOGIC (The Fix) ---
    # Triggered if user says "completed", "done", "finished", or "next task"
    completion_keywords = ["completed", "done", "finished", "check off", "next task"]
    if any(word in user_input_lower for word in completion_keywords) and current_plan:
        # We assume they finished the TOP task if they just say "I'm done"
        matched_task = current_plan.pop(0)
        completed_tasks.append(matched_task)
        
        save_profile("action_plan", current_plan)
        save_profile("completed_tasks", completed_tasks)
        
        next_task = current_plan[0] if current_plan else "All tasks complete! Ready to launch."
        return f"✅ **Task Logged as Complete.**\n\n**Finished:** {matched_task}\n**Now Active:** {next_task}\n\nType **'status'** to see your updated roadmap."

    # --- PRIORITY 2: REVERT/UNDO ---
    if any(word in user_input_lower for word in ["revisit", "go back", "undo", "not done"]):
        if completed_tasks:
            task = completed_tasks.pop()
            current_plan.insert(0, task)
            save_profile("action_plan", current_plan)
            save_profile("completed_tasks", completed_tasks)
            return f"🔄 **Reopened:** '{task}' is back on the active list."

    # --- PRIORITY 3: DASHBOARD/STATUS ---
    if any(word in user_input_lower for word in ["status", "progress", "list", "roadmap"]):
        total = len(current_plan) + len(completed_tasks)
        progress = (len(completed_tasks) / total) * 100 if total > 0 else 0
        
        active_task = current_plan[0] if current_plan else "All steps finished!"
        
        msg = f"📊 **STRATEGY ROADMAP: {progress:.0f}%**\n\n"
        msg += "**✅ COMPLETED:**\n"
        msg += "\n".join([f"- ~~{t}~~" for t in completed_tasks]) if completed_tasks else "- None yet."
        msg += f"\n\n**🎯 ACTIVE TASK:**\n"
        msg += f"**{active_task}**"
        
        # PROACTIVE ASSISTANCE LOGIC
        if current_plan:
            msg += f"\n\n> **Proactive Support:** Would you like me to guide you through exactly how to execute '{active_task}'? I can draft the research questions, create a competitive analysis template, or design a visual for this phase."
        
        msg += "\n\n**⏳ REMAINING STEPS:**\n"
        msg += "\n".join([f"- [ ] {t}" for t in current_plan[1:]]) if len(current_plan) > 1 else "- Final Launch"
        return msg

    # --- PRIORITY 4: CONSULTANT MODE ---
    # This only runs if the above aren't triggered
    table_prompt = f"Product: {strategy}. Create a comparative table for: {user_input} vs traditional methods."
    table = llm_strict.invoke([HumanMessage(content=table_prompt)]).content
    
    consult_prompt = f"Product: {strategy}. Current Task: {current_plan[0] if current_plan else 'Launch'}. Input: {user_input}. Provide Hook, Logic, Tactic."
    advice = llm_creative.invoke([HumanMessage(content=consult_prompt)]).content
    
    return f"{table}\n\n{advice}"

# --- 4. STREAMLIT UI ---
st.set_page_config(page_title="AI CMO", layout="wide")
st.title("🧸 AI Product CMO")

if "messages" not in st.session_state:
    st.session_state["messages"] = []
    profile = load_profile()
    
    if not profile.get("selected_strategy"):
        st.session_state["messages"].append({"role": "assistant", "content": "Welcome. What AI-powered product are we building today?"})
    else:
        st.session_state["messages"].append({"role": "assistant", "content": run_agent_logic("status")})

for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input("Update me or ask a question..."):
    # First time initialization
    profile = load_profile()
    if not profile.get("selected_strategy"):
        save_profile("selected_strategy", user_input)
        # Mock Roadmap Generation (You can replace this with an LLM call)
        initial_plan = [
            "Market Research & Target Audience",
            "Craft Core Storytelling Value Prop",
            "Design Alpha Prototype Visuals",
            "Launch Social Media Waitlist",
            "Investor Pitch Deck Completion"
        ]
        save_profile("action_plan", initial_plan)
        save_profile("completed_tasks", [])

    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.chat_message("user"): st.write(user_input)
    with st.spinner("Processing..."): response = run_agent_logic(user_input)
    st.session_state["messages"].append({"role": "assistant", "content": response})
    st.rerun()