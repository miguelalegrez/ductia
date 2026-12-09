import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { FinOpsUsage, HealthStatus } from './core/models/plan.models';
import { DuctiaApiService } from './core/services/ductia-api.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  template: `
    <header class="topbar">
      <div class="brand">
        <div class="logo">D</div>
        <div>
          <h1>Ductia <span class="ver">Angular 19</span></h1>
          <small>Prediseño CAD de techo radiante · Spring Boot 3.5 + Spring AI (Gemini) + Worker CAD</small>
        </div>
      </div>

      <div class="badges">
        @if (health(); as h) {
          <span class="badge" [class.ok]="h.cadWorker === 'up'" [class.warn]="h.cadWorker !== 'up'">
            API: {{ h.status }} · CAD Worker: {{ h.cadWorker }}
          </span>
          <span class="badge accent">
            Gemini: {{ h.llmEnabled ? 'activo' : 'modo 0-tokens' }}
          </span>
        }
        @if (finops(); as f) {
          <span class="badge ok">
            FinOps: {{ f.totalTokens }} tokens · {{ f.spentEur.toFixed(4) }} € / {{ f.planLimitEur.toFixed(2) }} € plano
          </span>
        }
      </div>
    </header>

    <router-outlet />

    <footer class="disclaimer">
      <strong>Aviso técnico:</strong> Ductia genera un prediseño determinista basado en curvas de ensayo EN 14240/14037
      y normativa española vigente (RITE / CTE). El técnico competente debe revisar, validar y firmar el proyecto final.
    </footer>
  `,
  styles: `
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
      padding: 12px 20px;
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      position: sticky;
      top: 0;
      z-index: 20;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .logo {
      width: 34px; height: 34px; border-radius: 8px;
      background: linear-gradient(135deg, #0284c7, #38bdf8);
      display: grid; place-items: center; font-weight: 800; color: #04111d;
    }
    .brand h1 { margin: 0; font-size: 18px; letter-spacing: 0.3px; }
    .brand .ver { font-weight: 400; color: var(--accent); font-size: 14px; }
    .brand small { color: var(--muted); font-size: 11.5px; display: block; }
    .badges { display: flex; gap: 8px; flex-wrap: wrap; }
    .badge {
      font-size: 11px; font-weight: 600; padding: 4px 10px; border-radius: 999px;
      background: var(--panel-2); border: 1px solid var(--border); color: var(--muted);
      &.accent { color: var(--accent); border-color: #1e4b6e; }
      &.ok { color: #86efac; border-color: #166534; }
      &.warn { color: #fde68a; border-color: #854d0e; }
    }
    .disclaimer {
      max-width: 100%;
      padding: 0 20px 28px;
      font-size: 12px;
      color: var(--muted);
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
