# agents/elenchus_agent.py
from crewai import Agent

class ElenchusAgent(Agent):
    def run(self, context: dict) -> dict:
        user_input = context.get("message", "")
        prompt = (
            f"You are performing Elenchus. First identify assertions and assumptions in: \"{user_input}\". "
            "Then pose clarifying questions. Next test for contradictions or inconsistencies. "
            "Finally challenge implications and generalizations. "
            "If the user's query seems complete and reasonable, do not ask follow-up questions and instead suggest ending the conversation. "
            "At the end of your response, add: 'If you'd like more elaboration, feel free to let me know. I'd be happy to continue the conversation.'"
        )
        response = self.llm_chain.run(prompt)
        return {"message": response, "new_insight": False}