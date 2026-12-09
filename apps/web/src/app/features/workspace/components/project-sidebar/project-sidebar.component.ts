import { Component, effect, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import {
  CadUnits,
  CteClimateZone,
  DesignRequestPayload,
  LayerMappingPayload,
  LayerRole,
  PlanInspectResponse,
} from '../../../../core/models/plan.models';

// NOTE(learning-es): Panel lateral izquierdo (Pasos 1 y 2): subida drag-and-drop de .dxf,
// confirmación de escala/capas, selección de estancias y formulario de Project Facts.
@Component({
  selector: 'app-project-sidebar',
  standalone: true,
  imports: [FormsModule],
  template: `
    <div class="card">
      <h2>1. Subir plano CAD (.dxf)</h2>
      <div
        class="dropzone"
        [class.drag]="dragOver()"
        (click)="fileInput.click()"
        (dragover)="onDragOver($event)"
        (dragleave)="dragOver.set(false)"
        (drop)="onDrop($event)"
      >
        <strong>Arrastra tu archivo .dxf aquí</strong>
        <p>o haz clic para seleccionar (máx. 25 MB · original intocable)</p>
        <input
          #fileInput
          type="file"
          accept=".dxf"
          hidden
          (change)="onFilePicked($event)"
        />
      </div>
      <div class="row" style="margin-top: 10px;">
        <button
          class="btn full"
          type="button"
          [disabled]="loading()"
          (click)="loadSample.emit()"
        >
          Probar con plano de ejemplo
        </button>
      </div>
      @if (inspect(); as data) {
        <div class="meta-line">
          <strong>{{ data.source_name }}</strong> · {{ data.dxf_version }} ·
          {{ data.total_entities }} entidades · {{ data.room_count }} estancias
          ({{ data.total_area_m2 }} m²)
          @if (data.is_utm_georeferenced) {
            · <span class="utm-tag">UTM</span>
          }
        </div>
      }
    </div>

    @if (inspect(); as data) {
      <div class="card">
        <h2>
          <span>2. Capas, escala y Project Facts</span>
          @if (stale()) {
            <span class="pill warning">Desactualizado</span>
          }
        </h2>

        @if (data.warnings.length > 0) {
          <div class="warnings">
            @for (w of data.warnings; track w) {
              <div class="warn-box">⚠ {{ w }}</div>
            }
          </div>
        }

        <div class="grid-2" style="margin-bottom: 10px;">
          <label class="field">
            Unidades reales
            <select [(ngModel)]="units" (ngModelChange)="notifyChange()">
              <option value="m">Metros (m)</option>
              <option value="cm">Centímetros (cm)</option>
              <option value="mm">Milímetros (mm)</option>
            </select>
          </label>
          <label class="field">
            Zona climática CTE
            <select [(ngModel)]="climateZone" (ngModelChange)="notifyChange()">
              <option value="A">Zona A (sur / Canarias)</option>
              <option value="B">Zona B (litoral med.)</option>
              <option value="C">Zona C (BCN / Valencia)</option>
              <option value="D">Zona D (Madrid / interior)</option>
              <option value="E">Zona E (meseta / montaña)</option>
            </select>
          </label>
        </div>

        <div class="grid-2" style="margin-bottom: 10px;">
          <label class="field">
            Agua inv. ida/ret (°C)
            <div class="row">
              <input type="number" step="0.5" [(ngModel)]="winterSupplyC" (ngModelChange)="notifyChange()" />
              <input type="number" step="0.5" [(ngModel)]="winterReturnC" (ngModelChange)="notifyChange()" />
            </div>
          </label>
          <label class="field">
            Agua ver. ida/ret (°C)
            <div class="row">
              <input type="number" step="0.5" [(ngModel)]="summerSupplyC" (ngModelChange)="notifyChange()" />
              <input type="number" step="0.5" [(ngModel)]="summerReturnC" (ngModelChange)="notifyChange()" />
            </div>
          </label>
        </div>

        <div class="grid-2" style="margin-bottom: 10px;">
          <label class="field">
            Ambiente inv / ver (°C)
            <div class="row">
              <input type="number" step="0.5" [(ngModel)]="winterAmbientC" (ngModelChange)="notifyChange()" />
              <input type="number" step="0.5" [(ngModel)]="summerAmbientC" (ngModelChange)="notifyChange()" />
            </div>
          </label>
          <label class="field">
            HR verano (%)
            <input type="number" min="20" max="90" step="1" [(ngModel)]="summerRhPct" (ngModelChange)="notifyChange()" />
          </label>
        </div>

        <div class="grid-2" style="margin-bottom: 10px;">
          <label class="field">
            Franja conexión (m)
            <input type="number" min="0.15" max="0.30" step="0.01" [(ngModel)]="connectionGapM" (ngModelChange)="notifyChange()" />
          </label>
          <label class="field">
            Margen ventanas (m)
            <input type="number" min="0" max="0.50" step="0.05" [(ngModel)]="windowMarginM" (ngModelChange)="notifyChange()" />
          </label>
        </div>

        <label class="check-row">
          <input type="checkbox" [(ngModel)]="use600ForBathrooms" (ngModelChange)="notifyChange()" />
          Paneles 600×600 aluminio en baños/aseos
        </label>
        <label class="check-row">
          <input type="checkbox" [(ngModel)]="bathroomsHeatingOnly" (ngModelChange)="notifyChange()" />
          Baños/aseos solo calefacción (criterio RKS)
        </label>

        <details style="margin: 10px 0;">
          <summary class="details-summary">
            Confirmar mapeo de capas ({{ data.layers.length }})
          </summary>
          <div class="scroll-box" style="margin-top: 6px;">
            @for (layer of data.layers; track layer.name) {
              <div class="item-row">
                <span class="truncate" [title]="layer.entity_types.join(', ')">
                  {{ layer.name }} <small>({{ layer.entity_count }})</small>
                </span>
                <select
                  class="role-select"
                  [ngModel]="layerRoles[layer.name]"
                  (ngModelChange)="setLayerRole(layer.name, $event)"
                >
                  @for (role of availableRoles; track role) {
                    <option [value]="role">{{ role }}</option>
                  }
                </select>
              </div>
            }
          </div>
        </details>

        <div style="margin: 10px 0 12px;">
          <div class="sub-label">Estancias a climatizar ({{ data.rooms.length }})</div>
          <div class="scroll-box">
            @for (room of data.rooms; track room.id) {
              <label class="item-row clickable">
                <span>
                  <input
                    type="checkbox"
                    [checked]="includedRooms[room.id]"
                    (change)="toggleRoom(room.id, $event)"
                  />
                  {{ room.name }}
                  @if (room.is_bathroom) {
                    <span class="pill bath">Baño</span>
                  }
                </span>
                <span class="muted">{{ room.area_m2.toFixed(2) }} m²</span>
              </label>
            } @empty {
              <div class="empty-msg">
                No se detectaron estancias todavía. Revisa el mapeo de capas y pulsa Calcular.
              </div>
            }
          </div>
        </div>

        <button
          class="btn full"
          [class.primary]="!stale()"
          [class.warn]="stale()"
          type="button"
          [disabled]="loading()"
          (click)="emitDesign()"
        >
          {{
            loading()
              ? 'Calculando...'
              : stale()
                ? 'Parámetros cambiados — Recalcular'
                : 'Calcular techo radiante (RITE / CTE)'
          }}
        </button>
      </div>
    }
  `,
  styles: `
    .dropzone {
      border: 1.5px dashed #334155;
      border-radius: var(--radius);
      padding: 18px 12px;
      text-align: center;
      background: #0b1324;
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s;
      &:hover, &.drag { border-color: var(--accent); background: #10203a; }
      p { margin: 5px 0 0; font-size: 12px; color: var(--muted); }
    }
    .meta-line {
      margin-top: 10px;
      font-size: 12px;
      color: var(--muted);
    }
    .utm-tag { color: var(--accent); font-weight: 600; }
    .warnings { display: flex; flex-direction: column; gap: 6px; margin-bottom: 10px; }
    .warn-box {
      font-size: 11.5px; padding: 7px 9px; border-radius: 7px;
      background: #1c1917; border: 1px solid #854d0e; color: #fde68a;
    }
    .check-row {
      display: flex; align-items: center; gap: 8px;
      font-size: 12.5px; margin: 5px 0; cursor: pointer;
    }
    .details-summary {
      cursor: pointer; font-size: 12.5px; color: var(--accent); font-weight: 600;
    }
    .sub-label { font-size: 12px; color: var(--muted); margin-bottom: 5px; }
    .item-row {
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      padding: 5px 6px; border-bottom: 1px solid #162033; font-size: 12px;
      &:last-child { border-bottom: none; }
      &.clickable { cursor: pointer; }
      small { color: #64748b; }
    }
    .truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .role-select { width: 122px; padding: 3px 5px; font-size: 11.5px; }
    .muted { color: var(--muted); white-space: nowrap; }
    .empty-msg { padding: 8px; font-size: 12px; color: var(--muted); }
  `,
})
export class ProjectSidebarComponent {
  readonly inspect = input<PlanInspectResponse | null>(null);
  readonly loading = input<boolean>(false);
  readonly stale = input<boolean>(false);

  readonly fileSelected = output<File>();
  readonly loadSample = output<void>();
  readonly paramsChanged = output<void>();
  readonly calculateDesign = output<DesignRequestPayload>();

  readonly dragOver = signal(false);
  readonly availableRoles: LayerRole[] = [
    'wall',
    'room_polyline',
    'text',
    'window',
    'door',
    'luminaire',
    'furniture',
    'dimension',
    'xref',
    'other',
  ];

  units: CadUnits = 'm';
  climateZone: CteClimateZone = 'C';
  winterSupplyC = 40;
  winterReturnC = 37;
  winterAmbientC = 22;
  summerSupplyC = 13;
  summerReturnC = 15;
  summerAmbientC = 23;
  summerRhPct = 50;
  connectionGapM = 0.15;
  windowMarginM = 0.2;
  use600ForBathrooms = true;
  bathroomsHeatingOnly = true;

  layerRoles: Record<string, LayerRole> = {};
  includedRooms: Record<string, boolean> = {};

  constructor() {
    effect(() => {
      const data = this.inspect();
      if (!data) return;
      this.units =
        data.effective_units === 'cm' || data.effective_units === 'mm'
          ? data.effective_units
          : 'm';
      this.layerRoles = {};
      for (const layer of data.layers) {
        this.layerRoles[layer.name] = layer.suggested_role;
      }
      this.includedRooms = {};
      for (const room of data.rooms) {
        this.includedRooms[room.id] = room.included_by_default;
      }
    });
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    this.dragOver.set(true);
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    this.dragOver.set(false);
    const file = event.dataTransfer?.files?.[0];
    if (file) this.fileSelected.emit(file);
  }

  onFilePicked(event: Event): void {
    const inputEl = event.target as HTMLInputElement;
    const file = inputEl.files?.[0];
    if (file) this.fileSelected.emit(file);
    inputEl.value = '';
  }

  setLayerRole(layerName: string, role: LayerRole): void {
    this.layerRoles[layerName] = role;
    this.notifyChange();
  }

  toggleRoom(roomId: string, event: Event): void {
    const chk = event.target as HTMLInputElement;
    this.includedRooms[roomId] = chk.checked;
    this.notifyChange();
  }

  notifyChange(): void {
    this.paramsChanged.emit();
  }

  emitDesign(): void {
    const layerMapping: LayerMappingPayload = {
      wall_layers: [],
      room_layers: [],
      text_layers: [],
      window_layers: [],
      luminaire_layers: [],
      furniture_layers: [],
    };
    for (const [name, role] of Object.entries(this.layerRoles)) {
      if (role === 'wall') layerMapping.wall_layers.push(name);
      else if (role === 'room_polyline') layerMapping.room_layers.push(name);
      else if (role === 'text') layerMapping.text_layers.push(name);
      else if (role === 'window') layerMapping.window_layers.push(name);
      else if (role === 'luminaire') layerMapping.luminaire_layers.push(name);
      else if (role === 'furniture') layerMapping.furniture_layers.push(name);
    }

    const excludedRoomIds = Object.entries(this.includedRooms)
      .filter(([, inc]) => !inc)
      .map(([id]) => id);

    this.calculateDesign.emit({
      units_override: this.units,
      layer_mapping: layerMapping,
      project_facts: {
        climate_zone: this.climateZone,
        winter_supply_c: Number(this.winterSupplyC),
        winter_return_c: Number(this.winterReturnC),
        winter_ambient_c: Number(this.winterAmbientC),
        summer_supply_c: Number(this.summerSupplyC),
        summer_return_c: Number(this.summerReturnC),
        summer_ambient_c: Number(this.summerAmbientC),
        summer_rh_pct: Number(this.summerRhPct),
        connection_gap_m: Number(this.connectionGapM),
        window_margin_m: Number(this.windowMarginM),
        use_600_for_bathrooms: this.use600ForBathrooms,
        bathrooms_heating_only: this.bathroomsHeatingOnly,
        excluded_room_ids: excludedRoomIds,
      },
    });
  }
}
