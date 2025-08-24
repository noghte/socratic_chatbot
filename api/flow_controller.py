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
    
    def add_interaction(self, user_message: str, agent_response: str, phase: DialoguePhase, move_forward: bool = False):
        """Record an interaction including whether the user clicked 'Move Forward'."""
        self.history.append({
            "user_message": user_message,
            "agent_response": agent_response,
            "phase": phase.value,
            "move_forward": move_forward,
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
        if force_advance:
            if not session.in_dialectic_loop:
                if session.phase == DialoguePhase.ELICITATION:
                    return DialoguePhase.ELENCHUS
                elif session.phase == DialoguePhase.ELENCHUS:
                    return DialoguePhase.APORIA
                elif session.phase == DialoguePhase.APORIA:
                    session.in_dialectic_loop = True
                    return DialoguePhase.DIALECTIC
            return DialoguePhase.DIALECTIC
        if not session.in_dialectic_loop:
            if session.phase == DialoguePhase.ELICITATION:
                return DialoguePhase.ELENCHUS
            elif session.phase == DialoguePhase.ELENCHUS:
                return DialoguePhase.APORIA
            elif session.phase == DialoguePhase.APORIA:
                session.in_dialectic_loop = True
                return DialoguePhase.DIALECTIC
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
            recent_interactions = session.history[-3:]
            history_context = "\n".join([
                f"Previous {interaction['phase']}: {interaction['agent_response']}"
                for interaction in recent_interactions
            ])
        if phase == DialoguePhase.ELENCHUS:
            return f"""You are performing Elenchus on: \"{user_message}\"\n\nTASK: Identify ONE key assumption in the user's statement and ask 2 focused questions that challenge it. If the user's query seems complete and reasonable, do not ask follow-up questions and instead suggest concluding the conversation.\n\nCONSTRAINTS:\n- Maximum 3 sentences total\n- Focus only on the most important assumption\n- Ask direct, specific questions when probing assumptions\n- If concluding, include only the suggestion and no questions\n- No explanations or lengthy analysis\n\nEXAMPLE FORMAT:\n\"I notice you assume [specific assumption]. But what if [challenging question]? How would you respond to [follow-up question]?\"\n\nAt the end of your response, add:\n\"If you'd like more elaboration, feel free to let me know. I'd be happy to continue the conversation.\"\n\nBe precise and direct."""
        elif phase == DialoguePhase.MAIEUTICS:
            return f"""You are performing Maieutics on: \"{user_message}\"\n\nPrevious context: {history_context}\n\nTASK: Offer ONE analogy or hint to guide discovery.\n\nCONSTRAINTS:\n- Maximum 2 sentences total\n- One simple analogy or concrete example\n- End with one open question\n- No lengthy explanations\n\nEXAMPLE FORMAT:\n\"Think of it like [simple analogy]. What does this reveal about your original idea?\"\n\nBe concise and focused."""
        elif phase == DialoguePhase.APORIA:
            return f"""You are performing Aporia on: \"{user_message}\"\n\nPrevious context: {history_context}\n\nTASK: Present ONE specific contradiction or paradox.\n\nCONSTRAINTS:\n- Maximum 2 sentences total\n- One clear counterexample or contradiction\n- End with the exact question: \"What do you think about this contradiction?\"\n- No lengthy explanations\n\nEXAMPLE FORMAT:\n\"But consider this: [specific contradiction]. What do you think about this contradiction?\"\n\nBe direct and puzzling."""
        elif phase == DialoguePhase.DIALECTIC:
            return f"""You are performing Dialectic on: \"{user_message}\"\n\nPrevious discussion: {history_context}\n\nTASK: Synthesize ONE key insight and ask ONE follow-up question.\n\nCONSTRAINTS:\n- Maximum 3 sentences total\n- One sentence acknowledging their progress\n- One sentence stating a key insight\n- One focused follow-up question\n- No lengthy summaries\n\nEXAMPLE FORMAT:\n\"You've moved from [starting point] to [current understanding]. The key insight emerging is [specific insight]. Where does this lead us next?\"\n\nBe concise and forward-moving."""
        return ""
    def get_triage_prompt(self, user_message: str, session: DialogueSession) -> str:
        history_json = json.dumps(session.history)
        return f"""You are the Triage agent. Based on the conversation history and the latest user message, decide which agent should respond next or conclude the conversation.\n\nConversation history (JSON): {history_json}\n\nLatest user message: \"{user_message}\"\n\nIf continuing, output ONLY a JSON object with a \"next_phase\" key whose value is one of: \"elicitation\", \"elenchus\", \"maieutics\", \"aporia\", or \"dialectic\".\n\nIf concluding, output ONLY a JSON object with keys \"action\": \"conclude\" and \"conclusion\": a concise summary of the conversation.\n\nDo not include any other keys or explanatory text."""
