'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import type { AxiosError } from 'axios';

type Phase = 'elenchus' | 'maieutics' | 'aporia' | 'dialectic';

interface Message {
  id: string;
  content: string;
  sender: 'user' | 'assistant';
  agentName?: string;
  timestamp: Date;
}

interface ConversationState {
  sessionId: string | null;
  currentPhase: Phase | null;
  inDialecticLoop: boolean;
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [authMethod, setAuthMethod] = useState<'apiKey' | 'credentials'>('apiKey');
  const [apiKey, setApiKey] = useState('');
  const [tempApiKey, setTempApiKey] = useState('');
  const [username, setUsername] = useState('');
  const [tempUsername, setTempUsername] = useState('');
  const [password, setPassword] = useState('');
  const [tempPassword, setTempPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [loginLoading, setLoginLoading] = useState(false);
  const [showBanner, setShowBanner] = useState(true);
  const [conversationState, setConversationState] = useState<ConversationState>({
    sessionId: null,
    currentPhase: 'elenchus',
    inDialecticLoop: false
  });
  const router = useRouter();

  useEffect(() => {
    const savedApiKey = localStorage.getItem('openai_api_key');
    if (savedApiKey) {
      setApiKey(savedApiKey);
    }
    const savedMethod = localStorage.getItem('auth_method') as 'apiKey' | 'credentials';
    if (savedMethod) {
      setAuthMethod(savedMethod);
    }
    const savedUser = localStorage.getItem('openai_username');
    if (savedUser) {
      setUsername(savedUser);
    }
    const savedPass = localStorage.getItem('openai_password');
    if (savedPass) {
      setPassword(savedPass);
    }
    const savedSession = localStorage.getItem('session_id');
    if (savedSession && savedSession !== 'null' && savedSession !== 'undefined') {
      setConversationState((prev) => ({ ...prev, sessionId: savedSession }));
    }
  }, []);

  const sendMessage = async (forceAdvance: boolean = false) => {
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
      
      const payload: Record<string, unknown> = {
        message: input,
        session_id: conversationState.sessionId,
        force_advance: forceAdvance,
      };
      if (authMethod === 'apiKey' && apiKey) {
        payload.api_key = apiKey;
      } else if (authMethod === 'credentials' && username && password) {
        payload.username = username;
        payload.password = password;
      }
      const response = await axios.post(apiUrl, payload);

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: response.data.response,
        sender: 'assistant',
        agentName: response.data.agent_name,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);
      
      // Update conversation state (guard against null/undefined phase)
      const nextPhase: Phase =
        typeof response.data?.phase === 'string' && response.data.phase.length
          ? (response.data.phase as Phase)
          : 'elenchus';

      setConversationState({
        sessionId: response.data?.session_id ?? null,
        currentPhase: nextPhase,
        inDialecticLoop: Boolean(response.data?.in_dialectic_loop),
      });
      localStorage.setItem('session_id', String(response.data?.session_id ?? ''));

    } catch (error: unknown) {
      console.error('Error sending message:', error);
      let errorContent = 'Sorry, there was an error processing your message.';

      if (axios.isAxiosError(error) && error.response) {
        const axiosError = error as AxiosError<{ details?: string }>;
        if (axiosError.response?.status === 401) {
          errorContent = '🔑 API Key Error: ' + (axiosError.response.data.details || 'Invalid or missing API key. Please check your settings.');
        } else if (axiosError.response?.data?.details) {
          errorContent = 'Error: ' + axiosError.response.data.details;
        } else if (!axiosError.response) {
          errorContent = 'Connection error. Please make sure the backend server is running.';
        }
      }

      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: errorContent,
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
      // Only call API if we have a session
      if (conversationState.sessionId) {
        const apiUrl = process.env.NODE_ENV === 'production' 
          ? '/api/reset_session' 
          : 'http://localhost:5001/reset_session';
        
        await axios.post(apiUrl, {
          session_id: conversationState.sessionId,
        });
      }
    } catch (error) {
      console.error('Error resetting conversation:', error);
      // Continue with reset even if API call fails
    }
    
    // Always reset the frontend state
    setMessages([]);
    setConversationState({
      sessionId: null,
      currentPhase: 'elenchus',
      inDialecticLoop: false
    });
  };

  const openSettings = () => {
    setTempApiKey(apiKey);
    setTempUsername(username);
    setTempPassword(password);
    setLoginError('');
    setLoginLoading(false);
    setShowSettings(true);
  };

  const saveSettings = async () => {
    setLoginError('');
    if (authMethod === 'apiKey') {
      if (tempApiKey.trim()) {
        setApiKey(tempApiKey.trim());
        localStorage.setItem('openai_api_key', tempApiKey.trim());
      } else {
        setApiKey('');
        localStorage.removeItem('openai_api_key');
      }
      setUsername('');
      setPassword('');
      localStorage.removeItem('openai_username');
      localStorage.removeItem('openai_password');
    } else {
      if (tempUsername.trim() && tempPassword.trim()) {
        setLoginLoading(true);
        try {
          const loginUrl = process.env.NODE_ENV === 'production'
            ? '/api/login'
            : 'http://localhost:5001/login';
          await axios.post(loginUrl, {
            username: tempUsername.trim(),
            password: tempPassword.trim(),
          });
          setUsername(tempUsername.trim());
          setPassword(tempPassword.trim());
          localStorage.setItem('openai_username', tempUsername.trim());
          localStorage.setItem('openai_password', tempPassword.trim());
        } catch (error: unknown) {
          if (axios.isAxiosError(error) && error.response) {
            setLoginError(error.response.data.error || 'Invalid username or password.');
          } else {
            setLoginError('Error validating credentials.');
          }
          setLoginLoading(false);
          return;
        } finally {
          setLoginLoading(false);
        }
      } else {
        setUsername('');
        setPassword('');
        localStorage.removeItem('openai_username');
        localStorage.removeItem('openai_password');
      }
      setApiKey('');
      localStorage.removeItem('openai_api_key');
    }
    localStorage.setItem('auth_method', authMethod);
    setShowSettings(false);
  };

  const cancelSettings = () => {
    setTempApiKey(apiKey);
    setTempUsername(username);
    setTempPassword(password);
    setLoginError('');
    setLoginLoading(false);
    setShowSettings(false);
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

  const getProgressBarInfo = () => {
    const phases: Phase[] = ['elenchus', 'maieutics', 'aporia', 'dialectic'];
    const phase = conversationState.currentPhase ?? 'elenchus';
    const currentIndex = Math.max(0, phases.indexOf(phase));

    return {
      phases: phases.map((p, index) => ({
        name: p.charAt(0).toUpperCase() + p.slice(1),
        completed: index < currentIndex || (index === currentIndex && conversationState.sessionId),
        current: index === currentIndex,
        isLoop: p === 'dialectic' && conversationState.inDialecticLoop,
      })),
      progress: conversationState.inDialecticLoop ? 100 : ((currentIndex + 1) / phases.length) * 100,
    };
  };

  const getNextPhaseText = () => {
    if (conversationState.inDialecticLoop) {
      return 'In Dialectic Loop';
    }
    const phases: Phase[] = ['elenchus', 'maieutics', 'aporia', 'dialectic'];
    const phase = conversationState.currentPhase ?? 'elenchus';
    const idx = phases.indexOf(phase);
    if (idx >= 0 && idx < phases.length - 1) {
      const next = phases[idx + 1];
      return `Next: ${next.charAt(0).toUpperCase() + next.slice(1)}`;
    }
    return 'Approaching Dialectic';
  };

  return (
    <div className="flex flex-col h-screen max-w-4xl mx-auto">
      <header className="bg-gradient-to-r from-blue-600 to-purple-600 text-white p-6">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold">Socratic AI</h1>
            <p className="text-blue-100 mt-2">Engage in philosophical dialogue through the Socratic method</p>
          </div>
          <div className="flex space-x-3">
 

            <button
              onClick={openSettings}
              className="px-4 py-2 bg-blue-500 hover:bg-blue-400 rounded-lg text-sm font-medium flex items-center space-x-2"
              title="Settings"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              <span>Settings</span>
            </button>
            <button
              onClick={() => router.push('/feedback')}
              disabled={!conversationState.sessionId}
              className="px-4 py-2 bg-blue-500 hover:bg-blue-400 rounded-lg text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Feedback
            </button>
            <button
              onClick={resetConversation}
              className="px-4 py-2 bg-blue-500 hover:bg-blue-400 rounded-lg text-sm font-medium"
            >
              Reset Conversation
            </button>
                       
          </div>
          
        </div>
          {showBanner && (
                <div className="flex items-center bg-red-50 px-4 py-2 rounded-lg space-x-3">
                  <span className="text-sm text-gray-700">
                    As a HICSS reviewer, please use the Username and Password (provided in the supplementary document) under the Settings &gt; Username/password tab, or provide an OpenAI token under the Settings &gt; API Key tab.
                  </span>
                  <button
                    onClick={() => setShowBanner(false)}
                    className="text-red-800 hover:text-red-500"
                    aria-label="Close banner"
                  >
                    ×
                  </button>
                </div>
            )}
        
        {conversationState.sessionId && (
          <div className="mt-4 p-3 bg-blue-500 bg-opacity-50 rounded-lg">
            <div className="text-sm">
              <div>
                Current Phase:{' '}
                <span className="font-semibold">
                  {((conversationState.currentPhase ?? 'elenchus').charAt(0).toUpperCase() +
                    (conversationState.currentPhase ?? 'elenchus').slice(1))}{' '}
                  Agent
                </span>
              </div>
              <div>Status: <span className="font-semibold">{getNextPhaseText()}</span></div>
              {authMethod === 'apiKey' && apiKey && (
                <div className="mt-1">
                  <span className="text-xs text-blue-100">🔑 Using custom API key</span>
                </div>
              )}
              {authMethod === 'credentials' && username && (
                <div className="mt-1">
                  <span className="text-xs text-blue-100">🔒 Authenticated as {username}</span>
                </div>
              )}
            </div>
          </div>
        )}
      </header>

      <div className="flex-1 overflow-y-auto p-6 bg-gray-50">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-20">
            <h2 className="text-xl font-semibold mb-4">Welcome to Socratic AI</h2>
            <p className="mb-4">Start a conversation by sharing a thought or a hypothesis.</p>
            <p className="text-sm text-gray-400 mb-6">Each specialized agent will engage with you as needed:</p>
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

      <div className="bg-white border-t border-gray-200">
        {/* Progress Bar */}
        {conversationState.sessionId && (
          <div className="px-6 py-4 border-b border-gray-100">
            <div className="mb-2 flex justify-between items-center">
              <span className="text-sm font-medium text-gray-700">Dialogue Progress</span>
              <span className="text-xs text-gray-500">
                {conversationState.inDialecticLoop ? 'Dialectic Loop Active' : getNextPhaseText()}
              </span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2 mb-2">
              <div
                className="bg-gradient-to-r from-blue-500 to-purple-500 h-2 rounded-full transition-all duration-500"
                style={{ width: `${getProgressBarInfo().progress}%` }}
              ></div>
            </div>
            <div className="flex justify-between text-xs">
              {getProgressBarInfo().phases.map((phase) => (
                <div
                  key={phase.name}
                  className={`flex flex-col items-center ${
                    phase.current ? 'text-blue-600 font-semibold' : 
                    phase.completed ? 'text-green-600' : 'text-gray-400'
                  }`}
                >
                  <div className={`w-3 h-3 rounded-full mb-1 ${
                    phase.current ? 'bg-blue-500' : 
                    phase.completed ? 'bg-green-500' : 'bg-gray-300'
                  } ${phase.isLoop ? 'animate-pulse' : ''}`}></div>
                  <span>{phase.name}</span>
                  {phase.isLoop && (
                    <span className="text-purple-600 text-xs mt-1">♾️ Loop</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
        
        {/* Input Section */}
        <div className="p-6">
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
            <div className="flex flex-col space-y-2">
              <button
                onClick={() => sendMessage(false)}
                disabled={loading || !input.trim()}
                className="px-6 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Send
              </button>
              {conversationState.sessionId && !conversationState.inDialecticLoop && (
                <button
                  onClick={() => sendMessage(true)}
                  disabled={loading || !input.trim()}
                  className="px-6 py-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600 focus:outline-none focus:ring-2 focus:ring-orange-500 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
                >
                  Move Forward
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Settings Modal */}
      {showSettings && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md mx-4">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Settings</h2>
              <button onClick={cancelSettings} className="text-gray-400 hover:text-gray-600">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="mb-4 flex space-x-4">
              <button
                onClick={() => setAuthMethod('apiKey')}
                className={`px-4 py-2 rounded-lg ${authMethod === 'apiKey' ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
              >
                API Key
              </button>
              <button
                onClick={() => setAuthMethod('credentials')}
                className={`px-4 py-2 rounded-lg ${authMethod === 'credentials' ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
              >
                Username/Password
              </button>
            </div>

            {authMethod === 'apiKey' ? (
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  OpenAI API Key
                </label>
                <div className="mb-2">
                  <input
                    type="password"
                    value={tempApiKey}
                    onChange={(e) => setTempApiKey(e.target.value)}
                    placeholder="sk-..."
                    className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <p className="text-xs text-gray-500">
                  Your API key is stored locally in your browser and sent directly to OpenAI.
                  If not provided, the server will use its default key.
                </p>
                {apiKey && (
                  <p className="text-xs text-green-600 mt-1">
                    ✓ API key is currently set (ends with: ...{apiKey.slice(-4)})
                  </p>
                )}
              </div>
            ) : (
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Username
                </label>
                <input
                  type="text"
                  value={tempUsername}
                  onChange={(e) => setTempUsername(e.target.value)}
                  placeholder="username"
                  className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 mb-4"
                />
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Password
                </label>
                <input
                  type="password"
                  value={tempPassword}
                  onChange={(e) => setTempPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <p className="text-xs text-gray-500 mt-2">
                  Your credentials will be sent to the server to authenticate and use the server-side API key.
                </p>
                {username && (
                  <p className="text-xs text-green-600 mt-1">
                    ✓ Logged in as {username}
                  </p>
                )}
                {loginError && (
                  <p className="text-xs text-red-600 mt-1">
                    ✗ {loginError}
                  </p>
                )}
              </div>
            )}

            <div className="flex justify-end space-x-3">
              <button
                onClick={cancelSettings}
                className="px-4 py-2 text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={saveSettings}
                disabled={loginLoading}
                className={`px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 ${loginLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                {loginLoading ? 'Validating...' : 'Save'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
