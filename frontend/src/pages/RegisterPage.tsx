import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Shield, Eye, EyeOff, Loader2, CheckCircle2, XCircle, AlertCircle, UserPlus } from 'lucide-react';
import toast from 'react-hot-toast';
import { extractErrorDetails } from '../utils/error';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: '', email: '', password: '', confirmPassword: '' });
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const set = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm(prev => ({ ...prev, [field]: e.target.value }));
    if (errorMessage) setErrorMessage(null);
    if (fieldErrors[field]) {
      setFieldErrors(prev => {
        const next = { ...prev };
        delete next[field];
        return next;
      });
    }
  };

  const passHasMinLen = form.password.length >= 8;
  const passHasUpper = /[A-Z]/.test(form.password);
  const passHasLower = /[a-z]/.test(form.password);
  const passHasDigit = /[0-9]/.test(form.password);
  const passMatches = form.password.length > 0 && form.password === form.confirmPassword;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setFieldErrors({});

    const trimmedUsername = form.username.trim();
    const trimmedEmail = form.email.trim();
    const errors: Record<string, string> = {};

    if (!trimmedUsername) {
      errors.username = 'Username is required';
    } else if (trimmedUsername.length < 3) {
      errors.username = 'Username must be at least 3 characters';
    } else if (!/^[a-zA-Z0-9_-]+$/.test(trimmedUsername)) {
      errors.username = 'Only letters, numbers, hyphens, and underscores allowed';
    }

    const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    if (!trimmedEmail) {
      errors.email = 'Email address is required';
    } else if (!emailRegex.test(trimmedEmail)) {
      errors.email = 'Please enter a valid email address';
    }

    if (!form.password) {
      errors.password = 'Password is required';
    } else if (!passHasMinLen) {
      errors.password = 'Password must be at least 8 characters';
    } else if (!passHasUpper) {
      errors.password = 'Must include at least one uppercase letter (A-Z)';
    } else if (!passHasLower) {
      errors.password = 'Must include at least one lowercase letter (a-z)';
    } else if (!passHasDigit) {
      errors.password = 'Must include at least one digit (0-9)';
    }

    if (!form.confirmPassword) {
      errors.confirmPassword = 'Please confirm your password';
    } else if (form.password !== form.confirmPassword) {
      errors.confirmPassword = 'Passwords do not match';
    }

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      const firstError = Object.values(errors)[0];
      setErrorMessage(firstError);
      toast.error(firstError);
      return;
    }

    setLoading(true);
    try {
      await register({
        username: trimmedUsername,
        email: trimmedEmail,
        password: form.password,
      });

      toast.success('Account created successfully! Please sign in.');
      navigate('/login', { state: { registeredUsername: trimmedUsername } });
    } catch (err: unknown) {
      const extracted = extractErrorDetails(err, 'Registration failed. Please try again.');
      setErrorMessage(extracted.message);
      setFieldErrors(extracted.fieldErrors);
      toast.error(extracted.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#090909] px-4 py-8">
      <div className="w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center h-12 w-12 rounded-lg bg-[#1C1C1E] border border-[#303033] mb-3 text-[#3B82F6]">
            <Shield className="h-6 w-6" />
          </div>
          <h1 className="text-lg font-semibold text-[#F5F5F5] tracking-tight">API Security Console</h1>
          <p className="text-xs text-[#A1A1AA] mt-0.5">Operator Provisioning & Security Credential Setup</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-6 space-y-4 shadow-xl">
          <div className="flex items-center justify-between pb-3 border-b border-[#303033]">
            <h2 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wider flex items-center gap-2">
              <UserPlus className="h-3.5 w-3.5 text-[#3B82F6]" />
              New Operator Account
            </h2>
            <span className="text-[10px] font-mono text-[#A1A1AA] bg-[#222225] px-1.5 py-0.5 rounded border border-[#303033]">
              RBAC
            </span>
          </div>

          {errorMessage && (
            <div className="p-3 bg-[#EF4444]/10 border border-[#EF4444]/30 rounded-md flex items-start gap-2 text-xs text-[#EF4444]">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <div className="flex-1 font-medium">{errorMessage}</div>
            </div>
          )}

          <div>
            <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
              Username
            </label>
            <input
              type="text"
              required
              disabled={loading}
              value={form.username}
              onChange={set('username')}
              className={`w-full px-3 py-2 bg-[#222225] border rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none transition-colors ${
                fieldErrors.username ? 'border-[#EF4444] focus:border-[#EF4444]' : 'border-[#303033] focus:border-[#3B82F6]'
              }`}
              placeholder="sec_analyst"
              autoComplete="username"
            />
            {fieldErrors.username ? (
              <p className="text-[11px] text-[#EF4444] mt-1 flex items-center gap-1">
                <AlertCircle className="h-3 w-3 shrink-0" /> {fieldErrors.username}
              </p>
            ) : (
              <p className="text-[10px] text-[#A1A1AA] mt-1">3-50 characters; letters, digits, hyphens, underscores</p>
            )}
          </div>

          <div>
            <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
              Email Address
            </label>
            <input
              type="email"
              required
              disabled={loading}
              value={form.email}
              onChange={set('email')}
              className={`w-full px-3 py-2 bg-[#222225] border rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none transition-colors ${
                fieldErrors.email ? 'border-[#EF4444] focus:border-[#EF4444]' : 'border-[#303033] focus:border-[#3B82F6]'
              }`}
              placeholder="analyst@enterprise.corp"
              autoComplete="email"
            />
            {fieldErrors.email && (
              <p className="text-[11px] text-[#EF4444] mt-1 flex items-center gap-1">
                <AlertCircle className="h-3 w-3 shrink-0" /> {fieldErrors.email}
              </p>
            )}
          </div>

          <div>
            <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
              Password
            </label>
            <div className="relative">
              <input
                type={showPass ? 'text' : 'password'}
                required
                disabled={loading}
                value={form.password}
                onChange={set('password')}
                className={`w-full px-3 py-2 bg-[#222225] border rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none transition-colors pr-9 ${
                  fieldErrors.password ? 'border-[#EF4444] focus:border-[#EF4444]' : 'border-[#303033] focus:border-[#3B82F6]'
                }`}
                placeholder="••••••••"
                autoComplete="new-password"
              />
              <button
                type="button"
                onClick={() => setShowPass(!showPass)}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#71717A] hover:text-[#A1A1AA]"
                tabIndex={-1}
              >
                {showPass ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
              </button>
            </div>
            {fieldErrors.password && (
              <p className="text-[11px] text-[#EF4444] mt-1 flex items-center gap-1">
                <AlertCircle className="h-3 w-3 shrink-0" /> {fieldErrors.password}
              </p>
            )}

            <div className="mt-2 p-2.5 bg-[#222225] rounded-md border border-[#303033] text-[10px] space-y-1">
              <div className="text-[#A1A1AA] font-mono uppercase tracking-wider mb-1">Complexity Requirements:</div>
              <div className="grid grid-cols-2 gap-x-2 gap-y-1">
                <span className={`flex items-center gap-1 ${passHasMinLen ? 'text-[#22C55E]' : 'text-[#71717A]'}`}>
                  {passHasMinLen ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />} 8+ chars
                </span>
                <span className={`flex items-center gap-1 ${passHasUpper ? 'text-[#22C55E]' : 'text-[#71717A]'}`}>
                  {passHasUpper ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />} Uppercase
                </span>
                <span className={`flex items-center gap-1 ${passHasLower ? 'text-[#22C55E]' : 'text-[#71717A]'}`}>
                  {passHasLower ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />} Lowercase
                </span>
                <span className={`flex items-center gap-1 ${passHasDigit ? 'text-[#22C55E]' : 'text-[#71717A]'}`}>
                  {passHasDigit ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />} Number (0-9)
                </span>
              </div>
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
              Confirm Password
            </label>
            <input
              type="password"
              required
              disabled={loading}
              value={form.confirmPassword}
              onChange={set('confirmPassword')}
              className={`w-full px-3 py-2 bg-[#222225] border rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] focus:outline-none transition-colors ${
                fieldErrors.confirmPassword ? 'border-[#EF4444] focus:border-[#EF4444]' : 'border-[#303033] focus:border-[#3B82F6]'
              }`}
              placeholder="••••••••"
              autoComplete="new-password"
            />
            {fieldErrors.confirmPassword ? (
              <p className="text-[11px] text-[#EF4444] mt-1 flex items-center gap-1">
                <AlertCircle className="h-3 w-3 shrink-0" /> {fieldErrors.confirmPassword}
              </p>
            ) : form.confirmPassword ? (
              <p className={`text-[10px] mt-1 flex items-center gap-1 ${passMatches ? 'text-[#22C55E]' : 'text-[#EF4444]'}`}>
                {passMatches ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
                {passMatches ? 'Passwords match' : 'Passwords do not match'}
              </p>
            ) : null}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-2 py-2 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium flex items-center justify-center gap-2 transition-colors"
          >
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
            {loading ? 'Registering...' : 'Complete Registration'}
          </button>

          <p className="text-center text-xs text-[#A1A1AA] pt-2 border-t border-[#303033]">
            Already have an account?{' '}
            <Link to="/login" className="text-[#3B82F6] hover:text-blue-400 font-medium">
              Sign In
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
