import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Send, Sparkles } from 'lucide-react';
import { api } from '../api';

const QUICK_PROMPTS = [
  'Which sectors are attractive right now and showing institutional accumulation?',
  'Which stocks are attractive for 15-day swing trading?',
  'Which sectors could benefit from current geopolitical developments?',
  'Compare HDFCBANK and ICICIBANK',
  'Should I continue holding my stocks?',
  'What is the outlook for Renewable Energy and Defence?',
];

function renderInline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g);
  return parts.map((p, i) => {
    if (p.startsWith('**') && p.endsWith('**')) return <strong key={i}>{p.slice(2, -2)}</strong>;
    if (p.startsWith('*') && p.endsWith('*')) return <em key={i}>{p.slice(1, -1)}</em>;
    if (p.startsWith('`') && p.endsWith('`')) return <code key={i}>{p.slice(1, -1)}</code>;
    return <span key={i}>{p}</span>;
  });
}

function FormattedMarkdown({ text }: { text: string }) {
  const lines = text.split('\n');
  const blocks: ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i].trim();
    if (!line) {
      i += 1;
      continue;
    }

    // Markdown table block
    if (line.startsWith('|') && i + 1 < lines.length && lines[i + 1].trim().startsWith('|---')) {
      const headers = line.split('|').filter((c) => c.trim() !== '').map((c) => c.trim());
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(lines[i].split('|').filter((c) => c.trim() !== '').map((c) => c.trim()));
        i += 1;
      }
      blocks.push(
        <div className="table-wrap" key={`tbl-${i}`} style={{ margin: '8px 0' }}>
          <table className="data-table" style={{ fontSize: 12 }}>
            <thead>
              <tr>{headers.map((h, hi) => <th key={hi}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri}>{r.map((c, ci) => <td key={ci} className={ci > 0 ? 'mono' : ''}>{renderInline(c)}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // Headings
    if (line.startsWith('### ')) {
      blocks.push(<h3 key={`h-${i}`} style={{ margin: '4px 0 6px', fontSize: 14, fontWeight: 700 }}>{renderInline(line.slice(4))}</h3>);
      i += 1;
      continue;
    }

    // Bullet list block
    if (line.startsWith('- ')) {
      const items: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('- ')) {
        items.push(lines[i].trim().slice(2));
        i += 1;
      }
      blocks.push(
        <ul key={`ul-${i}`} style={{ margin: '4px 0 6px', paddingLeft: 18, display: 'grid', gap: 4 }}>
          {items.map((it, idx) => <li key={idx}>{renderInline(it)}</li>)}
        </ul>
      );
      continue;
    }

    blocks.push(<p key={`p-${i}`} style={{ margin: '4px 0' }}>{renderInline(line)}</p>);
    i += 1;
  }

  return <div>{blocks}</div>;
}

export function AIChat() {
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.chatHistory().then(setMessages);
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const send = async (text?: string) => {
    const q = (text ?? input).trim();
    if (!q || sending) return;
    setSending(true);
    setInput('');
    setMessages((prev) => [...prev, { id: Date.now(), role: 'user', content: q, citations: [] }]);
    try {
      const reply = await api.sendChat(q);
      setMessages((prev) => [...prev, reply]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="card chat-window" style={{ padding: 0, overflow: 'hidden' }}>
      <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border)', background: 'var(--bg-surface-alt)' }}>
        <div className="between">
          <div className="row" style={{ gap: 8 }}>
            <Sparkles size={15} className="text-accent" />
            <strong style={{ fontSize: 13.5 }}>Grounded AI Investment Research Assistant</strong>
          </div>
          <span className="badge badge-muted">DB-Grounded + Source Citations</span>
        </div>
        <div className="row" style={{ gap: 6, marginTop: 8 }}>
          {QUICK_PROMPTS.map((qp) => (
            <button key={qp} className="btn btn-sm" style={{ fontSize: 11 }} onClick={() => send(qp)}>
              {qp}
            </button>
          ))}
        </div>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-state">
            <Sparkles size={26} />
            <h3>Ask Anything About Macro, Sectors, Stocks or Your MY STOCKS</h3>
            <p style={{ fontSize: 12.5, maxWidth: 500, margin: '0 auto' }}>
              Every answer reads live platform data (41 sectors, 36 equities, macro indicators, geopolitical events, recommendations, and manual holdings) with explicit timestamps and source citations.
            </p>
          </div>
        )}

        {messages.map((m) => (
          <div key={m.id} className={`chat-bubble ${m.role}`}>
            {m.role === 'assistant' ? <FormattedMarkdown text={m.content} /> : <div>{m.content}</div>}
            {m.citations && m.citations.length > 0 && (
              <div style={{ marginTop: 8, paddingTop: 6, borderTop: '1px solid var(--border)', display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {m.citations.map((c: any, idx: number) => (
                  <span key={idx} className="badge badge-muted" style={{ fontSize: 10 }}>
                    {c.label} · {c.timestamp}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
        <div ref={endRef} />
      </div>

      <form
        className="chat-input-bar"
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <input
          id="chat-input"
          className="input"
          style={{ flex: 1 }}
          placeholder="Ask e.g. 'Compare TCS and INFY' or 'Which sectors benefit from China+1 tariffs?'"
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button id="btn-chat-send" type="submit" className="btn btn-primary" disabled={sending || !input.trim()}>
          <Send size={14} /> {sending ? 'Analysing...' : 'Ask Analyst'}
        </button>
      </form>
    </div>
  );
}
