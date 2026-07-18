import React, { useState, useRef, useEffect } from 'react';

export default function HDBAnalyticsChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: input }]);
    setLoading(true);

    try {
      const response = await fetch('http://localhost:8000/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: input })
      });

      const data = await response.json();

      // Add assistant message with metadata
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.final_answer,
        route: data.route,
        confidence: data.confidence
      }]);
    } catch (error) {
      setMessages(prev => [...prev, {
        role: 'error',
        content: `Error: ${error.message}`
      }]);
    }

    setInput('');
    setLoading(false);
  };

  return (
    <div className="flex flex-col h-screen bg-gradient-to-br from-slate-900 to-slate-800">
      {/* Header */}
      <div className="bg-slate-950 border-b border-slate-700 p-6">
        <h1 className="text-2xl font-bold text-white">Singapore Housing AI</h1>
        <p className="text-slate-400 text-sm mt-1">Multi-agent analytics: Data + Regulations</p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 && (
          <div className="flex items-center justify-center h-full text-center">
            <div>
              <p className="text-slate-400 text-lg">Ask about HDB resale prices or regulations</p>
              <p className="text-slate-500 text-sm mt-2">Try: "Average price in Bedok?" or "What is SSD?"</p>
            </div>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-xs lg:max-w-md px-4 py-3 rounded-lg ${
              msg.role === 'user'
                ? 'bg-blue-600 text-white rounded-br-none'
                : msg.role === 'error'
                ? 'bg-red-600 text-white rounded-bl-none'
                : 'bg-slate-700 text-slate-100 rounded-bl-none'
            }`}>
              <p className="text-sm">{msg.content}</p>
              {msg.route && (
                <div className="mt-2 text-xs text-slate-300 border-t border-slate-600 pt-2">
                  <span className="inline-block bg-slate-600 px-2 py-1 rounded mr-2">
                    {msg.route.replace(/_/g, ' ').toUpperCase()}
                  </span>
                  <span className="text-slate-400">
                    Confidence: {(msg.confidence * 100).toFixed(0)}%
                  </span>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-slate-700 text-slate-100 px-4 py-3 rounded-lg rounded-bl-none">
              <div className="flex space-x-2">
                <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce"></div>
                <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t border-slate-700 bg-slate-950 p-4">
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about HDB data or regulations..."
            className="flex-1 bg-slate-800 text-white border border-slate-600 rounded-lg px-4 py-2 focus:outline-none focus:border-blue-500"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading}
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg font-semibold disabled:opacity-50"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
