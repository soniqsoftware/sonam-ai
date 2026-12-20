import { useEffect, useState } from "react";
import {
  Activity, AudioLines, BookOpen, Bot, BrainCircuit, Boxes, Database, Eye, FlaskConical,
  Gauge, KeyRound, LayoutDashboard, MessageSquare, Microscope, Settings as SettingsIcon,
  Sparkles,
} from "lucide-react";
import { Badge, Button, Card, Input } from "./components/ui";
import { apiGet, apiPost } from "./lib/api";
import { supabase, supabaseConfigured } from "./lib/supabase";
import { cn } from "./lib/utils";

type PageId =
  | "dashboard" | "chat" | "playground" | "models" | "training" | "datasets" | "experiments"
  | "evaluation" | "research" | "knowledge" | "vision" | "audio" | "agent" | "api" | "settings";

const NAV: { id: PageId; label: string; icon: React.ElementType; hint: string }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, hint: "System overview" },
  { id: "chat", label: "AI Chat Studio", icon: MessageSquare, hint: "Real inference when configured" },
  { id: "playground", label: "Model Playground", icon: FlaskConical, hint: "Try a registered model" },
  { id: "models", label: "Model Registry", icon: Boxes, hint: "Versions & adapters" },
  { id: "training", label: "Training Center", icon: BrainCircuit, hint: "LoRA / QLoRA jobs" },
  { id: "datasets", label: "Dataset Manager", icon: Database, hint: "Validate JSONL data" },
  { id: "experiments", label: "Experiment Tracker", icon: Activity, hint: "Runs & metrics" },
  { id: "evaluation", label: "Evaluation Lab", icon: Gauge, hint: "Sinhala + English benchmarks" },
  { id: "research", label: "Research Workspace", icon: Microscope, hint: "Sources & notes" },
  { id: "knowledge", label: "Knowledge Base", icon: BookOpen, hint: "RAG documents (Phase 10)" },
  { id: "vision", label: "Vision Lab", icon: Eye, hint: "Separate vision model (Phase 11)" },
  { id: "audio", label: "Audio Lab", icon: AudioLines, hint: "STT/TTS adapters (Phase 11)" },
  { id: "agent", label: "Agent Studio", icon: Bot, hint: "Tools with confirmation" },
  { id: "api", label: "API Management", icon: KeyRound, hint: "Keys are hashed, never stored plain" },
  { id: "settings", label: "Settings", icon: SettingsIcon, hint: "Configuration & security" },
];

function PageShell({ title, sub, children }: { title: string; sub: string; children: React.ReactNode }) {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      <p className="mt-1 text-sm text-zinc-400">{sub}</p>
      <div className="mt-6">{children}</div>
    </div>
  );
}

function StatCard({ label, value, note, good }: { label: string; value: string; note: string; good?: boolean }) {
  return (
    <Card>
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">{label}</p>
        <span className={cn("h-2 w-2 rounded-full", good ? "bg-emerald-400" : "bg-zinc-600")} />
      </div>
      <p className="mt-2 text-xl font-semibold">{value}</p>
      <p className="mt-1 text-xs text-zinc-500">{note}</p>
    </Card>
  );
}

/* ---------------------------------- pages ---------------------------------- */

function Dashboard({ go }: { go: (p: PageId) => void }) {
  const [health, setHealth] = useState<any>(null);
  const [info, setInfo] = useState<any>(null);
  const [models, setModels] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        setHealth(await apiGet("/api/v1/system/health"));
        setInfo(await apiGet("/api/v1/system/info"));
        setModels(await apiGet("/api/v1/models"));
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    })();
  }, []);

  return (
    <PageShell title="AI Research Studio" sub="Build. Train. Evaluate. Improve. — SonaM.1 v0.1.0">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Backend" value={health ? "Online" : "Offline"}
          note={error ? "Start: uvicorn app.main:app --port 8000" : `Health check OK`} good={Boolean(health)} />
        <StatCard label="Supabase" value={info?.supabase_configured ? "Configured" : "Not configured"}
          note={info?.supabase_configured ? "DB/Auth linked to backend" : "Set SUPABASE_URL + keys on server"} good={info?.supabase_configured} />
        <StatCard label="Inference model" value={info?.model_configured ? "Configured" : "None yet"}
          note={info?.model_id ?? "Set SONAM_MODEL_ID on a GPU host"} good={info?.model_configured} />
        <StatCard label="Registered models" value={models ? String(models.items?.length ?? 0) : "—"}
          note="Live count from the registry API" good={(models?.items?.length ?? 0) > 0} />
      </div>
      {error && <p className="mt-4 rounded-lg border border-amber-900 bg-amber-950/40 px-4 py-3 text-sm text-amber-200">Backend unreachable ({error}). The UI is running; data cards will fill in once the API is up.</p>}
      <h2 className="mt-8 text-sm font-semibold uppercase tracking-wider text-zinc-400">Dashboard modules</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {NAV.filter((n) => n.id !== "dashboard").map((n) => (
          <button key={n.id} onClick={() => go(n.id)}
            className="group rounded-2xl border border-zinc-800 bg-zinc-900/60 p-4 text-left transition hover:border-indigo-500/60 hover:bg-zinc-900">
            <n.icon className="h-5 w-5 text-indigo-300" />
            <p className="mt-2 font-medium group-hover:text-indigo-200">{n.label}</p>
            <p className="text-sm text-zinc-500">{n.hint}</p>
          </button>
        ))}
      </div>
      <Card className="mt-6">
        <p className="flex items-center gap-2 text-sm font-medium"><Sparkles className="h-4 w-4 text-indigo-300" /> Honesty note</p>
        <p className="mt-1 text-sm text-zinc-400">
          No fake statistics or fabricated model replies are shown. Counts come from the real API;
          chat returns a clear “model not configured” (503) until a base model + GPU host are set.
        </p>
      </Card>
    </PageShell>
  );
}

type Msg = { role: "user" | "assistant" | "system"; content: string };

function ChatStudio() {
  const [messages, setMessages] = useState<Msg[]>([
    { role: "system", content: "Welcome to SonaM.1 Chat Studio. Send a message — replies come from the configured inference model, or an honest 503 error." },
  ]);
  const [input, setInput] = useState("");
  const [temp, setTemp] = useState(0.7);
  const [busy, setBusy] = useState(false);

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setMessages((m) => [...m, { role: "user", content: text }]);
    setInput(""); setBusy(true);
    try {
      const res: any = await apiPost("/api/v1/chat", { message: text, temperature: temp, max_tokens: 512 });
      setMessages((m) => [...m, { role: "assistant", content: String(res.reply ?? "") }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "system", content: `⚠️ ${e instanceof Error ? e.message : e}` }]);
    } finally { setBusy(false); }
  }

  return (
    <PageShell title="AI Chat Studio" sub="Streaming lands with the GPU host (Phase 5); errors are shown, never hidden.">
      <Card className="flex h-[62vh] flex-col p-0">
        <div className="scroll-thin flex-1 space-y-3 overflow-y-auto p-4">
          {messages.map((m, i) => (
            <div key={i} className={cn("max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm",
              m.role === "user" && "ml-auto bg-indigo-500 text-white",
              m.role === "assistant" && "bg-zinc-800 text-zinc-100",
              m.role === "system" && "border border-zinc-800 bg-zinc-950 text-zinc-400")}>
              {m.content}
            </div>
          ))}
          {busy && <p className="text-sm text-zinc-500">Generating…</p>}
        </div>
        <div className="border-t border-zinc-800 p-4">
          <label className="mb-2 flex items-center gap-3 text-xs text-zinc-400">
            Temperature <b className="text-zinc-200">{temp.toFixed(1)}</b>
            <input type="range" min={0} max={2} step={0.1} value={temp}
              onChange={(e) => setTemp(Number(e.target.value))} className="accent-indigo-400" />
          </label>
          <div className="flex gap-2">
            <Input value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()} placeholder="Message SonaM.1… (Sinhala or English)" />
            <Button onClick={send} disabled={busy}>Send</Button>
          </div>
        </div>
      </Card>
    </PageShell>
  );
}

function TrainingCenter() {
  const [form, setForm] = useState({ base_model: "", environment: "colab", epochs: 3, learning_rate: 0.0002, lora_r: 16, lora_alpha: 32, sequence_length: 1024, batch_size: 2, gradient_accumulation_steps: 8 });
  const [result, setResult] = useState<string>("");
  const set = (k: string, v: any) => setForm((f) => ({ ...f, [k]: v }));

  async function validate() {
    try {
      const res: any = await apiPost("/api/v1/training/configs/validate", form);
      setResult(JSON.stringify(res, null, 2));
    } catch (e) { setResult(`Error: ${e instanceof Error ? e.message : e}`); }
  }
  const field = (label: string, el: React.ReactNode) => (
    <label className="block text-xs font-medium uppercase tracking-wider text-zinc-500">{label}
      <div className="mt-1.5 normal-case tracking-normal">{el}</div></label>
  );
  return (
    <PageShell title="Training Center" sub="Configure LoRA/QLoRA, validate, then run the Colab/Kaggle notebook. Arena cannot remote-control notebook sessions.">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-4">
          {field("Base model (HF id)", <Input value={form.base_model} onChange={(e) => set("base_model", e.target.value)} placeholder="org/small-licensed-model" />)}
          {field("Environment", (
            <select value={form.environment} onChange={(e) => set("environment", e.target.value)}
              className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm">
              <option value="colab">Google Colab</option><option value="kaggle">Kaggle</option>
              <option value="local">Local</option><option value="external">External worker</option>
            </select>))}
          <div className="grid grid-cols-2 gap-3">
            {([
              ["epochs", "Epochs"], ["learning_rate", "Learning rate"], ["lora_r", "LoRA rank (r)"],
              ["lora_alpha", "LoRA alpha"], ["sequence_length", "Sequence length"], ["batch_size", "Batch size"],
              ["gradient_accumulation_steps", "Grad. accumulation"],
            ] as const).map(([k, label]) => (
              <Input key={k} type="number" step="any" value={(form as any)[k]}
                onChange={(e) => set(k, Number(e.target.value))} placeholder={label} aria-label={label} />
            ))}
          </div>
          <Button onClick={validate} className="w-full">Validate configuration</Button>
        </Card>
        <div className="space-y-4">
          <Card>
            <p className="text-sm font-medium">Next steps (real workflow)</p>
            <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-zinc-400">
              <li>Validate a dataset in Dataset Manager.</li>
              <li>Open <code className="text-zinc-200">notebooks/colab/04_lora_training.ipynb</code> on a GPU runtime.</li>
              <li>Run, download adapter, publish to Hugging Face Hub.</li>
              <li>Register the version + evaluation via the API/DB.</li>
            </ol>
          </Card>
          {result && <pre className="scroll-thin max-h-80 overflow-auto rounded-2xl border border-zinc-800 bg-zinc-950 p-4 text-xs text-emerald-200">{result}</pre>}
        </div>
      </div>
    </PageShell>
  );
}

const SAMPLE_JSONL = [
  JSON.stringify({ instruction: "Explain photosynthesis simply.", output: "Plants use sunlight, water and CO2 to make food and oxygen." }),
  JSON.stringify({ instruction: "ප්‍රකාශ සංස්ලේෂණය සරලව පැහැදිලි කරන්න.", output: "ශාක සූර්ය ආලෝකය, ජලය සහ කාබන් ඩයොක්සයිඩ් භාවිත කර ආහාර හා ඔක්සිජන් සාදයි." }),
].join("\n");

function DatasetManager() {
  const [text, setText] = useState(SAMPLE_JSONL);
  const [report, setReport] = useState<any>(null);
  const [error, setError] = useState("");
  async function validate() {
    setError(""); setReport(null);
    try { setReport(await apiPost("/api/v1/datasets/validate", { name: "pasted-dataset.jsonl", jsonl_text: text })); }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); }
  }
  return (
    <PageShell title="Dataset Manager" sub="Paste JSONL with instruction/output fields. Validation runs on the real backend (dedup, language, errors).">
      <Card>
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={8}
          className="scroll-thin w-full rounded-lg border border-zinc-700 bg-zinc-950 p-3 font-mono text-xs text-zinc-100 focus:border-indigo-400 focus:outline-none" />
        <div className="mt-3 flex items-center gap-3">
          <Button onClick={validate}>Validate dataset</Button>
          <span className="text-xs text-zinc-500">Check the dataset license before training on it.</span>
        </div>
        {error && <p className="mt-3 text-sm text-red-300">{error}</p>}
        {report && (
          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <StatCard label="Valid rows" value={String(report.valid_rows)} note={`of ${report.total_rows} total`} good />
            <StatCard label="Invalid" value={String(report.invalid_rows)} note={`${report.duplicates_removed} duplicates`} />
            <StatCard label="Sinhala (si)" value={String(report.languages?.si ?? 0)} note="Script-based detection" good={(report.languages?.si ?? 0) > 0} />
            <StatCard label="English (en)" value={String(report.languages?.en ?? 0)} note="Script-based detection" good={(report.languages?.en ?? 0) > 0} />
            {report.errors?.length > 0 && <pre className="rounded-xl bg-zinc-950 p-3 text-xs text-amber-200 sm:col-span-4">{report.errors.join("\n")}</pre>}
          </div>
        )}
      </Card>
    </PageShell>
  );
}

function SimpleList({ title, items, empty }: { title: string; items: any[]; empty: string }) {
  return (
    <Card>
      <p className="font-medium">{title}</p>
      {items.length === 0 ? <p className="mt-2 text-sm text-zinc-500">{empty}</p> : (
        <ul className="mt-2 space-y-2">{items.map((it, i) => <li key={i} className="text-sm text-zinc-300">{JSON.stringify(it)}</li>)}</ul>
      )}
    </Card>
  );
}

function PhasePage({ page }: { page: PageId }) {
  const [tools, setTools] = useState<any[]>([]);
  const [keyInput, setKeyInput] = useState("");
  const [keyHash, setKeyHash] = useState("");
  useEffect(() => {
    if (page === "agent") apiGet("/api/v1/agents/tools", true).then((r: any) => setTools(r.items ?? [])).catch(() => setTools([]));
  }, [page]);

  async function hashKey() {
    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(keyInput));
    setKeyHash([...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join(""));
  }

  const content: Record<string, React.ReactNode> = {
    playground: <SimpleList title="Model Playground" items={[]} empty="No model is loaded yet. Pick a licensed base model, set SONAM_MODEL_ID on the backend host, then chat here / in Chat Studio." />,
    models: <SimpleList title="Model Registry" items={[]} empty="Registry table `models` is live in Supabase with RLS. Rows appear here once a version is registered after a real training run — no placeholder rows are inserted." />,
    experiments: <SimpleList title="Experiments" items={[]} empty="No experiments recorded yet. Training runs from Colab/Kaggle are registered via /api/v1 (Phase 5 wiring)." />,
    evaluation: (
      <div className="space-y-4">
        <SimpleList title="Evaluation results" items={[]} empty="No evaluations recorded yet. Baseline set: ai/benchmarks/baseline_si_en.jsonl (si + en prompts)." />
        <Card><p className="text-sm text-zinc-400">Metrics planned: task accuracy/keyword scores, perplexity where meaningful, latency, memory, hallucination spot-checks — published only with reproducible evidence.</p></Card>
      </div>),
    research: <Card><p className="text-sm text-zinc-400">Workflow: collect sources → organise in Knowledge Base (Phase 10) → cite in chat/research notes. RAG knowledge is kept separate from model weights.</p></Card>,
    knowledge: <SimpleList title="Knowledge Base (RAG)" items={[]} empty="Phase 10: documents will be chunked and indexed (FAISS first, pgvector later). Nothing is indexed yet — this page does not fake retrieval." />,
    vision: <Card><p className="text-sm text-zinc-400">Phase 11: a compatible vision model is integrated as a separate adapter with its own evaluation. It is not claimed as a base-model ability.</p></Card>,
    audio: <Card><p className="text-sm text-zinc-400">Phase 11: speech-to-text / text-to-speech adapters, evaluated separately (e.g. Sinhala ASR accuracy).</p></Card>,
    agent: <SimpleList title="Declared agent tools" items={tools} empty="Loading tools from /api/v1/agents/tools… Destructive tools will require explicit confirmation." />,
    api: (
      <Card className="space-y-3">
        <p className="text-sm text-zinc-400">API keys are stored as SHA-256 hashes only. Try the hashing the backend uses — the plaintext never leaves this page, and the hash is what belongs in the <code className="text-zinc-200">api_keys</code> table.</p>
        <div className="flex gap-2"><Input value={keyInput} onChange={(e) => setKeyInput(e.target.value)} placeholder="Type a test API key…" /><Button onClick={hashKey} variant="secondary">Hash it</Button></div>
        {keyHash && <p className="break-all rounded-lg bg-zinc-950 p-3 font-mono text-xs text-emerald-200">{keyHash}</p>}
      </Card>),
    settings: (
      <Card className="space-y-2 text-sm text-zinc-300">
        <p>Supabase (frontend): {supabaseConfigured ? <Badge className="border-emerald-800 bg-emerald-950 text-emerald-200">configured (publishable key)</Badge> : <Badge>env not set in this build</Badge>}</p>
        <p>API base: <code className="text-zinc-100">{import.meta.env.VITE_API_BASE_URL || "(dev proxy → backend :8000)"}</code></p>
        <p className="text-zinc-500">Security: service_role key and tokens never go in frontend code. See SECURITY.md. Rotate any token that was ever shared in chat.</p>
      </Card>),
    dashboard: null, chat: null, training: null, datasets: null,
  };
  const meta = NAV.find((n) => n.id === page)!;
  return (
    <PageShell title={meta.label} sub={meta.hint}>
      {content[page]}
    </PageShell>
  );
}

/* ----------------------------------- app ----------------------------------- */

export default function App() {
  const [page, setPage] = useState<PageId>("dashboard");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [authMsg, setAuthMsg] = useState("");

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => setUserEmail(data.session?.user?.email ?? null));
    const { data: sub } = supabase.auth.onAuthStateChange((_e, s) => setUserEmail(s?.user?.email ?? null));
    return () => sub.subscription.unsubscribe();
  }, []);

  async function signIn() {
    if (!supabase) return;
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    setAuthMsg(error ? error.message : "Signed in ✔");
  }

  const render = () => {
    if (page === "dashboard") return <Dashboard go={setPage} />;
    if (page === "chat") return <ChatStudio />;
    if (page === "training") return <TrainingCenter />;
    if (page === "datasets") return <DatasetManager />;
    return <PhasePage page={page} />;
  };

  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-zinc-800/80 bg-zinc-950/70 p-4 backdrop-blur lg:flex">
        <div className="flex items-center gap-2 px-2 py-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500 font-bold shadow-[0_0_24px_rgba(99,102,241,.5)]">S</span>
          <div>
            <p className="font-semibold leading-none">SonaM.1</p>
            <p className="text-[11px] text-zinc-500">AI Research Studio · v0.1.0</p>
          </div>
        </div>
        <nav className="scroll-thin mt-4 flex-1 space-y-1 overflow-y-auto pr-1">
          {NAV.map((n) => (
            <button key={n.id} onClick={() => setPage(n.id)}
              className={cn("flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm transition",
                page === n.id ? "bg-indigo-500/15 text-indigo-200" : "text-zinc-400 hover:bg-zinc-800/70 hover:text-zinc-100")}>
              <n.icon className="h-4 w-4 shrink-0" />{n.label}
            </button>
          ))}
        </nav>
        <div className="border-t border-zinc-800 pt-3">
          {supabaseConfigured ? (
            userEmail ? (
              <div className="space-y-2 px-1 text-sm">
                <p className="truncate text-zinc-300">{userEmail}</p>
                <Button variant="outline" className="w-full" onClick={() => supabase?.auth.signOut()}>Sign out</Button>
              </div>
            ) : (
              <div className="space-y-2">
                <Input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" type="email" />
                <Input value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" type="password"
                  onKeyDown={(e) => e.key === "Enter" && signIn()} />
                <Button className="w-full" onClick={signIn}>Sign in</Button>
                {authMsg && <p className="text-xs text-zinc-400">{authMsg}</p>}
              </div>
            )
          ) : (
            <p className="px-1 text-xs leading-relaxed text-zinc-500">Supabase env not set in this build — backend dev mode. Set VITE_SUPABASE_URL + publishable key for real login.</p>
          )}
        </div>
      </aside>

      <main className="min-w-0 flex-1">
        <div className="sticky top-0 z-10 border-b border-zinc-800/80 bg-zinc-950/80 backdrop-blur lg:hidden">
          <div className="flex items-center gap-2 px-4 py-3">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500 font-bold">S</span>
            <p className="font-semibold">SonaM.1</p><Badge>Prototype</Badge>
          </div>
          <nav className="scroll-thin flex gap-1 overflow-x-auto px-3 pb-3">
            {NAV.map((n) => (
              <button key={n.id} onClick={() => setPage(n.id)}
                className={cn("whitespace-nowrap rounded-lg px-3 py-1.5 text-xs",
                  page === n.id ? "bg-indigo-500 text-white" : "bg-zinc-800 text-zinc-300")}>{n.label}</button>
            ))}
          </nav>
        </div>
        <div className="hidden px-6 pt-6 lg:block"><Badge className="border-indigo-800 bg-indigo-950 text-indigo-200">SonaM.1 · Prototype — real API, no fake data</Badge></div>
        {render()}
      </main>
    </div>
  );
}
