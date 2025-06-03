# agents/elenchus_agent.py
from crewai import Agent

class ElenchusAgent(Agent):
    def run(self, context: dict) -> dict:
        user_input = context.get("message", "")
        prompt = (
            f"You are performing Elenchus. First identify assertions and assumptions in: \"{user_input}\". "
            "Then pose clarifying questions. Next test for contradictions or inconsistencies. "
            "Finally challenge implications and generalizations. Provide your response accordingly."
        )
        response = self.llm_chain.run(prompt)
        return {"message": response, "new_insight": False}