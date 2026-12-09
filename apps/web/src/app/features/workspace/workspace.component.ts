import { Component, computed, inject, signal } from '@angular/core';
import {
  AssistantAnswer,
  DesignRequestPayload,
  PlanInspectResponse,
  RadiantDesignResponse,
} from '../../core/models/plan.models';
import { DuctiaApiService } from '../../core/services/ductia-api.service';
import { CadViewerComponent } from './components/cad-viewer/cad-viewer.component';
import { ProjectSidebarComponent } from './components/project-sidebar/project-sidebar.component';
import { ResultsPanelComponent } from './components/results-panel/results-panel.component';

// NOTE(learning-es): Orquestador del espacio de trabajo CAD con Angular Signals.
// Layout de mesa de dibujo (inspector acoplado a la izquierda + lámina SVG a sangre a la derecha).
@Component({
  selector: 'app-workspace',
  standalone: true,
  imports: [ProjectSidebarComponent, CadViewerComponent, ResultsPanelComponent],
  template: `
    <main class="workbench" [class.sidebar-collapsed]="sidebarCollapsed()">
      <aside class="inspector">
        @if (error()) {
          <div class="error-banner" role="alert">{{ error() }}</div>
        }
        <app-project-sidebar
          [inspect]="inspect()"
          [loading]="loading()"
          [stale]="stale()"
          (fileSelected)="onUpload($event)"
          (loadSample)="onLoadSample()"
          (paramsChanged)="onParamsChanged()"
          (calculateDesign)="onCalculate($event)"
        />
      </aside>

      <section class="studio-stage">
        <app-cad-viewer
          [svgMarkup]="svgMarkup()"
          [exportUrl]="exportUrl()"
          [sidebarCollapsed]="sidebarCollapsed()"
          (toggleSidebar)="sidebarCollapsed.set(!sidebarCollapsed())"
        />

        <app-results-panel
          [design]="design()"
          [assistantAnswer]="assistantAnswer()"
          [asking]="asking()"
          (askQuestion)="onAskQuestion($event)"
        />
      </section>
    </main>
  `,
  styles: `
    .workbench {
      display: grid;
      grid-template-columns: 340px 1fr;
      min-height: calc(100vh - 108px);
      background: var(--bg-page);

      &.sidebar-collapsed {
        grid-template-columns: 1fr;
        .inspector { display: none; }
      }
    }
    .inspector {
      background: var(--surface);
      border-right: 1px solid var(--border);
      padding: 18px;
      overflow-y: auto;
    }
    .studio-stage {
      min-width: 0;
      display: flex;
      flex-direction: column;
    }
    .error-banner {
      font-size: var(--text-sm);
      padding: 10px 12px;
      margin-bottom: 14px;
      border-radius: var(--radius);
      background: var(--alert-bg);
      border: 1px solid #fecaca;
      color: var(--alert);
    }
    @media (max-width: 980px) {
      .workbench {
        grid-template-columns: 1fr;
      }
      .inspector {
        border-right: none;
        border-bottom: 1px solid var(--border);
      }
    }
  `,
})
export class WorkspaceComponent {
  private readonly api = inject(DuctiaApiService);

  readonly inspect = signal<PlanInspectResponse | null>(null);
  readonly design = signal<RadiantDesignResponse | null>(null);
  readonly svgMarkup = signal<string | null>(null);
  readonly assistantAnswer = signal<AssistantAnswer | null>(null);

  readonly loading = signal(false);
  readonly asking = signal(false);
  readonly stale = signal(false);
  readonly sidebarCollapsed = signal(false);
  readonly error = signal<string | null>(null);

  readonly exportUrl = computed(() => {
    const d = this.design();
    return d ? this.api.exportDxfUrl(d.plan_id) : null;
  });

  onUpload(file: File): void {
    this.error.set(null);
    this.loading.set(true);
    this.api.uploadDxf(file).subscribe({
      next: (data) => this.handleInspectSuccess(data),
      error: (err) => this.handleError(err, 'No se pudo leer el archivo DXF'),
    });
  }

  onLoadSample(): void {
    this.error.set(null);
    this.loading.set(true);
    this.api.loadSample().subscribe({
      next: (data) => this.handleInspectSuccess(data),
      error: (err) => this.handleError(err, 'No se pudo cargar el plano de ejemplo'),
    });
  }

  onParamsChanged(): void {
    if (this.design()) {
      this.stale.set(true);
    }
  }

  onCalculate(payload: DesignRequestPayload): void {
    const current = this.inspect();
    if (!current) return;
    this.error.set(null);
    this.loading.set(true);
    this.api.runRadiantDesign(current.plan_id, payload).subscribe({
      next: (res) => {
        this.design.set(res);
        this.stale.set(false);
        this.loading.set(false);
        this.refreshSvg(res.plan_id);
      },
      error: (err) => this.handleError(err, 'Error al calcular el techo radiante'),
    });
  }

  onAskQuestion(question: string): void {
    const current = this.inspect();
    if (!current) return;
    this.asking.set(true);
    this.api.askPlan(current.plan_id, question).subscribe({
      next: (ans) => {
        this.assistantAnswer.set(ans);
        this.asking.set(false);
      },
      error: (err) => {
        this.asking.set(false);
        this.error.set(err?.error?.detail ?? 'Error consultando al asistente Gemini');
      },
    });
  }

  private handleInspectSuccess(data: PlanInspectResponse): void {
    this.inspect.set(data);
    this.design.set(null);
    this.assistantAnswer.set(null);
    this.stale.set(false);
    this.loading.set(false);
    this.refreshSvg(data.plan_id);
  }

  private refreshSvg(planId: string): void {
    this.api.fetchPreviewSvg(planId).subscribe({
      next: (markup) => this.svgMarkup.set(markup),
      error: () => this.svgMarkup.set(null),
    });
  }

  private handleError(err: { error?: { detail?: string } }, fallback: string): void {
    this.loading.set(false);
    this.error.set(err?.error?.detail || fallback);
  }
}
