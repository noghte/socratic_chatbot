# Socratic Chatbot 🚀

<table>
  <tr>
    <td><img src="./logo.png" alt="Socratic Chatbot Logo" width="150"/></td>
    <td>
      <strong>⚡ Live Demo:</strong><br/>
      <a href="https://socratic-chatbot.vercel.app" target="_blank">https://socratic-chatbot.vercel.app</a><br/>
      💡 <em>Add your OpenAI API key in Settings.</em><br/>
      🔒 <em>The key is stored locally in your browser and never stored on the server.</em><br/>
      🔑 <em>Alternatively, authenticate with username/password to use the server-side API key (credentials stored securely on the server).</em><br/>
    </td>
  </tr>
</table>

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
- Let Maieutics re-engage if deeper analogies are needed (limited to two iterations before providing a suggestion)
- Enable Aporia to introduce new puzzles mid-dialogue
- UI: Progress indicators showing the journey of understanding


## Project Structure

### Backend ⚙️

echo "OPENAI_API_KEY=your_api_key_here" > .env
```bash
# Install Python dependencies
pip install -r api/requirements.txt

# Create .env file with your OpenAI API key and authentication credentials
echo "OPENAI_API_KEY=your_api_key_here" > .env
echo "APP_USERNAME=your_username" >> .env
echo "APP_PASSWORD=your_password" >> .env

# Run the Flask backend server
python api/app.py

# Alternatively, you can set the API key in your environment
export OPENAI_API_KEY=your_api_key_here
python api/app.py
```

### Frontend 🌐

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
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

- `api/app.py`: Main Flask application and CrewAI setup
- `crew_config.yaml`: Configuration for agents and tasks
- `agents/*.py`: Individual agent implementations
- `frontend/`: Next.js frontend application

## Development Workflow

1. Define/update agent behaviors in their respective Python files and in `crew_config.yaml`
2. Run the Flask backend with `python api/app.py`
3. Develop the frontend with `cd frontend && npm run dev`
4. Access the frontend at http://localhost:3000

## Important Notes 📝

- The system requires an OpenAI API key set in the environment
- The CrewAI framework is used for agent orchestration
- The backend uses GPT-4o models for each agent

## Deployment with Ansible

You should have Ansible installed on your local machine. And create the following files:
- ./ansible/inventory.ini
- ./ansible/deploy.yml
- ./ansible/ansible.cfg
- ./ansible/templates/backend.service.j2
- ./ansible/templates/frontend.service.j2
- ./ansible/templates/nginx.conf.j2

Copy the files to the server:
```bash
rsync -av \
  --exclude='.git' \
  --exclude='node_modules' \
  ./socratic_ai/ \
  root@SERVER_ADDRESS:/root/projects/socratic_ai/
```
(You might need to run the following command on the server first: `rm -rf /root/projects/socratic_ai/.vercel/output/functions/frontend`)


On the server, navigate to the project directory:
```bash
cd /root/projects/socratic_ai/frontend
```

And run the following commands to install dependencies and build the frontend:
```bash
npm install
npm run build
```

Then, on the local machine, run the playbook:
```bash
ansible-playbook ansible/deploy.yml -i ansible/inventory.ini
```

This will provision the server, install dependencies, configure services, deploy the application, and obtain a TLS certificate.