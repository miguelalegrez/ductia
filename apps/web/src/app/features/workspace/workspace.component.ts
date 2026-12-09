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
// Mantiene el estado reactivo (plano cargado, diseño calculado, estado "Desactualizado",
// SVG actual y respuestas de Gemini) coordinando los tres componentes modulares.
@Component({
  selector: 'app-workspace',
  standalone: true,
  imports: [ProjectSidebarComponent, CadViewerComponent, ResultsPanelComponent],
  template: `
    <main class="workspace-grid" [class.sidebar-collapsed]="sidebarCollapsed()">
      <section class="sidebar-col">
        @if (error()) {
          <div class="error-box">{{ error() }}</div>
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
      </section>

      <section class="canvas-col">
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
    .workspace-grid {
      max-width: 100%;
      margin: 0 auto;
      padding: 14px 18px 40px;
      display: grid;
      grid-template-columns: 340px 1fr;
      gap: 16px;
      align-items: start;
      transition: grid-template-columns 0.18s ease;

      &.sidebar-collapsed {
        grid-template-columns: 1fr;
        .sidebar-col { display: none; }
      }
    }
    @media (max-width: 1080px) {
      .workspace-grid { grid-template-columns: 1fr; }
    }
    .error-box {
      font-size: 12.5px;
      padding: 10px 12px;
      border-radius: 8px;
      margin-bottom: 12px;
      background: #2b0f14;
      border: 1px solid var(--alert);
      color: #fecaca;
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
      error: (err) => this.handleError(err, 'Error al subir el archivo DXF'),
    });
  }

  onLoadSample(): void {
    this.error.set(null);
    this.loading.set(true);
    this.api.loadSample().subscribe({
      next: (data) => this.handleInspectSuccess(data),
      error: (err) => this.handleError(err, 'Error al cargar el plano de ejemplo'),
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
