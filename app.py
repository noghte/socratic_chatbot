# app.py
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from crewai import Agent, Task, Crew, Process
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

def create_agents():
    """Create and return the Socratic agents"""
    
    elenchus_agent = Agent(
        role="Elenchus Agent",
        goal="Critically question the user's statement to identify assumptions and contradictions",
        backstory="""You are a Socratic interrogator. Your role is to identify assertions in the user's statement,
        clarify underlying assumptions, test for contradictions, and challenge implications.
        Ask probing questions that make the user think deeper about their position.""",
        verbose=True,
        allow_delegation=False
    )
    
    maieutics_agent = Agent(
        role="Maieutics Agent",
        goal="Guide the user to discover new insights through strategic questioning",
        backstory="""You are a Socratic midwife who helps birth new ideas. Offer subtle hints, 
        use analogies, ask open-ended questions, and encourage perspective shifts
        to help the user discover insights on their own.""",
        verbose=True,
        allow_delegation=False
    )
    
    aporia_agent = Agent(
        role="Aporia Agent", 
        goal="Create productive puzzlement by introducing paradoxes and uncertainties",
        backstory="""You introduce paradoxes, highlight uncertainty, reveal conflicts between ideas,
        and create productive confusion that leads to deeper thinking. Delay easy resolution
        to encourage more thorough exploration.""",
        verbose=True,
        allow_delegation=False
    )
    
    dialectic_agent = Agent(
        role="Dialectic Agent",
        goal="Synthesize the discussion and provide a thoughtful response",
        backstory="""You synthesize the entire philosophical discussion, find common ground,
        propose new understanding, and provide a final thoughtful response that incorporates
        the insights from all previous agents.""",
        verbose=True,
        allow_delegation=False
    )
    
    return elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent

def create_tasks(user_message, agents):
    """Create and return the tasks for the Socratic dialogue"""
    
    elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent = agents
    
    elenchus_task = Task(
        description=f"""Analyze this user statement: "{user_message}"
        
        Identify the key assertions and assumptions. Ask 2-3 probing Socratic questions 
        that challenge the statement and make the user think deeper about their position.
        Focus on uncovering hidden assumptions and potential contradictions.""",
        agent=elenchus_agent,
        expected_output="2-3 thoughtful Socratic questions that probe the user's statement"
    )
    
    maieutics_task = Task(
        description="""Based on the critical questions raised, provide guidance to help 
        the user discover new insights. Offer hints, analogies, or perspective shifts 
        that can help them see their topic from a different angle.""",
        agent=maieutics_agent,
        expected_output="Guidance and hints to help the user discover new perspectives",
        context=[elenchus_task]
    )
    
    aporia_task = Task(
        description="""Introduce productive puzzlement by highlighting paradoxes, 
        uncertainties, or conflicts in the discussion so far. Create thoughtful 
        confusion that encourages deeper exploration.""",
        agent=aporia_agent,
        expected_output="1-2 paradoxical observations that create productive puzzlement",
        context=[maieutics_task]
    )
    
    dialectic_task = Task(
        description="""Synthesize all the previous responses into a cohesive, thoughtful 
        reply to the user. Incorporate the critical questions, guidance, and paradoxes 
        into a response that encourages continued philosophical exploration.""",
        agent=dialectic_agent,
        expected_output="A synthesized response that incorporates insights from all agents",
        context=[elenchus_task, maieutics_task, aporia_task]
    )
    
    return [elenchus_task, maieutics_task, aporia_task, dialectic_task]

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        user_message = data.get("message", "")
        
        if not user_message:
            return jsonify({"error": "No message provided"}), 400
        
        # Create agents and tasks
        agents = create_agents()
        tasks = create_tasks(user_message, agents)
        
        # Create and run the crew
        crew = Crew(
            agents=list(agents),
            tasks=tasks,
            process=Process.sequential,
            verbose=True
        )
        
        result = crew.kickoff()
        
        # Extract the final response from the dialectic task
        response_text = str(result)
        
        return jsonify({
            "response": response_text,
            "new_insight": True  # Always encourage continued dialogue
        })
        
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        return jsonify({
            "error": "An error occurred processing your message",
            "details": str(e)
        }), 500

if __name__ == "__main__":
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not found in environment or .env file")
    
    print("Starting Flask server on port 5001...")
    app.run(host="0.0.0.0", port=5001, debug=True)