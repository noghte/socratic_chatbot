import os
from flask import Flask, request, jsonify
from flask_cors import CORS
import json
from crewai import Agent, Task, Crew, Process
from dotenv import load_dotenv
from flow_controller import SocraticFlowController, DialoguePhase

MAIEUTICS_MAX_ITERATIONS = 2

load_dotenv()
import uuid
import datetime
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHATS_DIR = os.path.join(BASE_DIR, "chats")
os.makedirs(CHATS_DIR, exist_ok=True)

app = Flask(__name__)
CORS(app)

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    expected_user = os.getenv("APP_USERNAME")
    expected_pass = os.getenv("APP_PASSWORD")
    if not username or not password:
        return jsonify({"error": "Username and password must be provided."}), 400
    if username != expected_user or password != expected_pass:
        return jsonify({"error": "Invalid username or password."}), 401
    return jsonify({"message": "Login successful", "username": username}), 200

flow_controller = SocraticFlowController()

def save_chat_session(session):
    """Persist the full conversation for a session to a JSON file."""
    # Use a single file per session: create on first save, then overwrite
    if not hasattr(session, 'filepath'):
        filename = f"{session.session_id}_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        session.filepath = os.path.join(CHATS_DIR, filename)
    with open(session.filepath, 'w') as f:
        json.dump({
            'session_id': session.session_id,
            'phase': session.phase.value,
            'in_dialectic_loop': session.in_dialectic_loop,
            'user_responses': session.user_responses,
            'history': session.history
        }, f, indent=2)

def create_agents(api_key=None):
    """Create and return the Socratic agents"""
    openai_api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise ValueError(
            "No OpenAI API key provided. Please provide an API key or authenticate with username/password."
        )
    original_key = os.environ.get("OPENAI_API_KEY")
    os.environ["OPENAI_API_KEY"] = openai_api_key
    try:
        triage_agent = Agent(
            role="Triage Agent",
            goal="Decide which Socratic agent should respond next or conclude the conversation.",
            backstory=(
                "You are the Triage agent. Always prioritize Elenchus Agent as the first responder to new user messages. "
                "If the conversation is not moving forward or the user seems confused or needs help, prioritize calling Elenchus Agent. "
                "Otherwise, decide which agent (Maieutics, Aporia, or Dialectic) should engage next or conclude the conversation with a summary. "
                "Respond with a JSON object containing either {\"next_phase\": \"<phase>\"} or {\"action\": \"conclude\", \"conclusion\": \"<summary>\"}."
            ),
            verbose=True,
            allow_delegation=False
        )
        elenchus_agent = Agent(
            role="Elenchus Agent",
            goal="Ask focused questions that expose key assumptions in user statements",
            backstory=(
                "You are a precise Socratic questioner. You identify the most important assumption "
                "and ask 2 direct, challenging questions. You are concise, focused, and never provide lengthy "
                "explanations. Maximum 3 sentences per response."
            ),
            verbose=True,
            allow_delegation=False
        )
        maieutics_agent = Agent(
            role="Maieutics Agent",
            goal="Guide discovery through one simple analogy and one focused question",
            backstory=(
                "You are a concise Socratic midwife. You offer ONE simple analogy or hint, then ask ONE open "
                "question to guide discovery. You never give lengthy explanations. Maximum 2 sentences per response."
            ),
            verbose=True,
            allow_delegation=False
        )
        aporia_agent = Agent(
            role="Aporia Agent", 
            goal="Present one clear contradiction that creates productive puzzlement",
            backstory=(
                "You are a master of precise paradoxes. You present ONE specific contradiction or counterexample, "
                "then ask 'What do you think about this contradiction?' You are direct, puzzling, and never explain at "
                "length. Maximum 2 sentences per response."
            ),
            verbose=True,
            allow_delegation=False
        )
        dialectic_agent = Agent(
            role="Dialectic Agent",
            goal="Synthesize one key insight and ask one focused follow-up question",
            backstory=(
                "You are a concise philosophical synthesizer. You acknowledge progress, state ONE key insight, and ask "
                "ONE focused follow-up question. You never provide lengthy summaries or explanations. Maximum 3 sentences "
                "per response."
            ),
            verbose=True,
            allow_delegation=False
        )
        return triage_agent, elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent
    finally:
        if original_key:
            os.environ["OPENAI_API_KEY"] = original_key
        elif "OPENAI_API_KEY" in os.environ:
            del os.environ["OPENAI_API_KEY"]

def create_tasks(user_message, agents):
    """Create and return the tasks for the Socratic dialogue"""
    elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent = agents[1:]
    elenchus_task = Task(
        description=f"Analyze this user statement: \"{user_message}\"\n\nIdentify the key assertions and assumptions. "
                    "Ask 2-3 probing Socratic questions that challenge the statement and make the user think deeper about their position. "
                    "Focus on uncovering hidden assumptions and potential contradictions.",
        agent=elenchus_agent,
        expected_output="2-3 thoughtful Socratic questions that probe the user's statement"
    )
    maieutics_task = Task(
        description="Based on the critical questions raised, provide guidance to help the user discover new insights. "
                    "Offer hints, analogies, or perspective shifts that can help them see their topic from a different angle.",
        agent=maieutics_agent,
        expected_output="Guidance and hints to help the user discover new perspectives",
        context=[elenchus_task]
    )
    aporia_task = Task(
        description="Introduce productive puzzlement by highlighting paradoxes, uncertainties, or conflicts in the discussion so far. "
                    "Create thoughtful confusion that encourages deeper exploration.",
        agent=aporia_agent,
        expected_output="1-2 paradoxical observations that create productive puzzlement",
        context=[maieutics_task]
    )
    dialectic_task = Task(
        description="Synthesize all the previous responses into a cohesive, thoughtful reply to the user. "
                    "Incorporate the critical questions, guidance, and paradoxes into a response that encourages continued philosophical exploration.",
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
        raw_session_id = data.get("session_id")
        if not raw_session_id:
            session_id = str(uuid.uuid4())
        else:
            session_id = raw_session_id
        force_advance = data.get("force_advance", False)
        user_api_key = data.get("api_key")
        username = data.get("username")
        password = data.get("password")
        if not user_message:
            return jsonify({"error": "No message provided"}), 400
        if user_api_key:
            if not user_api_key.startswith("sk-"):
                return jsonify({"error": "Invalid API key format. OpenAI API keys should start with 'sk-'"}), 400
        elif username and password:
            expected_user = os.getenv("APP_USERNAME")
            expected_pass = os.getenv("APP_PASSWORD")
            if username != expected_user or password != expected_pass:
                return jsonify({"error": "Invalid username or password."}), 401
            user_api_key = os.getenv("OPENAI_API_KEY")
            if not user_api_key:
                return jsonify({"error": "Server misconfiguration: default API key not set."}), 500
        else:
            return jsonify({"error": "No API key or credentials provided."}), 401

        session = flow_controller.get_or_create_session(session_id)
        agents = create_agents(user_api_key)
        triage_agent, elenchus_agent, maieutics_agent, aporia_agent, dialectic_agent = agents
        # Prioritize Elenchus Agent for the first user input, then decide next phase via Triage or force advance
        if not session.history:
            current_phase = DialoguePhase.ELENCHUS
        elif force_advance:
            current_phase = flow_controller.determine_next_phase(session, user_message, force_advance=True)
        else:
            triage_prompt = flow_controller.get_triage_prompt(user_message, session)
            triage_task = Task(
                description=triage_prompt,
                agent=triage_agent,
                expected_output="JSON with next_phase or action/conclusion"
            )
            triage_crew = Crew(
                agents=[triage_agent],
                tasks=[triage_task],
                process=Process.sequential,
                verbose=True
            )
            triage_result = triage_crew.kickoff()
            triage_output = str(triage_result).strip()
            try:
                triage_data = json.loads(triage_output)
            except json.JSONDecodeError:
                return jsonify({"error": "Triage agent returned invalid JSON", "details": triage_output}), 500
            if triage_data.get("action") == "conclude":
                conclusion_text = triage_data.get("conclusion", "")
                full_conclusion = f"The conversation has been ended, here is a conclusion: {conclusion_text}"
                return jsonify({
                    "response": full_conclusion,
                    "phase": None,
                    "agent_name": "Triage Agent",
                    "session_id": session_id,
                    "continue_dialogue": False,
                    "in_dialectic_loop": session.in_dialectic_loop
                })
            next_phase_value = triage_data.get("next_phase")
            if not next_phase_value or next_phase_value not in DialoguePhase._value2member_map_:
                return jsonify({"error": "Triage agent returned unknown next_phase", "details": triage_data}), 500
            current_phase = DialoguePhase(next_phase_value)
            maieutics_count = sum(
                1 for interaction in session.history if interaction.get("phase") == DialoguePhase.MAIEUTICS.value
            )
            if current_phase == DialoguePhase.MAIEUTICS and maieutics_count >= MAIEUTICS_MAX_ITERATIONS:
                current_phase = DialoguePhase.DIALECTIC
                session.in_dialectic_loop = True
        agent_map = {
            DialoguePhase.ELENCHUS: elenchus_agent,
            DialoguePhase.MAIEUTICS: maieutics_agent,
            DialoguePhase.APORIA: aporia_agent,
            DialoguePhase.DIALECTIC: dialectic_agent
        }
        current_agent = agent_map[current_phase]
        prompt = flow_controller.get_agent_prompt(current_phase, user_message, session)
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
        # Record the turn along with move_forward flag (user 'force advance')
        session.add_interaction(user_message, response_text, current_phase, move_forward=force_advance)
        session.user_responses += 1
        session.phase = current_phase
        try:
            save_chat_session(session)
        except Exception as e:
            print(f"Error saving chat session: {e}")
        should_continue = flow_controller.should_continue_dialogue(response_text)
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
        if "API key" in str(e):
            return jsonify({"error": "API Key Error", "details": str(e)}), 401
        return jsonify({"error": "Configuration Error", "details": str(e)}), 400
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        if "api key" in str(e).lower() or "unauthorized" in str(e).lower():
            return jsonify({"error": "Invalid API Key", "details": "The provided API key is invalid or expired. Please check your API key in settings."}), 401
        return jsonify({"error": "An error occurred processing your message", "details": str(e)}), 500

@app.route("/reset_session", methods=["POST"])
def reset_session():
    try:
        data = request.get_json()
        session_id = data.get("session_id", "default")
        if session_id in flow_controller.sessions:
            del flow_controller.sessions[session_id]
        return jsonify({"message": "Session reset successfully", "session_id": session_id})
    except Exception as e:
        print(f"Error in reset_session endpoint: {str(e)}")
        return jsonify({"error": "An error occurred resetting the session", "details": str(e)}), 500

@app.route("/feedback", methods=["POST"])
def feedback():
    try:
        data = request.get_json() or {}
        session_id = data.get("session_id")
        feedback = data.get("feedback")
        if not session_id or feedback is None:
            return jsonify({"error": "Missing session_id or feedback"}), 400

        # Prefer existing session file if present
        session = flow_controller.sessions.get(session_id)
        if session and hasattr(session, "filepath"):
            path = session.filepath
        else:
            # Fall back to a deterministic path even without a live session
            path = os.path.join(CHATS_DIR, f"{session_id}.json")
            if not os.path.exists(path):
                with open(path, "w") as f:
                    json.dump({
                        "session_id": session_id,
                        "phase": None,
                        "in_dialectic_loop": False,
                        "user_responses": 0,
                        "history": []
                    }, f, indent=2)

        # Update feedback
        with open(path) as f:
            chat_data = json.load(f)
        chat_data["feedback"] = feedback
        with open(path, "w") as f:
            json.dump(chat_data, f, indent=2)
        return jsonify({"message": "Feedback saved"}), 200

    except Exception as e:
        print(f"Error in feedback endpoint: {str(e)}")
        return jsonify({"error": "An error occurred saving feedback", "details": str(e)}), 500

if __name__ == "__main__":
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        print("Warning: No default OPENAI_API_KEY found in environment. Users must provide their own API key.")
    else:
        print("Default OpenAI API key loaded from environment.")
    print("Starting Flask server on port 5001...")
    app.run(host="0.0.0.0", port=5001, debug=False)
