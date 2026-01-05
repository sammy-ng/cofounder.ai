import os
from typing import TypedDict, Annotated
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage
import operator

# ---------------------------------------------------------
# LOAD KEYS FROM .ENV
# ---------------------------------------------------------
from dotenv import load_dotenv
load_dotenv()  # This reads your .env file

# No need to set OPENAI_API_KEY manually; the library finds it automatically.
# For Tavily, we grab it securely:
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Initialize Brain
llm = ChatOpenAI(model="gpt-4o", temperature=0) # Temperature 0 = Strict/Math mode

# --- THE DATA (Simulating a CSV file) ---
# Monthly expenses for the last 6 months
FINANCIAL_DATA = [45000, 47000, 52000, 49000, 58000, 61000]

# --- THE STATE ---
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    cash_in_bank: float

# --- NODE 1: THE JUNIOR ANALYST (Python Coder) ---
def analyst_node(state: AgentState):
    print("--- ANALYST: Crunching numbers ---")
    messages = state['messages']
    last_message = messages[-1].content
    
    # The Analyst's Job: Write code to solve the math
    # We cheat slightly here for the MVP: We act as the calculator
    # In a real app, this would execute code safely.
    
    prompt = f"""
    You are a precise Data Analyst. 
    Here is the recent monthly burn data: {FINANCIAL_DATA}
    Cash in Bank: ${state['cash_in_bank']}
    
    USER QUESTION: {last_message}
    
    INSTRUCTIONS: 
    1. Calculate the exact numbers needed (Average Burn, Runway, Variance).
    2. Do NOT write code. Just do the math step-by-step in your head.
    3. Output the raw numbers clearly.
    """
    
    response = llm.invoke(prompt)
    return {"messages": [response]}

# --- NODE 2: THE CFO (Strategic Advisor) ---
def cfo_node(state: AgentState):
    print("--- CFO: Providing Strategic Context ---")
    messages = state['messages']
    analyst_output = messages[-1].content
    
    prompt = f"""
    You are a seasoned CFO for a Series A startup. 
    Review this data provided by your analyst:
    
    {analyst_output}
    
    INSTRUCTIONS:
    1. Verify if the situation is healthy.
    2. Give 3 specific actionable recommendations.
    3. Be direct. If the runway is under 12 months, sound the alarm.
    """
    
    response = llm.invoke(prompt)
    return {"messages": [response]}

# --- THE GRAPH ---
workflow = StateGraph(AgentState)

workflow.add_node("analyst", analyst_node)
workflow.add_node("cfo", cfo_node)

workflow.set_entry_point("analyst")
workflow.add_edge("analyst", "cfo")
workflow.add_edge("cfo", END)

app = workflow.compile()

# --- RUN IT ---
print("--- FINANCE AGENT STARTED ---")

# Scenario: Founder has $500k left
initial_state = {
    "messages": [HumanMessage(content="Based on my recent spend, what is my runway and when do I die?")],
    "cash_in_bank": 500000
}

result = app.invoke(initial_state)

print("\n--- CFO REPORT ---")
print(result['messages'][-1].content)