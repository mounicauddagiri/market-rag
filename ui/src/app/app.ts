import { Component, inject, signal } from '@angular/core';
import { AskService, Source } from './ask.service';

type Segment = { text: string } | { cite: number };

interface Message {
  question: string;
  ticker: string | null;
  segments: Segment[];
  sources: Source[];
  error?: string;
  pending: boolean;
}

const EXAMPLES = [
  "What were Apple's diluted earnings per share in fiscal 2026?",
  "What was JPMorgan's net interest income in 2025?",
  "What was Goldman Sachs's book value per common share as of September 2026?",
];

@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  private readonly api = inject(AskService);

  protected readonly examples = EXAMPLES;
  protected readonly tickers = ['AAPL', 'JPM', 'GS'];
  protected readonly question = signal('');
  protected readonly ticker = signal<string | null>(null);
  protected readonly messages = signal<Message[]>([]);
  protected readonly busy = signal(false);
  protected readonly active = signal<string | null>(null);

  protected send(text = this.question()): void {
    const q = text.trim();
    if (q.length < 3 || this.busy()) return;
    const ticker = this.ticker();
    const index = this.messages().length;
    this.messages.update((m) => [...m, { question: q, ticker, segments: [], sources: [], pending: true }]);
    this.question.set('');
    this.busy.set(true);

    this.api.ask(q, ticker).subscribe({
      next: (res) => this.patch(index, { segments: toSegments(res.answer, res.sources.length), sources: res.sources, pending: false }),
      error: () => this.patch(index, { error: 'Could not reach the API. Is uvicorn running on port 8000?', pending: false }),
      complete: () => this.busy.set(false),
    });
  }

  protected onKey(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.send();
    }
  }

  protected showSource(msg: number, n: number): void {
    const id = `src-${msg}-${n}`;
    this.active.set(id);
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  protected isCite(s: Segment): s is { cite: number } {
    return 'cite' in s;
  }

  private patch(index: number, change: Partial<Message>): void {
    this.messages.update((list) => list.map((m, i) => (i === index ? { ...m, ...change } : m)));
    if (change.error) this.busy.set(false);
  }
}

/** Split "text [1] more [2][3]" into text and citation pieces. */
function toSegments(answer: string, nSources: number): Segment[] {
  const out: Segment[] = [];
  for (const part of answer.split(/(\[\d+\])/)) {
    const m = part.match(/^\[(\d+)\]$/);
    if (m && +m[1] >= 1 && +m[1] <= nSources) out.push({ cite: +m[1] });
    else if (part) out.push({ text: part });
  }
  return out;
}
