# app.py
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from crewai import Agent, Task, Crew, Process
from dotenv import load_dotenv
from flow_controller import SocraticFlowController, DialoguePhase

load_dotenv()

app = Flask(__name__)
CORS(app)

flow_controller = SocraticFlowController()

def create_agents(api_key=None):
    """Create and return the Socratic agents"""
    
    # Use user-provided API key or fall back to environment variable
    openai_api_key = api_key or os.getenv("OPENAI_API_KEY")
    
    if not openai_api_key:
        raise ValueError("No OpenAI API key provided. Please set your API key in settings or environment.")
    
    # Set the API key in environment for this request
    original_key = os.environ.get("OPENAI_API_KEY")
    os.environ["OPENAI_API_KEY"] = openai_api_key
    
    try:
        elenchus_agent = Agent(
            role="Elenchus Agent",
            goal="Ask focused questions that expose key assumptions in user statements",
            backstory="""You are a precise Socratic questioner. You identify the most important assumption 
            and ask 2 direct, challenging questions. You are concise, focused, and never provide lengthy 
            explanations. Maximum 3 sentences per response.""",
            verbose=True,
            allow_delegation=False
        )
        
        maieutics_agent = Agent(
            role="Maieutics Agent",
            goal="Guide discovery through one simple analogy and one focused question",
            backstory="""You are a concise Socratic midwife. You offer ONE simple analogy or hint, 
            then ask ONE open question to guide discovery. You never give lengthy explanations. 
            Maximum 2 sentences per response.""",
            verbose=True,
            allow_delegation=False
        )
        
        aporia_agent = Agent(
            role="Aporia Agent", 
            goal="Present one clear contradiction that creates productive puzzlement",
            backstory="""You are a master of precise paradoxes. You present ONE specific contradiction 
            or counterexample, then ask 'What do you think about this contradiction?' You are direct, 
            puzzling, and never explain at length. Maximum 2 sentences per response.""",
            verbose=True,
            allow_delegation=False
        )
        
        dialectic_agent = Agent(
            role="Dialectic Agent",
            goal="Synthesize one key insight and ask one focused follow-up question",
            backstory="""You are a concise philosophical synthesizer. You acknowledge progress, 
            state ONE key insight, and ask ONE focused follow-up question. You never provide 
            lengthy summaries or explanations. Maximum 3 sentences per response.""",
            verbose=True,
            allow_delegation=False
        )
        
        return elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent
    
    finally:
        # Restore original API key
        if original_key:
            os.environ["OPENAI_API_KEY"] = original_key
        elif "OPENAI_API_KEY" in os.environ:
            del os.environ["OPENAI_API_KEY"]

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
        session_id = data.get("session_id", "default")
        force_advance = data.get("force_advance", False)
        user_api_key = data.get("api_key")
        
        if not user_message:
            return jsonify({"error": "No message provided"}), 400
        
        # Validate API key if provided
        if user_api_key and not user_api_key.startswith('sk-'):
            return jsonify({"error": "Invalid API key format. OpenAI API keys should start with 'sk-'"}), 400
        
        # Get or create session
        session = flow_controller.get_or_create_session(session_id)
        
        # Determine which agent should respond
        current_phase = flow_controller.determine_next_phase(session, user_message, force_advance)
        
        # Get the appropriate agent
        agents = create_agents(user_api_key)
        elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent = agents
        
        agent_map = {
            DialoguePhase.ELENCHUS: elenchus_agent,
            DialoguePhase.MAIEUTICS: maieutics_agent,
            DialoguePhase.APORIA: aporia_agent,
            DialoguePhase.DIALECTIC: dialectic_agent
        }
        
        current_agent = agent_map[current_phase]
        
        # Get the appropriate prompt for this phase
        prompt = flow_controller.get_agent_prompt(current_phase, user_message, session)
        
        # Create and run a single task for the current agent
        task = Task(
            description=prompt,
            agent=current_agent,
            expected_output=f"Response from {current_phase.value} agent"
        )
        
        crew = Crew(
            agents=[current_agent],
            tasks=[task],
            process=Process.sequential,
            verbose=True
        )
        
        result = crew.kickoff()
        response_text = str(result)
        
        # Add this interaction to session history
        session.add_interaction(user_message, response_text, current_phase)
        session.user_responses += 1
        session.phase = current_phase
        
        # Check if dialogue should continue
        should_continue = flow_controller.should_continue_dialogue(response_text)
        
        # Get agent display name
        agent_display_names = {
            DialoguePhase.ELENCHUS: "Elenchus Agent",
            DialoguePhase.MAIEUTICS: "Maieutics Agent", 
            DialoguePhase.APORIA: "Aporia Agent",
            DialoguePhase.DIALECTIC: "Dialectic Agent"
        }
        
        return jsonify({
            "response": response_text,
            "phase": current_phase.value,
            "agent_name": agent_display_names[current_phase],
            "session_id": session_id,
            "continue_dialogue": should_continue,
            "in_dialectic_loop": session.in_dialectic_loop
        })
        
    except ValueError as e:
        # Handle API key related errors
        if "API key" in str(e):
            return jsonify({
                "error": "API Key Error",
                "details": str(e)
            }), 401
        return jsonify({
            "error": "Configuration Error", 
            "details": str(e)
        }), 400
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        # Check if it's an OpenAI API error
        if "api key" in str(e).lower() or "unauthorized" in str(e).lower():
            return jsonify({
                "error": "Invalid API Key",
                "details": "The provided API key is invalid or expired. Please check your API key in settings."
            }), 401
        return jsonify({
            "error": "An error occurred processing your message",
            "details": str(e)
        }), 500

@app.route("/reset_session", methods=["POST"])
def reset_session():
    try:
        data = request.get_json()
        session_id = data.get("session_id", "default")
        
        # Remove the session from the flow controller
        if session_id in flow_controller.sessions:
            del flow_controller.sessions[session_id]
        
        return jsonify({
            "message": "Session reset successfully",
            "session_id": session_id
        })
        
    except Exception as e:
        print(f"Error in reset_session endpoint: {str(e)}")
        return jsonify({
            "error": "An error occurred resetting the session",
            "details": str(e)
        }), 500

if __name__ == "__main__":
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("Warning: No default OPENAI_API_KEY found in environment. Users must provide their own API key.")
    else:
        print("Default OpenAI API key loaded from environment.")
    
    print("Starting Flask server on port 5001...")
    app.run(host="0.0.0.0", port=5001, debug=True)