# agents/dialectic_agent.py
from crewai import Agent

class DialecticAgent(Agent):
    def run(self, context: dict) -> dict:
        chain = context.get("history", "")
        prompt = (
            f"You are performing Dialectic. Summarize the explored ideas from: \"{chain}\". "
            "Identify points of convergence. Propose tentative conclusions or new questions. "
            "End with a shared insight or a suggestion for further inquiry."
        )
        response = self.llm_chain.run(prompt)
        new_insight = "resolve" in response.lower()
        return {"message": response, "new_insight": new_insight}