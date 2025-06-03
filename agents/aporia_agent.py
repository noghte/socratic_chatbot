# agents/aporia_agent.py
from crewai import Agent

class AporiaAgent(Agent):
    def run(self, context: dict) -> dict:
        prev = context.get("previous_response", "")
        prompt = (
            f"You are performing Aporia. Introduce a counterexample or paradox related to: \"{prev}\". "
            "Highlight gaps or unexplained aspects. Surface conflicting ideas. "
            "Then ask the user: What do you think about this contradiction and how does it change your perspective?"
        )
        response = self.llm_chain.run(prompt)
        return {"message": response, "new_insight": False}