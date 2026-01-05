import os
from typing import TypedDict, List
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from tavily import TavilyClient

# ---------------------------------------------------------
# LOAD KEYS FROM .ENV
# ---------------------------------------------------------
from dotenv import load_dotenv
load_dotenv()  # This reads your .env file

# No need to set OPENAI_API_KEY manually; the library finds it automatically.
# For Tavily, we grab it securely:
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Initialize Tools
tavily = TavilyClient(api_key=TAVILY_API_KEY)
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)

# 1. The State (Memory)
class AgentState(TypedDict):
    task: str           # The user request
    context: str        # Search results go here
    draft: str          # The written copy
    critique: str       # Feedback
    revision_count: int

# 2. The Researcher Node (NEW!)
def research_node(state: AgentState):
    print("--- RESEARCHER: Browsing the web ---")
    query = state['task']
    
    # Search the web using Tavily
    # We ask for a simple text answer
    results = tavily.search(query=query, max_results=3)
    
    # Combine results into a single string
    context_data = "\n".join([r['content'] for r in results['results']])
    
    return {"context": context_data}

# 3. The Writer Node (Updated to read Context)
def writer_node(state: AgentState):
    print("--- WRITER: Drafting Content ---")
    
    # Prompt now includes the research data
    prompt = f"""
    You are a professional content creator.
    USER TASK: {state['task']}
    
    RESEARCH DATA: 
    {state['context']}
    
    PREVIOUS CRITIQUE (If any): {state.get('critique')}
    
    INSTRUCTIONS: Write a short, engaging LinkedIn post based ONLY on the Research Data above.
    """
    
    response = llm.invoke(prompt)
    
    return {
        "draft": response.content, 
        "revision_count": state.get("revision_count", 0) + 1
    }

# 4. The Critic Node
def critic_node(state: AgentState):
    print("--- CRITIC: Reviewing Draft ---")
    draft = state['draft']
    
    # Rule: Must NOT be too long (LinkedIn posts shouldn't be essays)
    if len(draft) < 500:
        return {"critique": None}
    else:
        print("--- FEEDBACK: Too long. Shorten it. ---")
        return {"critique": "The post is too long. Summarize it to be under 500 characters."}

# 5. Build the Graph
workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("researcher", research_node)
workflow.add_node("writer", writer_node)
workflow.add_node("critic", critic_node)

# Set Flow
workflow.set_entry_point("researcher")      # Start with Research
workflow.add_edge("researcher", "writer")   # Then Write
workflow.add_edge("writer", "critic")       # Then Critique

# Conditional Logic
def decide_next_step(state):
    if state.get('critique') is None:
        return END
    elif state['revision_count'] > 3:
        return END
    else:
        return "writer"

workflow.add_conditional_edges("critic", decide_next_step)
app = workflow.compile()

# ---------------------------------------------------------
# RUN IT
# ---------------------------------------------------------
print("--- APP STARTED ---")

# Let's ask something that REQUIRES real-time knowledge
initial_state = {
    "task": "Write a post about the latest news on Nvidia stock performance today.",
    "draft": "",
    "revision_count": 0,
    "critique": "",
    "context": ""
}

result = app.invoke(initial_state)

print("\n--- FINAL LINKEDIN POST ---")
print(result['draft'])