import { useState, useEffect } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Shield, Eye, EyeOff, Loader2, AlertCircle, Lock } from 'lucide-react';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../utils/error';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState(location.state?.registeredUsername || '');
  const [password, setPassword] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (location.state?.registeredUsername) {
      setUsername(location.state.registeredUsername);
    }
  }, [location.state]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    if (!username || !password) {
      const msg = 'Please enter both username and password';
      setErrorMessage(msg);
      toast.error(msg);
      return;
    }
    setLoading(true);
    try {
      await login({ username: username.trim(), password });
      toast.success('Welcome back!');
      navigate('/');
    } catch (err: unknown) {
      const safeMsg = getErrorMessage(err, 'Login failed. Please check your credentials.');
      setErrorMessage(safeMsg);
      toast.error(safeMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#090909] px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center h-12 w-12 rounded-lg bg-[#1C1C1E] border border-[#303033] mb-3 text-[#3B82F6]">
            <Shield className="h-6 w-6" />
          </div>
          <h1 className="text-lg font-semibold text-[#F5F5F5] tracking-tight">API Security Console</h1>
          <p className="text-xs text-[#A1A1AA] mt-0.5">Enterprise Vulnerability & Posture Management</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-6 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-[#303033]">
            <h2 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wider flex items-center gap-2">
              <Lock className="h-3.5 w-3.5 text-[#3B82F6]" />
              SOC Authentication
            </h2>
            <span className="text-[10px] font-mono text-[#A1A1AA] bg-[#222225] px-1.5 py-0.5 rounded border border-[#303033]">
              SECURE
            </span>
          </div>

          {errorMessage && (
            <div className="p-3 bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-md flex items-start gap-2.5 text-xs text-[#EF4444]">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <div className="flex-1">{errorMessage}</div>
            </div>
          )}

          <div>
            <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={e => setUsername(e.target.value)}
              className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors"
              placeholder="operator"
              autoComplete="username"
            />
          </div>

          <div>
            <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
              Password
            </label>
            <div className="relative">
              <input
                type={showPass ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none focus:border-[#3B82F6] transition-colors pr-9"
                placeholder="••••••••"
                autoComplete="current-password"
              />
              <button
                type="button"
                onClick={() => setShowPass(!showPass)}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#71717A] hover:text-[#A1A1AA]"
              >
                {showPass ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium flex items-center justify-center gap-2 transition-colors mt-2"
          >
            {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {loading ? 'Authenticating...' : 'Sign In to Console'}
          </button>

          <div className="pt-2 text-center border-t border-[#303033]">
            <p className="text-xs text-[#A1A1AA]">
              Don't have an account?{' '}
              <Link to="/register" className="text-[#3B82F6] hover:text-blue-400 font-medium">
                Register analyst
              </Link>
            </p>
          </div>
        </form>
      </div>
    </div>
  );
}
