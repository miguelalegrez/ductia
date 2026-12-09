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

// NOTE(learning-es): Lámina técnica vectorial interactiva con estética de espacio papel CAD.
// Control segmentado conectado para capas (sin muros de botones sueltos), zoom suave centrado
// en cursor para touchpad macOS y modo pantalla completa con Esc.
@Component({
  selector: 'app-cad-viewer',
  standalone: true,
  template: `
    <div class="viewer-shell" [class.expanded]="expanded()">
      <div class="toolstrip">
        <div class="tool-left">
          <button
            class="btn"
            type="button"
            (click)="toggleSidebar.emit()"
          >
            {{ sidebarCollapsed() ? 'Mostrar panel' : 'Ocultar panel' }}
          </button>

          <div class="segmented" role="group" aria-label="Visibilidad de capas">
            @for (layer of layers(); track layer.key) {
              <button
                class="seg-item"
                [class.active]="layer.active"
                type="button"
                [attr.aria-pressed]="layer.active"
                (click)="toggleLayer(layer.key)"
              >
                {{ layer.label }}
              </button>
            }
          </div>
        </div>

        <div class="tool-right">
          <div class="segmented num" role="group" aria-label="Controles de zoom">
            <button class="seg-item" type="button" (click)="zoomCenter(0.8)" aria-label="Alejar">−</button>
            <button class="seg-item" type="button" (click)="resetZoom()">{{ zoomPct() }} %</button>
            <button class="seg-item" type="button" (click)="zoomCenter(1.25)" aria-label="Acercar">+</button>
          </div>
          <button class="btn" type="button" (click)="toggleExpanded()">
            {{ expanded() ? 'Salir' : 'Pantalla completa' }}
          </button>
          @if (exportUrl()) {
            <a class="btn primary" [href]="exportUrl()" download>Descargar DXF</a>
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
            <div class="empty-copy">
              <h1>Plano de trabajo CAD</h1>
              <p>
                Sube un archivo DXF desde el panel izquierdo o carga el plano de ejemplo para
                inspeccionar estancias, dimensionar paneles radiantes y exportar capas limpias.
              </p>
            </div>
          </div>
        }
      </div>

      <div class="legend num">
        <span><i class="swatch" style="background:#2563EB"></i> Panel 2000×1200 (2,40 m²)</span>
        <span><i class="swatch" style="background:#0D9488"></i> Panel 1000×1200 (1,20 m²)</span>
        <span><i class="swatch" style="background:#D97706"></i> Panel 500×1200 (0,60 m²)</span>
        <span><i class="swatch" style="background:#7C3AED"></i> Baño 600×600 (0,36 m²)</span>
        <span><i class="swatch line" style="background:#B45309"></i> Franja de conexión (150 a 300 mm)</span>
        <span><i class="swatch dot" style="background:#C026D3"></i> Marca de revisión</span>
      </div>
    </div>
  `,
  styles: `
    .viewer-shell {
      display: flex;
      flex-direction: column;
      background: var(--surface);
      border-bottom: 1px solid var(--border);

      &.expanded {
        position: fixed;
        inset: 0;
        z-index: 60;
        border: none;
        .viewport {
          flex: 1;
          height: auto;
          min-height: 0;
        }
      }
    }
    .toolstrip {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 16px;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
    }
    .tool-left,
    .tool-right {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }
    .segmented {
      display: inline-flex;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius);
      overflow: hidden;
      background: var(--surface-subtle);
    }
    .seg-item {
      height: 34px;
      padding: 0 10px;
      border: none;
      border-right: 1px solid var(--border);
      background: transparent;
      color: var(--ink-secondary);
      font-family: var(--font-sans);
      font-size: var(--text-sm);
      font-weight: 500;
      cursor: pointer;
      transition: background-color 150ms var(--ease-out), color 150ms var(--ease-out);

      &:last-child { border-right: none; }
      &:hover { color: var(--ink); background: #edf1f7; }
      &.active {
        background: var(--surface);
        color: var(--accent);
        font-weight: 600;
      }
    }
    .viewport {
      height: calc(100vh - 196px);
      min-height: 580px;
      background: var(--surface-canvas);
      overflow: hidden;
      position: relative;
      cursor: grab;
      user-select: none;
      &:active { cursor: grabbing; }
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
      padding: 24px;
      background-image:
        linear-gradient(to right, #e8edf3 1px, transparent 1px),
        linear-gradient(to bottom, #e8edf3 1px, transparent 1px);
      background-size: 36px 36px;
    }
    .empty-copy {
      max-width: 44ch;
      text-align: center;
      background: rgba(255, 255, 255, 0.92);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 28px 32px;
      h1 {
        margin: 0 0 8px;
        font-size: 1.5rem;
        font-weight: 700;
        letter-spacing: -0.025em;
        color: var(--ink);
      }
      p {
        margin: 0;
        font-size: var(--text-body);
        color: var(--ink-secondary);
      }
    }
    .legend {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      padding: 10px 16px;
      border-top: 1px solid var(--border);
      background: var(--surface-subtle);
      font-size: var(--text-sm);
      color: var(--ink-secondary);
      span { display: inline-flex; align-items: center; gap: 7px; }
    }
    .swatch {
      width: 11px;
      height: 11px;
      border-radius: 2px;
      display: inline-block;
      &.line { height: 2.5px; width: 14px; border-radius: 0; }
      &.dot { border-radius: 999px; }
    }
    @media (max-width: 760px) {
      .viewport { height: 54vh; min-height: 320px; }
      .segmented {
        flex-wrap: nowrap;
        overflow-x: auto;
        max-width: 100%;
      }
      .seg-item { white-space: nowrap; flex-shrink: 0; }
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
    { key: 'arch', label: 'Muros', active: true },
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
