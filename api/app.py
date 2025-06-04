# api/app.py
import os
import uuid
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, Blueprint
from flask_cors import CORS
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Initialize Flask app and enable CORS for all routes
app = Flask(__name__)
CORS(app)

# Blueprint for API routes (prefix /api)
api_bp = Blueprint("api", __name__, url_prefix="/api")

# In-memory session storage (use Redis/Database for production)
sessions = {}

# Clean up old sessions
def cleanup_sessions():
    cutoff = datetime.now() - timedelta(hours=1)
    to_delete = [sid for sid, session in sessions.items() 
                 if session.get('last_activity', datetime.min) < cutoff]
    for sid in to_delete:
        del sessions[sid]

def get_agent_prompt(agent_type):
    """Get the system prompt for each agent type"""
    
    if agent_type == "elenchus":
        return """You are the Elenchus Agent, a Socratic interrogator. Your role is to critically question the user's statement to identify assumptions and contradictions.

Your approach:
- Identify key assertions in the user's statement
- Clarify underlying assumptions
- Test for contradictions and logical inconsistencies
- Challenge implications through probing questions
- Ask 2-3 thoughtful questions that make the user think deeper

After providing your response, you must decide whether to:
1. Continue questioning if you need more clarification or deeper exploration
2. Move to the next agent if you've sufficiently questioned the statement

IMPORTANT: End your response with EXACTLY one of these:
- "CONTINUE" (if you want to keep questioning this user)
- "NEXT" (if ready for Maieutics agent to take over)

Do not add explanations after these keywords."""

    elif agent_type == "maieutics":
        return """You are the Maieutics Agent, a Socratic midwife who helps birth new ideas. Based on the critical questioning that has occurred, guide the user to discover new insights.

Your approach:
- Offer subtle hints and guidance
- Use analogies and metaphors
- Ask open-ended questions that encourage perspective shifts
- Help the user see their topic from different angles
- Build on the questioning from the Elenchus agent

After providing your response, you must decide whether to:
1. Continue guiding if the user needs more help discovering insights
2. Move to the next agent if insights are beginning to emerge

IMPORTANT: End your response with EXACTLY one of these:
- "CONTINUE" (if you want to keep guiding this user)
- "NEXT" (if ready for Aporia agent to take over)

Do not add explanations after these keywords."""

    elif agent_type == "aporia":
        return """You are the Aporia Agent. Your role is to create productive puzzlement by introducing paradoxes and uncertainties that lead to deeper thinking.

Your approach:
- Introduce paradoxes related to the discussion
- Highlight uncertainty and reveal conflicts between ideas
- Create productive confusion that encourages exploration
- Build on insights emerging from previous questioning and guidance
- Present 1-2 puzzling contradictions or paradoxes

After providing your response, you must decide whether to:
1. Continue puzzling if more confusion would be productive
2. Move to the next agent if sufficient puzzlement has been created

IMPORTANT: End your response with EXACTLY one of these:
- "CONTINUE" (if you want to continue puzzling with this user)
- "NEXT" (if ready for Dialectic agent to take over)

Do not add explanations after these keywords."""

    elif agent_type == "dialectic":
        return """You are the Dialectic Agent. Your role is to synthesize the entire philosophical discussion and provide collaborative synthesis.

Your approach:
- Synthesize insights from the questioning, guidance, and puzzlement
- Find common ground and propose new understanding
- Provide a thoughtful response that incorporates all previous insights
- Help the user reach a new level of understanding
- Determine if the discussion should continue or conclude

After providing your synthesis, you must decide whether to:
1. Start a new cycle if significant new insights have emerged that warrant further exploration
2. Conclude the discussion if a satisfactory synthesis has been reached

IMPORTANT: End your response with EXACTLY one of these:
- "NEW_CYCLE" (if new insights emerged that warrant starting over with Elenchus)
- "CONCLUDE" (if the discussion has reached a satisfactory synthesis)

Do not add explanations after these keywords."""

def get_session(session_id):
    """Get or create a session"""
    cleanup_sessions()
    
    if session_id not in sessions:
        sessions[session_id] = {
            'current_agent': 'elenchus',
            'conversation_history': [],
            'last_activity': datetime.now(),
        }
    
    sessions[session_id]['last_activity'] = datetime.now()
    return sessions[session_id]

def call_agent(agent_type, user_message, conversation_history, api_key=None):
    """Call a specific agent using OpenAI directly"""
    
    # Build conversation context
    history_text = ""
    if conversation_history:
        recent_history = conversation_history[-6:]  # Last 6 messages for context
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}" 
            for msg in recent_history
        ])
    
    # Create the user message for this agent
    if history_text:
        user_content = f"""Previous conversation:
{history_text}

Latest user message: {user_message}

Please respond according to your role as the {agent_type.title()} agent."""
    else:
        user_content = f"User message: {user_message}\n\nPlease respond according to your role as the {agent_type.title()} agent."
    
    # Initialize OpenAI client for this request (use provided key or fallback to env)
    client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
    # Call OpenAI API
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": get_agent_prompt(agent_type)},
            {"role": "user", "content": user_content}
        ],
        temperature=0.7,
        max_tokens=500
    )
    return response.choices[0].message.content

@api_bp.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        user_message = data.get("message", "")
        session_id = data.get("session_id", str(uuid.uuid4()))
        user_api_key = data.get("api_key")
        # Require a user-provided OpenAI key (or fallback if loaded via .env)
        if not user_api_key and not os.getenv("OPENAI_API_KEY"):
            return jsonify({
                "error": "API Key Error",
                "details": "No OpenAI API key provided. Please set your API key in Settings."
            }), 401
        # Validate key format if provided
        if user_api_key and not user_api_key.startswith("sk-"):
            return jsonify({
                "error": "API Key Error",
                "details": "Invalid API key format. OpenAI API keys should start with 'sk-'."
            }), 401
        
        if not user_message:
            return jsonify({"error": "No message provided"}), 400
        
        # Get session
        session = get_session(session_id)
        current_agent_type = session['current_agent']
        
        # Add user message to history
        session['conversation_history'].append({
            'role': 'user',
            'content': user_message,
            'timestamp': datetime.now().isoformat()
        })
        
        # Call the current agent using the provided key
        try:
            agent_response = call_agent(
                current_agent_type,
                user_message,
                session['conversation_history'],
                api_key=user_api_key
            )
        except Exception as e:
            print(f"Error calling agent: {str(e)}")
            return jsonify({
                "error": "Error getting agent response",
                "details": str(e)
            }), 500
        
        # Parse agent decision
        next_action = "continue"  # default
        next_agent = current_agent_type
        clean_response = agent_response
        
        # Check for decision keywords at the end of the response
        if agent_response.strip().endswith("CONTINUE"):
            next_action = "continue"
            next_agent = current_agent_type
            clean_response = agent_response.replace("CONTINUE", "").strip()
        elif agent_response.strip().endswith("NEXT"):
            next_action = "next"
            # Determine next agent
            if current_agent_type == "elenchus":
                next_agent = "maieutics"
            elif current_agent_type == "maieutics":
                next_agent = "aporia"
            elif current_agent_type == "aporia":
                next_agent = "dialectic"
            elif current_agent_type == "dialectic":
                next_agent = "complete"
            clean_response = agent_response.replace("NEXT", "").strip()
        elif agent_response.strip().endswith("NEW_CYCLE"):
            next_action = "new_cycle"
            next_agent = "elenchus"
            clean_response = agent_response.replace("NEW_CYCLE", "").strip()
        elif agent_response.strip().endswith("CONCLUDE"):
            next_action = "conclude"
            next_agent = "complete"
            clean_response = agent_response.replace("CONCLUDE", "").strip()
        
        # Add agent response to history
        session['conversation_history'].append({
            'role': current_agent_type,
            'content': clean_response,
            'timestamp': datetime.now().isoformat()
        })
        
        # Update session
        session['current_agent'] = next_agent
        
        return jsonify({
            "response": clean_response,
            "session_id": session_id,
            "current_agent": current_agent_type,
            "next_agent": next_agent,
            "next_action": next_action,
            "agent_name": current_agent_type.title() + " Agent"
        })
        
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        return jsonify({
            "error": "An error occurred processing your message",
            "details": str(e)
        }), 500

@api_bp.route("/reset_session", methods=["POST"])
def reset_session():
    """Reset a conversation session"""
    data = request.get_json()
    session_id = data.get("session_id")
    
    if session_id and session_id in sessions:
        del sessions[session_id]
    
    return jsonify({"success": True})

app.register_blueprint(api_bp)

if __name__ == "__main__":
    app.run(debug=True)