# agents/maieutics_agent.py
from crewai import Agent

class MaieuticsAgent(Agent):
    def run(self, context: dict) -> dict:
        prev = context.get("previous_response", "")
        prompt = (
            f"You are performing Maieutics. Offer analogies or hints related to: \"{prev}\". "
            "Pose open-ended exploratory questions. Encourage perspective-taking. "
            "Lead the user to articulate new insights."
        )
        response = self.llm_chain.run(prompt)
        return {"message": response, "new_insight": False}