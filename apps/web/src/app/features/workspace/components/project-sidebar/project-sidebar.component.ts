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

// NOTE(learning-es): Inspector lateral acoplado sin tarjetas anidadas: agrupa secciones con
// separadores de 1px y tipografía limpia en formato oración (sentence case).
@Component({
  selector: 'app-project-sidebar',
  standalone: true,
  imports: [FormsModule],
  template: `
    <section class="panel-block">
      <h2>Plano fuente</h2>
      <div
        class="dropzone"
        [class.drag]="dragOver()"
        (click)="fileInput.click()"
        (dragover)="onDragOver($event)"
        (dragleave)="dragOver.set(false)"
        (drop)="onDrop($event)"
      >
        <strong>Arrastra un archivo DXF</strong>
        <p>o haz clic para seleccionarlo (máximo 25 MB)</p>
        <input
          #fileInput
          type="file"
          accept=".dxf"
          hidden
          (change)="onFilePicked($event)"
        />
      </div>

      <button
        class="link-action"
        type="button"
        [disabled]="loading()"
        (click)="loadSample.emit()"
      >
        Cargar plano de ejemplo
      </button>

      @if (inspect(); as data) {
        <dl class="file-summary num">
          <div>
            <dt>Archivo</dt>
            <dd [title]="data.source_name">{{ data.source_name }}</dd>
          </div>
          <div>
            <dt>Lectura</dt>
            <dd>{{ data.room_count }} estancias ({{ data.total_area_m2 }} m²)</dd>
          </div>
          <div>
            <dt>Formato</dt>
            <dd>{{ data.dxf_version }} ({{ data.total_entities }} entidades{{ data.is_utm_georeferenced ? ', UTM' : '' }})</dd>
          </div>
        </dl>
      }
    </section>

    @if (inspect(); as data) {
      <section class="panel-block">
        <div class="section-head">
          <h2>Datos del proyecto</h2>
          @if (stale()) {
            <span class="stale-note">Cambios sin recalcular</span>
          }
        </div>

        @if (data.warnings.length > 0) {
          <ul class="notice-list">
            @for (w of data.warnings; track w) {
              <li>{{ w }}</li>
            }
          </ul>
        }

        <div class="grid-2 field-group">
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
              <option value="A">Zona A (sur y Canarias)</option>
              <option value="B">Zona B (litoral)</option>
              <option value="C">Zona C (Barcelona, Valencia)</option>
              <option value="D">Zona D (Madrid, interior)</option>
              <option value="E">Zona E (meseta norte)</option>
            </select>
          </label>
        </div>

        <div class="grid-2 field-group">
          <label class="field">
            Agua invierno (°C)
            <div class="row">
              <input type="number" step="0.5" [(ngModel)]="winterSupplyC" (ngModelChange)="notifyChange()" />
              <input type="number" step="0.5" [(ngModel)]="winterReturnC" (ngModelChange)="notifyChange()" />
            </div>
          </label>
          <label class="field">
            Agua verano (°C)
            <div class="row">
              <input type="number" step="0.5" [(ngModel)]="summerSupplyC" (ngModelChange)="notifyChange()" />
              <input type="number" step="0.5" [(ngModel)]="summerReturnC" (ngModelChange)="notifyChange()" />
            </div>
          </label>
        </div>

        <div class="grid-2 field-group">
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

        <div class="grid-2 field-group">
          <label class="field">
            Franja conexión (m)
            <input type="number" min="0.15" max="0.30" step="0.01" [(ngModel)]="connectionGapM" (ngModelChange)="notifyChange()" />
          </label>
          <label class="field">
            Margen ventanas (m)
            <input type="number" min="0" max="0.50" step="0.05" [(ngModel)]="windowMarginM" (ngModelChange)="notifyChange()" />
          </label>
        </div>

        <div class="checks">
          <label class="check-row">
            <input type="checkbox" [(ngModel)]="use600ForBathrooms" (ngModelChange)="notifyChange()" />
            Panel 600×600 de aluminio en baños
          </label>
          <label class="check-row">
            <input type="checkbox" [(ngModel)]="bathroomsHeatingOnly" (ngModelChange)="notifyChange()" />
            Baños y aseos solo en calefacción
          </label>
        </div>
      </section>

      <section class="panel-block">
        <details>
          <summary class="accordion-head">
            Relación de capas ({{ data.layers.length }})
          </summary>
          <div class="list-box">
            @for (layer of data.layers; track layer.name) {
              <div class="list-row">
                <span class="truncate" [title]="layer.entity_types.join(', ')">
                  {{ layer.name }} <span class="count num">({{ layer.entity_count }})</span>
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
      </section>

      <section class="panel-block">
        <h2>Estancias a climatizar ({{ data.rooms.length }})</h2>
        <div class="list-box">
          @for (room of data.rooms; track room.id) {
            <label class="list-row clickable">
              <span class="room-label">
                <input
                  type="checkbox"
                  [checked]="includedRooms[room.id]"
                  (change)="toggleRoom(room.id, $event)"
                />
                <span>{{ room.name }}</span>
                @if (room.is_bathroom) {
                  <span class="kind-note">baño</span>
                }
              </span>
              <span class="num muted">{{ room.area_m2.toFixed(2) }} m²</span>
            </label>
          } @empty {
            <p class="empty-note">Sin estancias detectadas. Revisa la relación de capas y recalcula.</p>
          }
        </div>

        <button
          class="btn full"
          style="margin-top: 14px;"
          [class.primary]="!stale()"
          [class.stale]="stale()"
          type="button"
          [disabled]="loading()"
          (click)="emitDesign()"
        >
          {{
            loading()
              ? 'Calculando distribución...'
              : stale()
                ? 'Recalcular techo radiante'
                : 'Calcular techo radiante'
          }}
        </button>
      </section>
    }
  `,
  styles: `
    .panel-block {
      padding: 16px 0;
      border-bottom: 1px solid var(--border);
      &:first-child { padding-top: 0; }
      &:last-child { border-bottom: none; padding-bottom: 0; }
    }
    h2 {
      margin: 0 0 12px;
      font-size: var(--text-heading);
      font-weight: 600;
      letter-spacing: -0.015em;
      color: var(--ink);
    }
    .section-head {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
      h2 { margin: 0; }
    }
    .stale-note {
      font-size: var(--text-sm);
      font-weight: 600;
      color: var(--warn);
    }
    .dropzone {
      border: 1.5px dashed var(--border-strong);
      border-radius: var(--radius);
      padding: 16px 12px;
      text-align: center;
      background: var(--surface-subtle);
      cursor: pointer;
      transition: border-color 160ms var(--ease-out), background-color 160ms var(--ease-out);

      &:hover, &.drag {
        border-color: var(--accent);
        background: var(--accent-soft);
      }
      strong { display: block; font-size: var(--text-body); color: var(--ink); }
      p { margin: 4px 0 0; font-size: var(--text-sm); color: var(--ink-secondary); }
    }
    .link-action {
      margin-top: 10px;
      padding: 0;
      border: none;
      background: none;
      color: var(--accent);
      font-family: var(--font-sans);
      font-size: var(--text-sm);
      font-weight: 600;
      cursor: pointer;
      &:hover:not(:disabled) { text-decoration: underline; }
      &:disabled { opacity: 0.45; cursor: not-allowed; }
    }
    .file-summary {
      margin: 12px 0 0;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: var(--text-sm);
      div { display: flex; justify-content: space-between; gap: 10px; }
      dt { color: var(--ink-muted); }
      dd { margin: 0; color: var(--ink); font-weight: 500; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    }
    .notice-list {
      margin: 0 0 12px;
      padding: 10px 12px 10px 26px;
      background: var(--warn-bg);
      border-left: 3px solid var(--warn);
      border-radius: 4px;
      font-size: var(--text-sm);
      color: #78350f;
      li + li { margin-top: 4px; }
    }
    .field-group { margin-bottom: 10px; }
    .checks { margin-top: 6px; display: flex; flex-direction: column; gap: 6px; }
    .check-row {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: var(--text-sm);
      color: var(--ink);
      cursor: pointer;
    }
    .accordion-head {
      cursor: pointer;
      font-size: var(--text-body);
      font-weight: 600;
      color: var(--ink);
      user-select: none;
    }
    .list-box {
      margin-top: 8px;
      max-height: 200px;
      overflow-y: auto;
      border: 1px solid var(--border);
      border-radius: var(--radius);
      background: var(--surface-subtle);
    }
    .list-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 7px 10px;
      border-bottom: 1px solid var(--border);
      font-size: var(--text-sm);
      &:last-child { border-bottom: none; }
      &.clickable { cursor: pointer; }
    }
    .room-label {
      display: flex;
      align-items: center;
      gap: 7px;
      min-width: 0;
    }
    .kind-note {
      color: var(--ink-muted);
      font-style: italic;
    }
    .truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .count, .muted { color: var(--ink-muted); }
    .role-select { width: 122px; height: 28px; padding: 0 6px; }
    .empty-note { margin: 0; padding: 10px; font-size: var(--text-sm); color: var(--ink-muted); }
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
