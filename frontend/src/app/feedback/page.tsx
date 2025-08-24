"use client";

import { useState, useEffect } from 'react';
import axios from 'axios';
import { useRouter } from 'next/navigation';

export default function FeedbackPage() {
  const router = useRouter();
  const [questions, setQuestions] = useState<string[]>([]);
  const [answers, setAnswers] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);
  const sessionId = typeof window !== 'undefined' ? localStorage.getItem('session_id') : null;

  useEffect(() => {
    fetch('/questions.txt')
      .then((res) => res.text())
      .then((text) => {
        const qs = text
          .split('\n')
          .map((line) => line.trim())
          .filter((line) => line)
          .slice(0, 5);
        setQuestions(qs);
        setAnswers(Array(qs.length).fill(3));
      });
  }, []);

  const handleAnswerChange = (idx: number, value: number) => {
    const next = [...answers];
    next[idx] = value;
    setAnswers(next);
  };

  const handleSave = async () => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const feedback: Record<string, number> = {};
      questions.forEach((q, i) => {
        feedback[q] = answers[i];
      });
      const apiUrl = process.env.NODE_ENV === 'production' ? '/api/feedback' : 'http://localhost:5001/feedback';
      await axios.post(apiUrl, { session_id: sessionId, feedback });
      router.push('/');
    } catch (err) {
      console.error(err);
      alert('Error saving feedback');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto p-6">
      <h1 className="text-2xl font-bold mb-4">Feedback</h1>
      {!sessionId && (
        <p className="text-red-600">No session detected. Please start a conversation first.</p>
      )}
      {sessionId && (
        <form className="space-y-6">
          {questions.map((q, idx) => (
            <div key={idx} className="">
              <p className="mb-2">{q}</p>
              <div className="flex space-x-4">
                {[1, 2, 3, 4, 5].map((val) => (
                  <label key={val} className="flex items-center space-x-1">
                    <input
                      type="radio"
                      name={`q-${idx}`}
                      value={val}
                      checked={answers[idx] === val}
                      onChange={() => handleAnswerChange(idx, val)}
                      className="form-radio"
                    />
                    <span>{val}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
          <button
            type="button"
            onClick={handleSave}
            disabled={loading}
            className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
          >
            {loading ? 'Saving...' : 'Save'}
          </button>
        </form>
      )}
    </div>
  );
}
