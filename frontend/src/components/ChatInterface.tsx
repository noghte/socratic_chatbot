'use client';

import { useState } from 'react';
import axios from 'axios';

interface Message {
  id: string;
  content: string;
  sender: 'user' | 'assistant';
  agentName?: string;
  timestamp: Date;
}

interface ConversationState {
  sessionId: string | null;
  currentAgent: string;
  nextAgent: string;
  nextAction: string;
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationState, setConversationState] = useState<ConversationState>({
    sessionId: null,
    currentAgent: 'elenchus',
    nextAgent: 'elenchus',
    nextAction: 'continue'
  });

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      content: input,
      sender: 'user',
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const apiUrl = process.env.NODE_ENV === 'production' 
        ? '/api/chat' 
        : 'http://localhost:5001/chat';
      
      const response = await axios.post(apiUrl, {
        message: input,
        session_id: conversationState.sessionId,
      });

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: response.data.response,
        sender: 'assistant',
        agentName: response.data.agent_name,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);
      
      // Update conversation state
      setConversationState({
        sessionId: response.data.session_id,
        currentAgent: response.data.current_agent,
        nextAgent: response.data.next_agent,
        nextAction: response.data.next_action
      });

    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: 'Sorry, there was an error processing your message. Please make sure the backend server is running.',
        sender: 'assistant',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const resetConversation = async () => {
    try {
      const apiUrl = process.env.NODE_ENV === 'production' 
        ? '/api/reset_session' 
        : 'http://localhost:5001/reset_session';
      
      await axios.post(apiUrl, {
        session_id: conversationState.sessionId,
      });

      setMessages([]);
      setConversationState({
        sessionId: null,
        currentAgent: 'elenchus',
        nextAgent: 'elenchus',
        nextAction: 'continue'
      });
    } catch (error) {
      console.error('Error resetting conversation:', error);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const getAgentColor = (agentName: string) => {
    switch (agentName?.toLowerCase()) {
      case 'elenchus agent': return 'bg-red-100 border-red-300 text-red-800';
      case 'maieutics agent': return 'bg-green-100 border-green-300 text-green-800';
      case 'aporia agent': return 'bg-yellow-100 border-yellow-300 text-yellow-800';
      case 'dialectic agent': return 'bg-purple-100 border-purple-300 text-purple-800';
      default: return 'bg-gray-100 border-gray-300 text-gray-800';
    }
  };

  const getNextAgentInfo = () => {
    if (conversationState.nextAction === 'conclude') {
      return 'Discussion complete';
    } else if (conversationState.nextAction === 'new_cycle') {
      return 'Starting new cycle with Elenchus Agent';
    } else if (conversationState.nextAgent === 'complete') {
      return 'Discussion may conclude';
    } else {
      return `Next: ${conversationState.nextAgent.charAt(0).toUpperCase() + conversationState.nextAgent.slice(1)} Agent`;
    }
  };

  return (
    <div className="flex flex-col h-screen max-w-4xl mx-auto">
      <header className="bg-gradient-to-r from-blue-600 to-purple-600 text-white p-6">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold">Socratic AI</h1>
            <p className="text-blue-100 mt-2">Engage in philosophical dialogue through the Socratic method</p>
          </div>
          <button
            onClick={resetConversation}
            className="px-4 py-2 bg-blue-500 hover:bg-blue-400 rounded-lg text-sm font-medium"
          >
            Reset Conversation
          </button>
        </div>
        {conversationState.sessionId && (
          <div className="mt-4 p-3 bg-blue-500 bg-opacity-50 rounded-lg">
            <div className="text-sm">
              <div>Current Agent: <span className="font-semibold">{conversationState.currentAgent.charAt(0).toUpperCase() + conversationState.currentAgent.slice(1)} Agent</span></div>
              <div>Status: <span className="font-semibold">{getNextAgentInfo()}</span></div>
            </div>
          </div>
        )}
      </header>

      <div className="flex-1 overflow-y-auto p-6 bg-gray-50">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-20">
            <h2 className="text-xl font-semibold mb-4">Welcome to Socratic AI</h2>
            <p className="mb-4">Start a philosophical conversation by asking a question or sharing a thought.</p>
            <p className="text-sm text-gray-400 mb-6">Each specialized agent will engage with you sequentially:</p>
            <div className="grid grid-cols-2 gap-4 max-w-2xl mx-auto text-sm">
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
                <div className="font-semibold text-red-800">Elenchus Agent</div>
                <div className="text-red-600">Critical questioning</div>
              </div>
              <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
                <div className="font-semibold text-green-800">Maieutics Agent</div>
                <div className="text-green-600">Guiding discovery</div>
              </div>
              <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                <div className="font-semibold text-yellow-800">Aporia Agent</div>
                <div className="text-yellow-600">Productive puzzlement</div>
              </div>
              <div className="p-3 bg-purple-50 border border-purple-200 rounded-lg">
                <div className="font-semibold text-purple-800">Dialectic Agent</div>
                <div className="text-purple-600">Collaborative synthesis</div>
              </div>
            </div>
          </div>
        )}

        <div className="space-y-4">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-3xl p-4 rounded-lg ${
                  message.sender === 'user'
                    ? 'bg-blue-500 text-white'
                    : `bg-white border-2 ${getAgentColor(message.agentName || '')}`
                }`}
              >
                {message.agentName && (
                  <div className="text-xs font-semibold mb-2 opacity-80">
                    {message.agentName}
                  </div>
                )}
                <p className="whitespace-pre-wrap">{message.content}</p>
                <p className="text-xs mt-2 opacity-70">
                  {message.timestamp.toLocaleTimeString()}
                </p>
              </div>
            </div>
          ))}
        </div>

        {loading && (
          <div className="flex justify-start mt-4">
            <div className="bg-white border border-gray-200 rounded-lg p-4">
              <div className="flex space-x-2">
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="p-6 bg-white border-t border-gray-200">
        <div className="flex space-x-4">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Share your thoughts or ask a question..."
            className="flex-1 p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
            rows={3}
            disabled={loading}
          />
          <button
            onClick={sendMessage}
            disabled={loading || !input.trim()}
            className="px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}