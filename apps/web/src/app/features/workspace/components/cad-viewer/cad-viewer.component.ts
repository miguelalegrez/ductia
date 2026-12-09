import {
  Component,
  ElementRef,
  HostListener,
  ViewChild,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';

interface LayerToggle {
  key: string;
  label: string;
  active: boolean;
}

// NOTE(learning-es): Componente visor CAD vectorial (SVG) en Angular 19 Standalone + Signals.
// Implementa zoom suave para touchpad macOS centrado en el cursor, paneo con arrastre,
// encendido/apagado de capas SVG en vivo y modo pantalla completa (tecla Esc para salir).
@Component({
  selector: 'app-cad-viewer',
  standalone: true,
  template: `
    <div class="card viewer-card" [class.expanded]="expanded()">
      <div class="viewer-toolbar">
        <div class="layer-toggles">
          <button
            class="toggle-btn"
            [class.active]="sidebarCollapsed()"
            type="button"
            title="Mostrar/ocultar panel izquierdo"
            (click)="toggleSidebar.emit()"
          >
            ◧ Panel
          </button>
          @for (layer of layers(); track layer.key) {
            <button
              class="toggle-btn"
              [class.active]="layer.active"
              type="button"
              (click)="toggleLayer(layer.key)"
            >
              {{ layer.label }}
            </button>
          }
        </div>
        <div class="row">
          <button class="btn" type="button" (click)="zoomCenter(0.8)">−</button>
          <button class="btn" type="button" (click)="resetZoom()">{{ zoomPct() }} %</button>
          <button class="btn" type="button" (click)="zoomCenter(1.25)">+</button>
          <button class="btn" type="button" (click)="toggleExpanded()">
            {{ expanded() ? '✕ Salir' : '⛶ Ampliar' }}
          </button>
          @if (exportUrl()) {
            <a class="btn primary" [href]="exportUrl()" download>Descargar DXF (DUCTIA_*)</a>
          }
        </div>
      </div>

      <div
        #viewport
        class="viewport"
        (wheel)="onWheel($event)"
        (dblclick)="onDoubleClick($event)"
        (mousedown)="onMouseDown($event)"
      >
        @if (safeSvg()) {
          <div
            #stage
            class="svg-stage"
            [style.transform]="transformCss()"
            [innerHTML]="safeSvg()"
          ></div>
        } @else {
          <div class="empty-stage">
            Sube un plano <code>.dxf</code> o pulsa «Probar con plano de ejemplo» para empezar.
          </div>
        }
      </div>

      <div class="legend">
        <span><i class="swatch" style="background:#38bdf8"></i> 2000×1200 (2,40 m²)</span>
        <span><i class="swatch" style="background:#22c55e"></i> 1000×1200 (1,20 m²)</span>
        <span><i class="swatch" style="background:#f59e0b"></i> 500×1200 (0,60 m²)</span>
        <span><i class="swatch" style="background:#a855f7"></i> 600×600 baños (0,36 m²)</span>
        <span><i class="swatch line" style="background:#facc15"></i> Franja conexión (150–300 mm)</span>
        <span><i class="swatch dot" style="background:#e879f9"></i> DUCTIA_REVISION</span>
      </div>
    </div>
  `,
  styles: `
    .viewer-toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 10px;
    }
    .layer-toggles {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
    .toggle-btn {
      font-size: 11.5px;
      padding: 4px 9px;
      border-radius: 6px;
      cursor: pointer;
      border: 1px solid var(--border);
      background: #0b1324;
      color: var(--muted);
      &.active {
        border-color: var(--accent);
        color: var(--text);
        background: #132a45;
      }
    }
    .viewport {
      height: calc(100vh - 210px);
      min-height: 620px;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: #0b1120;
      overflow: hidden;
      position: relative;
      cursor: grab;
      user-select: none;
      &:active { cursor: grabbing; }
    }
    .viewer-card.expanded {
      position: fixed;
      inset: 12px;
      z-index: 60;
      margin: 0;
      display: flex;
      flex-direction: column;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.78);
      .viewport {
        flex: 1;
        height: auto;
        min-height: 0;
      }
    }
    .svg-stage {
      width: 100%;
      height: 100%;
      transform-origin: 0 0;
    }
    .empty-stage {
      width: 100%;
      height: 100%;
      display: grid;
      place-items: center;
      color: #64748b;
      font-size: 14px;
    }
    .legend {
      display: flex;
      gap: 14px;
      flex-wrap: wrap;
      margin-top: 10px;
      font-size: 12px;
      color: var(--muted);
      span { display: inline-flex; align-items: center; gap: 6px; }
    }
    .swatch {
      width: 12px; height: 12px; border-radius: 3px; display: inline-block;
      &.line { height: 3px; border-radius: 0; }
      &.dot { border-radius: 999px; }
    }
  `,
})
export class CadViewerComponent {
  private readonly sanitizer = inject(DomSanitizer);

  readonly svgMarkup = input<string | null>(null);
  readonly exportUrl = input<string | null>(null);
  readonly sidebarCollapsed = input<boolean>(false);
  readonly toggleSidebar = output<void>();

  @ViewChild('viewport') private viewportRef?: ElementRef<HTMLDivElement>;
  @ViewChild('stage') private stageRef?: ElementRef<HTMLDivElement>;

  readonly expanded = signal(false);
  readonly scale = signal(1);
  readonly tx = signal(0);
  readonly ty = signal(0);

  readonly layers = signal<LayerToggle[]>([
    { key: 'arch', label: 'Arquitectura', active: true },
    { key: 'rooms', label: 'Estancias', active: true },
    { key: 'panels', label: 'Paneles', active: true },
    { key: 'connections', label: 'Conexiones', active: true },
    { key: 'circuits', label: 'Vías', active: true },
    { key: 'labels', label: 'Etiquetas', active: true },
    { key: 'revision', label: 'Revisión', active: true },
  ]);

  readonly safeSvg = computed<SafeHtml | null>(() => {
    const raw = this.svgMarkup();
    return raw ? this.sanitizer.bypassSecurityTrustHtml(raw) : null;
  });

  readonly transformCss = computed(
    () => `translate(${this.tx()}px, ${this.ty()}px) scale(${this.scale()})`
  );

  readonly zoomPct = computed(() => Math.round(this.scale() * 100));

  private dragging = false;
  private dragStartX = 0;
  private dragStartY = 0;

  constructor() {
    effect(() => {
      // Reset zoom and reapply layer visibility whenever a new SVG arrives
      this.svgMarkup();
      this.resetZoom();
      queueMicrotask(() => this.applyLayerVisibility());
    });
  }

  toggleLayer(key: string): void {
    this.layers.update((list) =>
      list.map((item) => (item.key === key ? { ...item, active: !item.active } : item))
    );
    this.applyLayerVisibility();
  }

  toggleExpanded(): void {
    this.expanded.update((v) => !v);
  }

  resetZoom(): void {
    this.scale.set(1);
    this.tx.set(0);
    this.ty.set(0);
  }

  zoomCenter(factor: number): void {
    const el = this.viewportRef?.nativeElement;
    if (!el) return;
    const r = el.getBoundingClientRect();
    this.zoomAt(r.left + r.width / 2, r.top + r.height / 2, factor);
  }

  onWheel(event: WheelEvent): void {
    event.preventDefault();
    let dy = event.deltaY;
    if (event.deltaMode === 1) dy *= 16;
    else if (event.deltaMode === 2) dy *= 120;
    const clamped = Math.max(-45, Math.min(45, dy));
    const sensitivity = event.ctrlKey ? 0.01 : 0.0028;
    this.zoomAt(event.clientX, event.clientY, Math.exp(-clamped * sensitivity));
  }

  onDoubleClick(event: MouseEvent): void {
    this.zoomAt(event.clientX, event.clientY, 1.6);
  }

  onMouseDown(event: MouseEvent): void {
    this.dragging = true;
    this.dragStartX = event.clientX - this.tx();
    this.dragStartY = event.clientY - this.ty();
  }

  @HostListener('window:mouseup')
  onMouseUp(): void {
    this.dragging = false;
  }

  @HostListener('window:mousemove', ['$event'])
  onMouseMove(event: MouseEvent): void {
    if (!this.dragging) return;
    this.tx.set(event.clientX - this.dragStartX);
    this.ty.set(event.clientY - this.dragStartY);
  }

  @HostListener('window:keydown.escape')
  onEscape(): void {
    if (this.expanded()) {
      this.expanded.set(false);
    }
  }

  private zoomAt(clientX: number, clientY: number, factor: number): void {
    const el = this.viewportRef?.nativeElement;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const mx = clientX - rect.left;
    const my = clientY - rect.top;
    const prev = this.scale();
    const next = Math.max(0.5, Math.min(25, prev * factor));
    if (next === prev) return;
    const ratio = next / prev;
    this.tx.set(mx - (mx - this.tx()) * ratio);
    this.ty.set(my - (my - this.ty()) * ratio);
    this.scale.set(next);
  }

  private applyLayerVisibility(): void {
    const stage = this.stageRef?.nativeElement;
    if (!stage) return;
    for (const layer of this.layers()) {
      stage.querySelectorAll<SVGGElement>(`g[data-layer="${layer.key}"]`).forEach((g) => {
        g.style.display = layer.active ? '' : 'none';
      });
    }
  }
}
