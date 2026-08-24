import { useState } from "react";
import { ClipboardPaste, ListChecks, Link2 } from "lucide-react";

const EMPLOYMENT_TYPES = ["", "Full-time", "Part-time", "Contract", "Temporary", "Internship", "Other"];

const initialFields = {
  title: "",
  company: "",
  location: "",
  department: "",
  salary_range: "",
  employment_type: "",
  required_experience: "",
  required_education: "",
  industry: "",
  function: "",
  description: "",
  requirements: "",
  benefits: "",
  contact_email: "",
  telecommuting: false,
  has_company_logo: false,
  has_questions: false,
};

export default function ScanForm({ onSubmit, onSubmitUrl, loading }) {
  const [mode, setMode] = useState("paste"); // paste | structured | url
  const [pasteText, setPasteText] = useState("");
  const [fields, setFields] = useState(initialFields);
  const [url, setUrl] = useState("");
  const [touched, setTouched] = useState(false);

  const handleField = (key) => (e) => {
    const value = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    setFields((f) => ({ ...f, [key]: value }));
  };

  const isEmpty =
    mode === "paste" ? !pasteText.trim() :
    mode === "url" ? !url.trim() :
    !(fields.title.trim() || fields.description.trim());

  const handleSubmit = (e) => {
    e.preventDefault();
    setTouched(true);
    if (isEmpty || loading) return;

    if (mode === "url") {
      onSubmitUrl(url.trim());
      return;
    }
    if (mode === "paste") {
      onSubmit({ raw_text: pasteText });
      return;
    }
    onSubmit(fields);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <div className="inline-flex rounded-lg border border-hairline bg-surface p-1">
        <ModeButton icon={ClipboardPaste} active={mode === "paste"} onClick={() => setMode("paste")}>
          Paste posting
        </ModeButton>
        <ModeButton icon={ListChecks} active={mode === "structured"} onClick={() => setMode("structured")}>
          Enter details
        </ModeButton>
        <ModeButton icon={Link2} active={mode === "url"} onClick={() => setMode("url")}>
          From URL
        </ModeButton>
      </div>

      {mode === "paste" && (
        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink">
            Paste the full job posting
          </label>
          <textarea
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            rows={14}
            maxLength={20000}
            placeholder={
              "Paste the entire posting here — title, company description, requirements, benefits, salary, everything.\n\nExample:\nMarketing Assistant — Remote\nEarn $4,000/week, no experience needed! Apply now, limited spots..."
            }
            className="w-full resize-y rounded-lg border border-hairline bg-surface px-4 py-3 text-sm text-ink placeholder:text-ink-muted/60 focus:border-brand focus:outline-none"
          />
          <div className="mt-1 flex items-center justify-between text-xs text-ink-muted">
            <span>{touched && isEmpty ? "Paste a job posting to continue." : "\u00A0"}</span>
            <span className="font-mono">{pasteText.length}/20,000</span>
          </div>
        </div>
      )}

      {mode === "url" && (
        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink">
            Public job posting URL
          </label>
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/jobs/marketing-assistant"
            className="w-full rounded-lg border border-hairline bg-surface px-4 py-3 text-sm text-ink placeholder:text-ink-muted/60 focus:border-brand focus:outline-none"
          />
          <p className="mt-1.5 text-xs text-ink-muted">
            {touched && isEmpty
              ? "Enter a URL to continue."
              : "We fetch only publicly accessible pages — no logins, paywalls, or authenticated content."}
          </p>
        </div>
      )}

      {mode === "structured" && (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField label="Job title" value={fields.title} onChange={handleField("title")} />
            <TextField label="Company name" value={fields.company} onChange={handleField("company")} />
            <TextField label="Location" value={fields.location} onChange={handleField("location")} placeholder="US, NY, New York" />
            <TextField label="Department" value={fields.department} onChange={handleField("department")} />
            <TextField label="Salary range" value={fields.salary_range} onChange={handleField("salary_range")} placeholder="50000-70000" />
            <SelectField
              label="Employment type"
              value={fields.employment_type}
              onChange={handleField("employment_type")}
              options={EMPLOYMENT_TYPES}
            />
            <TextField label="Required experience" value={fields.required_experience} onChange={handleField("required_experience")} placeholder="Mid-Senior level" />
            <TextField label="Required education" value={fields.required_education} onChange={handleField("required_education")} placeholder="Bachelor's Degree" />
            <TextField label="Industry" value={fields.industry} onChange={handleField("industry")} />
            <TextField label="Function" value={fields.function} onChange={handleField("function")} />
            <TextField label="Contact email" value={fields.contact_email} onChange={handleField("contact_email")} placeholder="hr@company.com" />
          </div>

          <TextArea label="Description" value={fields.description} onChange={handleField("description")} rows={6} />
          <TextArea label="Requirements" value={fields.requirements} onChange={handleField("requirements")} rows={3} />
          <TextArea label="Benefits" value={fields.benefits} onChange={handleField("benefits")} rows={3} />

          <div className="flex flex-wrap gap-5 pt-1">
            <Checkbox label="Telecommuting" checked={fields.telecommuting} onChange={handleField("telecommuting")} />
            <Checkbox label="Has company logo" checked={fields.has_company_logo} onChange={handleField("has_company_logo")} />
            <Checkbox label="Has screening questions" checked={fields.has_questions} onChange={handleField("has_questions")} />
          </div>
          {touched && isEmpty && (
            <p className="text-xs text-risk-critical">Add at least a title or description to continue.</p>
          )}
        </div>
      )}

      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-brand px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-brand-dim disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto"
      >
        {loading ? "Scanning\u2026" : "Run scan"}
      </button>
    </form>
  );
}

function ModeButton({ icon: Icon, active, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
        active ? "bg-ink text-white" : "text-ink-muted hover:text-ink"
      }`}
    >
      <Icon size={14} />
      {children}
    </button>
  );
}

function TextField({ label, ...props }) {
  return (
    <label className="block text-sm">
      <span className="mb-1.5 block font-medium text-ink">{label}</span>
      <input
        type="text"
        maxLength={500}
        {...props}
        className="w-full rounded-lg border border-hairline bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-muted/60 focus:border-brand focus:outline-none"
      />
    </label>
  );
}

function SelectField({ label, value, onChange, options }) {
  return (
    <label className="block text-sm">
      <span className="mb-1.5 block font-medium text-ink">{label}</span>
      <select
        value={value}
        onChange={onChange}
        className="w-full rounded-lg border border-hairline bg-surface px-3 py-2 text-sm text-ink focus:border-brand focus:outline-none"
      >
        {options.map((o) => (
          <option key={o} value={o}>{o || "\u2014"}</option>
        ))}
      </select>
    </label>
  );
}

function TextArea({ label, rows, ...props }) {
  return (
    <label className="block text-sm">
      <span className="mb-1.5 block font-medium text-ink">{label}</span>
      <textarea
        rows={rows}
        maxLength={20000}
        {...props}
        className="w-full resize-y rounded-lg border border-hairline bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-muted/60 focus:border-brand focus:outline-none"
      />
    </label>
  );
}

function Checkbox({ label, checked, onChange }) {
  return (
    <label className="flex items-center gap-2 text-sm text-ink">
      <input
        type="checkbox"
        checked={checked}
        onChange={onChange}
        className="h-4 w-4 rounded border-hairline text-brand focus:ring-brand"
      />
      {label}
    </label>
  );
}
