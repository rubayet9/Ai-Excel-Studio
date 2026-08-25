import { Key, Globe, Brain, Palette } from "lucide-react";

/**
 * Settings page for API keys, AI config, and app preferences.
 */
export function SettingsPage() {
  return (
    <div className="max-w-3xl mx-auto space-y-6 animate-fade-in">
      <h1 className="text-xl font-semibold">Settings</h1>

      {/* API Keys */}
      <SettingsSection
        icon={Key}
        title="API Keys"
        description="Configure your AI and Google API credentials"
      >
        <SettingsField
          label="Gemini API Key"
          placeholder="Enter your Gemini API key"
          type="password"
          id="gemini-api-key"
        />
        <SettingsField
          label="Google Maps API Key"
          placeholder="Enter your Google Maps API key"
          type="password"
          id="google-maps-api-key"
        />
      </SettingsSection>

      {/* AI Configuration */}
      <SettingsSection
        icon={Brain}
        title="AI Configuration"
        description="Configure AI provider and model settings"
      >
        <SettingsField
          label="AI Provider"
          value="Gemini"
          disabled
          id="ai-provider"
        />
        <SettingsField
          label="Model"
          value="gemini-2.0-flash"
          disabled
          id="ai-model"
        />
      </SettingsSection>

      {/* Appearance */}
      <SettingsSection
        icon={Palette}
        title="Appearance"
        description="Theme and display preferences"
      >
        <div className="flex gap-2">
          {(["dark", "light", "system"] as const).map((theme) => (
            <button
              key={theme}
              className={`px-4 py-2 rounded-lg text-sm capitalize transition-all ${
                theme === "dark"
                  ? "bg-brand-600/20 text-brand-400 border border-brand-500/30"
                  : "bg-surface-800/50 text-surface-400 border border-surface-700/30 hover:border-surface-600"
              }`}
            >
              {theme}
            </button>
          ))}
        </div>
      </SettingsSection>

      {/* Language */}
      <SettingsSection
        icon={Globe}
        title="Language"
        description="Interface language preference"
      >
        <div className="flex gap-2">
          {[
            { code: "en", label: "English" },
            { code: "bn", label: "বাংলা" },
          ].map((lang) => (
            <button
              key={lang.code}
              className={`px-4 py-2 rounded-lg text-sm transition-all ${
                lang.code === "en"
                  ? "bg-brand-600/20 text-brand-400 border border-brand-500/30"
                  : "bg-surface-800/50 text-surface-400 border border-surface-700/30 hover:border-surface-600"
              }`}
            >
              {lang.label}
            </button>
          ))}
        </div>
      </SettingsSection>
    </div>
  );
}

function SettingsSection({
  icon: Icon,
  title,
  description,
  children,
}: {
  icon: React.ComponentType<{ size?: number; className?: string }>;
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <div className="glass-card p-5 space-y-4">
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-surface-800 flex items-center justify-center">
          <Icon size={16} className="text-brand-400" />
        </div>
        <div>
          <h2 className="text-sm font-medium">{title}</h2>
          <p className="text-xs text-surface-500">{description}</p>
        </div>
      </div>
      <div className="space-y-3 pl-11">{children}</div>
    </div>
  );
}

function SettingsField({
  label,
  placeholder,
  value,
  type = "text",
  disabled = false,
  id,
}: {
  label: string;
  placeholder?: string;
  value?: string;
  type?: string;
  disabled?: boolean;
  id: string;
}) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="text-xs text-surface-400">
        {label}
      </label>
      <input
        id={id}
        type={type}
        placeholder={placeholder}
        defaultValue={value}
        disabled={disabled}
        className="prompt-input text-sm py-2 disabled:opacity-50 disabled:cursor-not-allowed"
      />
    </div>
  );
}
