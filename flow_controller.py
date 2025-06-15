from enum import Enum
from typing import Dict, List, Optional
import json

class DialoguePhase(Enum):
    ELICITATION = "elicitation"
    ELENCHUS = "elenchus"
    MAIEUTICS = "maieutics"
    APORIA = "aporia"
    DIALECTIC = "dialectic"

class DialogueSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.phase = DialoguePhase.ELICITATION
        self.history: List[Dict] = []
        self.user_responses = 0
        self.in_dialectic_loop = False
        
    def add_interaction(self, user_message: str, agent_response: str, phase: DialoguePhase):
        self.history.append({
            "user_message": user_message,
            "agent_response": agent_response,
            "phase": phase.value,
            "timestamp": len(self.history)
        })
        
    def get_context_for_agent(self) -> Dict:
        return {
            "history": self.history,
            "current_phase": self.phase.value,
            "user_responses": self.user_responses
        }

class SocraticFlowController:
    def __init__(self):
        self.sessions: Dict[str, DialogueSession] = {}
        
    def get_or_create_session(self, session_id: str) -> DialogueSession:
        if session_id not in self.sessions:
            self.sessions[session_id] = DialogueSession(session_id)
        return self.sessions[session_id]
    
    def determine_next_phase(self, session: DialogueSession, user_message: str, force_advance: bool = False) -> DialoguePhase:
        """Determine which agent should respond next based on the dialogue flow"""
        
        # If force advance, move to next phase regardless
        if force_advance:
            if not session.in_dialectic_loop:
                if session.phase == DialoguePhase.ELICITATION:
                    return DialoguePhase.ELENCHUS
                elif session.phase == DialoguePhase.ELENCHUS:
                    return DialoguePhase.APORIA
                elif session.phase == DialoguePhase.APORIA:
                    session.in_dialectic_loop = True
                    return DialoguePhase.DIALECTIC
            # If already in dialectic loop and forcing advance, stay in dialectic
            return DialoguePhase.DIALECTIC
        
        # Initial discovery phase sequence
        if not session.in_dialectic_loop:
            if session.phase == DialoguePhase.ELICITATION:
                return DialoguePhase.ELENCHUS
            elif session.phase == DialoguePhase.ELENCHUS:
                return DialoguePhase.APORIA
            elif session.phase == DialoguePhase.APORIA:
                session.in_dialectic_loop = True
                return DialoguePhase.DIALECTIC
        
        # Dialectic loop - always return to dialectic
        return DialoguePhase.DIALECTIC
    
    def should_continue_dialogue(self, agent_response: str) -> bool:
        """Check if the dialogue should continue or naturally conclude"""
        conclusion_indicators = [
            "natural conclusion",
            "shared understanding",
            "resolved",
            "consensus reached",
            "insight achieved"
        ]
        
        return not any(indicator in agent_response.lower() for indicator in conclusion_indicators)
    
    def get_agent_prompt(self, phase: DialoguePhase, user_message: str, session: DialogueSession) -> str:
        """Generate the appropriate prompt for each agent based on phase and context"""
        
        history_context = ""
        if session.history:
            recent_interactions = session.history[-3:]  # Last 3 interactions for context
            history_context = "\n".join([
                f"Previous {interaction['phase']}: {interaction['agent_response']}"
                for interaction in recent_interactions
            ])
        
        if phase == DialoguePhase.ELENCHUS:
            return f"""You are performing Elenchus on: "{user_message}"

TASK: Identify ONE key assumption and ask 2 focused questions that challenge it.

CONSTRAINTS:
- Maximum 3 sentences total
- Focus only on the most important assumption
- Ask direct, specific questions
- No explanations or lengthy analysis

EXAMPLE FORMAT:
"I notice you assume [specific assumption]. But what if [challenging question]? How would you respond to [follow-up question]?"

Be precise and direct."""

        elif phase == DialoguePhase.MAIEUTICS:
            return f"""You are performing Maieutics on: "{user_message}"

Previous context: {history_context}

TASK: Offer ONE analogy or hint to guide discovery.

CONSTRAINTS:
- Maximum 2 sentences total
- One simple analogy or concrete example
- End with one open question
- No lengthy explanations

EXAMPLE FORMAT:
"Think of it like [simple analogy]. What does this reveal about your original idea?"

Be concise and focused."""

        elif phase == DialoguePhase.APORIA:
            return f"""You are performing Aporia on: "{user_message}"

Previous context: {history_context}

TASK: Present ONE specific contradiction or paradox.

CONSTRAINTS:
- Maximum 2 sentences total
- One clear counterexample or contradiction
- End with the exact question: "What do you think about this contradiction?"
- No lengthy explanations

EXAMPLE FORMAT:
"But consider this: [specific contradiction]. What do you think about this contradiction?"

Be direct and puzzling."""

        elif phase == DialoguePhase.DIALECTIC:
            return f"""You are performing Dialectic on: "{user_message}"

Previous discussion: {history_context}

TASK: Synthesize ONE key insight and ask ONE follow-up question.

CONSTRAINTS:
- Maximum 3 sentences total
- One sentence acknowledging their progress
- One sentence stating a key insight
- One focused follow-up question
- No lengthy summaries

EXAMPLE FORMAT:
"You've moved from [starting point] to [current understanding]. The key insight emerging is [specific insight]. Where does this lead us next?"

Be concise and forward-moving."""
        
        return ""
    def get_triage_prompt(self, user_message: str, session: DialogueSession) -> str:
        """
        Generate the prompt for the Triage agent to decide the next phase or conclude the conversation.
        """
        history_json = json.dumps(session.history)
        return f"""You are the Triage agent. Based on the conversation history and the latest user message, decide which agent should respond next or conclude the conversation.

Conversation history (JSON): {history_json}

Latest user message: "{user_message}"

If continuing, output ONLY a JSON object with a "next_phase" key whose value is one of: "elicitation", "elenchus", "maieutics", "aporia", or "dialectic".

If concluding, output ONLY a JSON object with keys "action": "conclude" and "conclusion": a concise summary of the conversation.

Do not include any other keys or explanatory text."""