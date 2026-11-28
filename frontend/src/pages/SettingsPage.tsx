import { useState, useEffect } from 'react';
import { settingsAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Cpu, Shield, Eye, EyeOff, Save, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';
import toast from 'react-hot-toast';

export default function SettingsPage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [settings, setSettings] = useState<any>(null);
  const [geminiKey, setGeminiKey] = useState('');
  const [geminiModel, setGeminiModel] = useState('gemini-2.0-flash');
  const [showKey, setShowKey] = useState(false);

  useEffect(() => {
    settingsAPI.get()
      .then((data: any) => {
        setSettings(data);
        setGeminiModel(data.gemini_model || 'gemini-2.0-flash');
      })
      .catch(() => toast.error('Failed to load settings'))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload: any = { gemini_model: geminiModel };
      if (geminiKey) payload.gemini_api_key = geminiKey;
      const updated = await settingsAPI.update(payload);
      setSettings(updated);
      setGeminiKey('');
      toast.success('Configuration saved');
    } catch {
      toast.error('Failed to update settings');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 space-y-3">
        <Loader2 className="h-7 w-7 animate-spin text-[#3B82F6]" />
        <span className="text-xs text-[#A1A1AA] font-mono tracking-wider uppercase">Loading Platform Configuration...</span>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div className="border-b border-[#303033] pb-4">
        <div className="flex items-center gap-2.5">
          <h1 className="text-xl font-semibold text-[#F5F5F5] tracking-tight">Platform Configuration</h1>
          <span className="px-2 py-0.5 text-[10px] font-mono font-medium rounded bg-[#222225] text-[#A1A1AA] border border-[#303033]">
            SYSTEM SETTINGS
          </span>
        </div>
        <p className="text-xs text-[#A1A1AA] mt-1">Configure Google Gemini AI integration and scan parameters</p>
      </div>

      {/* User Profile Card */}
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5">
        <div className="flex items-center justify-between pb-3 border-b border-[#303033] mb-3">
          <h3 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wider">
            Operator Profile & Authentication
          </h3>
          <span className="text-[10px] font-mono text-[#A1A1AA] bg-[#222225] px-1.5 py-0.5 rounded border border-[#303033]">
            ACTIVE SESSION
          </span>
        </div>
        <div className="grid sm:grid-cols-2 gap-4 text-xs">
          <div>
            <span className="text-[#A1A1AA] text-[11px] uppercase font-mono tracking-wider">Authenticated Username</span>
            <p className="font-semibold text-[#F5F5F5] mt-1 font-mono">{user?.username}</p>
          </div>
          <div>
            <span className="text-[#A1A1AA] text-[11px] uppercase font-mono tracking-wider">Operator Email</span>
            <p className="font-semibold text-[#F5F5F5] mt-1 font-mono">{user?.email}</p>
          </div>
        </div>
      </div>

      {/* Gemini AI Integration */}
      <form onSubmit={handleSave} className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5 space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-[#303033]">
          <div className="flex items-center gap-2">
            <Cpu className="h-4 w-4 text-[#3B82F6]" />
            <h3 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wider">
              Google Gemini AI Engine Integration
            </h3>
          </div>
          {settings?.gemini_api_key_configured ? (
            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-mono font-medium bg-[#22C55E]/15 text-[#22C55E] border border-[#22C55E]/30 uppercase tracking-wider">
              <CheckCircle2 className="h-3 w-3" /> AI Active
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-mono font-medium bg-[#EAB308]/15 text-[#EAB308] border border-[#EAB308]/30 uppercase tracking-wider">
              <AlertCircle className="h-3 w-3" /> Deterministic Mode
            </span>
          )}
        </div>

        <p className="text-xs text-[#A1A1AA] leading-relaxed">
          When configured, Google Gemini assists in generating contextual test payloads, interpreting complex responses,
          and tailoring remediation guidance. If unconfigured, the security engine executes deterministic checks safely.
        </p>

        <div>
          <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
            Gemini API Key
          </label>
          <div className="relative">
            <input
              type={showKey ? 'text' : 'password'}
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder={settings?.gemini_api_key_configured ? '•••••••••••••••••••••••••••••••• (Leave blank to keep existing key)' : 'Enter your Google Gemini API key'}
              className="w-full pl-3 pr-9 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] placeholder-[#71717A] font-mono focus:outline-none focus:border-[#3B82F6] transition-colors"
            />
            <button
              type="button"
              onClick={() => setShowKey(!showKey)}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#71717A] hover:text-[#A1A1AA]"
            >
              {showKey ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
            </button>
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-[#A1A1AA] uppercase tracking-wider mb-1.5">
            Gemini Model Identifier
          </label>
          <select
            value={geminiModel}
            onChange={(e) => setGeminiModel(e.target.value)}
            className="w-full px-3 py-2 bg-[#222225] border border-[#303033] rounded-md text-xs text-[#F5F5F5] font-mono focus:outline-none focus:border-[#3B82F6] transition-colors"
          >
            <option value="gemini-2.0-flash">gemini-2.0-flash (Recommended: Low Latency & High Precision)</option>
            <option value="gemini-1.5-flash">gemini-1.5-flash</option>
            <option value="gemini-1.5-pro">gemini-1.5-pro</option>
          </select>
        </div>

        <div className="pt-2 flex justify-end border-t border-[#303033]">
          <button
            type="submit"
            disabled={saving}
            className="flex items-center gap-1.5 px-3.5 py-1.5 bg-[#3B82F6] hover:bg-blue-600 disabled:opacity-50 text-white rounded-md text-xs font-medium transition-colors"
          >
            {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            <span>Save Configuration</span>
          </button>
        </div>
      </form>

      {/* Environment Info */}
      <div className="bg-[#1C1C1E] border border-[#303033] rounded-lg p-5">
        <h3 className="text-xs font-semibold text-[#F5F5F5] uppercase tracking-wider mb-3 flex items-center gap-2 pb-2.5 border-b border-[#303033]">
          <Shield className="h-3.5 w-3.5 text-[#3B82F6]" />
          Platform Runtime Context
        </h3>
        <div className="space-y-2 text-xs font-mono text-[#F5F5F5]">
          <div className="flex justify-between py-1 border-b border-[#303033]/60">
            <span className="text-[#A1A1AA] font-sans">Operating Environment</span>
            <span>{settings?.app_env || 'production'}</span>
          </div>
          <div className="flex justify-between py-1 border-b border-[#303033]/60">
            <span className="text-[#A1A1AA] font-sans">Backend Gateway URL</span>
            <span>{settings?.backend_url || 'http://127.0.0.1:8000'}</span>
          </div>
          <div className="flex justify-between py-1">
            <span className="text-[#A1A1AA] font-sans">Frontend Port</span>
            <span>80 (HTTP / api-security.local)</span>
          </div>
        </div>
      </div>
    </div>
  );
}
