# Socratic Chatbot 🚀

<div style="display: flex; align-items: center; gap: 20px;">

  <img src="./logo.png" alt="Socratic Chatbot Logo" width="150"/>

  <blockquote>
    <p>⚡ <strong>Live Demo:</strong><br/>
    <a href="https://socratic-chatbot.vercel.app" target="_blank">https://socratic-chatbot.vercel.app</a><br/>
    💡 <em>Add your OpenAI API key in Settings.</em><br/>
    🔒 <em>The key is stored locally in your browser and never sent to the server.</em></p>
  </blockquote>

</div>

## Flow Structure 🔄

![Flow Diagram](./flow_diagram.png)  

**🌱 Initial Phase: Discovery**
1. User expresses an idea/belief
2. **Elenchus Agent** examines the statement critically
3. User responds to clarifying questions
4. **Maieutics Agent** guides deeper exploration through analogies/examples
5. User engages with guided discovery
6. **Aporia Agent** introduces productive confusion/counterexamples
7. User grapples with the puzzlement

**🔁 Ongoing Phase: Dialectical Loop**
8. **Dialectic Agent** facilitates iterative dialogue cycles:
   - Synthesizes what's been discovered
   - Poses next-level questions
   - User responds
   - Agent builds on response with follow-up questions
   - Loop continues until natural conclusion or user chooses to exit

Notes:

- Dialectic Loop actively responds to user answers
- Dialectic Loop generates follow-up questions based on responses
- Dialectic Loop knows when to circle back to earlier agents if needed
- Allow jumping back to Elenchus if new assertions emerge
- Let Maieutics re-engage if deeper analogies are needed
- Enable Aporia to introduce new puzzles mid-dialogue
- UI: Progress indicators showing the journey of understanding



## Project Structure

### Backend ⚙️

```bash
# Install Python dependencies
pip install -r requirements.txt

# Create .env file with your OpenAI API key
echo "OPENAI_API_KEY=your_api_key_here" > .env

# Run the Flask backend server
python app.py

# Alternatively, you can set the API key in your environment
export OPENAI_API_KEY=your_api_key_here
python app.py
```

### Frontend 🌐

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Start production server
npm run start

# Run linting
npm run lint
```

## Architecture

### Backend Architecture

1. **Configuration**: The system loads agent and task configurations from `crew_config.yaml`
2. **Agent Setup**: Specialized Python agent classes implement specific Socratic roles
3. **Task Setup**: Tasks are configured to create a sequential workflow
4. **API**: A Flask API exposes a `/chat` endpoint that processes user messages
5. **Workflow**: When a message is received, the crew executes tasks in sequence:
   - Elenchus questions the user's statements
   - Maieutics guides toward new insights
   - Aporia introduces puzzles or paradoxes
   - Dialectic synthesizes and potentially triggers a new cycle

### Frontend Architecture

The frontend is a standard Next.js application with React 19 and Tailwind CSS. It is currently using the default Next.js template and would need to be customized to interact with the backend API.

## Key Files

- `app.py`: Main Flask application and CrewAI setup
- `crew_config.yaml`: Configuration for agents and tasks
- `agents/*.py`: Individual agent implementations
- `frontend/`: Next.js frontend application

## Development Workflow

1. Define/update agent behaviors in their respective Python files and in `crew_config.yaml`
2. Run the Flask backend with `python app.py`
3. Develop the frontend with `cd frontend && npm run dev`
4. Access the frontend at http://localhost:3000

## Important Notes 📝

- The system requires an OpenAI API key set in the environment
- The CrewAI framework is used for agent orchestration
- The backend uses GPT-4o models for each agent