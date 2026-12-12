import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Waves } from 'lucide-react';
import { api, setAuthSession } from '../services/api';

export default function LoginPage() {
  const [isRegister, setIsRegister] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('operator@floodguard.in');
  const [password, setPassword] = useState('Operator@123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = isRegister
        ? await api.register(fullName, email, password)
        : await api.login(email, password);
      setAuthSession(res.access_token, res.user);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-sky-500 flex items-center justify-center text-white">
            <Waves className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold">FloodGuard AI</h1>
            <p className="text-xs text-slate-400">India Flood Prediction &amp; Early Warning Command</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {isRegister && (
            <div>
              <label className="block text-xs text-slate-400 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
                placeholder="Dr. A. Sharma"
              />
            </div>
          )}

          <div>
            <label className="block text-xs text-slate-400 mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
            />
          </div>

          {error && <div className="text-xs text-rose-400 bg-rose-500/10 p-2.5 rounded border border-rose-500/30">{error}</div>}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-sm font-semibold disabled:opacity-50"
          >
            {loading ? 'Authenticating...' : isRegister ? 'Create Operator Account' : 'Sign In to Command Center'}
          </button>
        </form>

        <div className="text-xs text-slate-400 space-y-2 border-t border-slate-800 pt-4">
          <p>Demo Operator: <code className="text-slate-200">operator@floodguard.in</code> / <code className="text-slate-200">Operator@123</code></p>
          <p>Demo Admin: <code className="text-slate-200">admin@floodguard.in</code> / <code className="text-slate-200">Admin@123</code></p>
          <button
            type="button"
            onClick={() => setIsRegister(!isRegister)}
            className="text-sky-400 hover:underline block pt-1"
          >
            {isRegister ? 'Already have an account? Sign in' : 'Need an account? Register here'}
          </button>
        </div>
      </div>
    </div>
  );
}
