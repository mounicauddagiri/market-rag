import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface Source {
  id: number;
  ticker: string;
  company: string;
  form_type: string;
  fiscal_year: number;
  section: string | null;
  score: number;
  source_url: string;
  snippet: string;
}

export interface AskResponse {
  answer: string;
  sources: Source[];
}

@Injectable({ providedIn: 'root' })
export class AskService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = 'http://localhost:8000';

  ask(question: string, ticker: string | null): Observable<AskResponse> {
    return this.http.post<AskResponse>(`${this.apiUrl}/ask`, { question, ticker });
  }
}
