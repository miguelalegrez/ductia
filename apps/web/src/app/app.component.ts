import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { FinOpsUsage, HealthStatus } from './core/models/plan.models';
import { DuctiaApiService } from './core/services/ductia-api.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  template: `
    <header class="masthead">
      <div class="brand">
        <svg class="mark" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="2.5" y="2.5" width="19" height="19" rx="3" fill="none" stroke="currentColor" stroke-width="2" />
          <path d="M7 7.5h10M7 12h10M7 16.5h6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
        </svg>
        <span class="wordmark">Ductia</span>
        <span class="divider" aria-hidden="true"></span>
        <span class="subtitle">Techo radiante CAD bajo RITE y CTE</span>
      </div>

      <div class="telemetry num">
        @if (health(); as h) {
          <span class="meta-item">
            Motor CAD: <strong [class.down]="h.cadWorker !== 'up'">{{ h.cadWorker === 'up' ? 'activo' : 'sin conexión' }}</strong>
          </span>
          <span class="divider" aria-hidden="true"></span>
          <span class="meta-item">
            Asistente Gemini: <strong>{{ h.llmEnabled ? 'conectado' : '0 tokens' }}</strong>
          </span>
        }
        @if (finops(); as f) {
          <span class="divider" aria-hidden="true"></span>
          <span class="meta-item">
            Consumo IA: <strong>{{ f.totalTokens }} tokens</strong> ({{ f.spentEur.toFixed(4) }} € de {{ f.planLimitEur.toFixed(2) }} €)
          </span>
        }
      </div>
    </header>

    <router-outlet />

    <footer class="sheet-footer">
      <p>
        Prediseño determinista basado en ensayos EN 14240 y EN 14037 y normativa española vigente (RITE y CTE).
        La revisión, validación y firma del proyecto corresponden al técnico competente.
      </p>
    </footer>
  `,
  styles: `
    .masthead {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 16px;
      min-height: 56px;
      padding: 0 20px;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      position: sticky;
      top: 0;
      z-index: 30;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .mark {
      width: 24px;
      height: 24px;
      color: var(--accent);
      flex-shrink: 0;
    }
    .wordmark {
      font-size: 1.25rem;
      font-weight: 700;
      letter-spacing: -0.03em;
      color: var(--ink);
    }
    .subtitle {
      font-size: var(--text-sm);
      color: var(--ink-secondary);
      font-weight: 500;
    }
    .divider {
      width: 1px;
      height: 16px;
      background: var(--border);
    }
    .telemetry {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      font-size: var(--text-sm);
      color: var(--ink-secondary);
      strong { color: var(--ink); font-weight: 600; }
      strong.down { color: var(--alert); }
    }
    .sheet-footer {
      border-top: 1px solid var(--border);
      background: var(--surface);
      padding: 14px 20px;
      p {
        margin: 0;
        font-size: var(--text-sm);
        color: var(--ink-muted);
      }
    }
    @media (max-width: 760px) {
      .masthead { padding: 10px 14px; }
      .subtitle, .divider { display: none; }
    }
  `,
})
export class AppComponent implements OnInit {
  private readonly api = inject(DuctiaApiService);

  readonly health = signal<HealthStatus | null>(null);
  readonly finops = signal<FinOpsUsage | null>(null);

  ngOnInit(): void {
    this.api.getHealth().subscribe({
      next: (h) => this.health.set(h),
      error: () => this.health.set(null),
    });
    this.api.getFinOpsUsage().subscribe({
      next: (f) => this.finops.set(f),
      error: () => this.finops.set(null),
    });
  }
}
