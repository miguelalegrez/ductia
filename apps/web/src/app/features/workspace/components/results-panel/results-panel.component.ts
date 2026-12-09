import { Component, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import {
  AssistantAnswer,
  EquipmentSizingResult,
  EquipmentSpec,
  RadiantDesignResponse,
} from '../../../../core/models/plan.models';

type ResultTab = 'rooms' | 'circuits' | 'equipment' | 'normative' | 'assistant' | 'autocad';

// NOTE(learning-es): Hoja técnica inferior de resultados sin tarjetas anidadas:
// franja tipográfica de balance energético + pestañas limpias de tabla y normativa RITE.
@Component({
  selector: 'app-results-panel',
  standalone: true,
  imports: [FormsModule],
  template: `
    @if (design(); as data) {
      <section class="results-sheet">
        <dl class="summary-strip num">
          <div class="metric">
            <dt>Superficie climatizada</dt>
            <dd>{{ data.summary.total_conditioned_area_m2 }} m²</dd>
            <span class="sub">{{ includedRoomCount(data) }} estancias incluidas</span>
          </div>
          <div class="metric">
            <dt>Superficie activa</dt>
            <dd class="accent">{{ data.summary.total_active_area_m2 }} m²</dd>
            <span class="sub">{{ data.summary.global_active_ratio_pct }} % de cobertura</span>
          </div>
          <div class="metric">
            <dt>Paneles y vías</dt>
            <dd>{{ data.summary.total_panels }} / {{ data.summary.total_circuits }}</dd>
            <span class="sub">Máximo 12 m² por vía</span>
          </div>
          <div class="metric">
            <dt>Potencia calefacción</dt>
            <dd>{{ (data.summary.total_heating_w / 1000).toFixed(2) }} kW</dd>
            <span class="sub">Demanda est. {{ (data.summary.total_estimated_heating_load_w / 1000).toFixed(2) }} kW</span>
          </div>
          <div class="metric">
            <dt>Potencia refrigeración</dt>
            <dd>{{ (data.summary.total_cooling_w / 1000).toFixed(2) }} kW</dd>
            <span class="sub">Punto de rocío {{ data.summary.dew_point_c }} °C</span>
          </div>
        </dl>

        <nav class="tabs" aria-label="Vistas de cálculo">
          <button class="tab" [class.active]="activeTab() === 'rooms'" (click)="activeTab.set('rooms')">
            Estancias y despiece
          </button>
          <button class="tab" [class.active]="activeTab() === 'circuits'" (click)="activeTab.set('circuits')">
            Vías hidráulicas
          </button>
          <button class="tab" [class.active]="activeTab() === 'equipment'" (click)="activeTab.set('equipment')">
            Equipos y sala técnica
          </button>
          <button class="tab" [class.active]="activeTab() === 'normative'" (click)="activeTab.set('normative')">
            Normativa RITE y CTE
          </button>
          <button class="tab" [class.active]="activeTab() === 'assistant'" (click)="activeTab.set('assistant')">
            Consulta técnica Gemini
          </button>
          <button class="tab" [class.active]="activeTab() === 'autocad'" (click)="activeTab.set('autocad')">
            Incorporación en AutoCAD
          </button>
        </nav>

        <div class="tab-body">
          @switch (activeTab()) {
            @case ('rooms') {
              <div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Estancia</th>
                      <th>Superficie</th>
                      <th>Activo</th>
                      <th>Cobertura</th>
                      <th>Despiece</th>
                      <th>Vías</th>
                      <th>Calor (W)</th>
                      <th>Frío (W)</th>
                      <th>Observaciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (r of data.rooms; track r.room_id) {
                      <tr [class.dimmed]="!r.included">
                        <td>
                          <strong>{{ r.room_name }}</strong>
                          @if (r.is_bathroom) {
                            <span class="room-tag">baño</span>
                          }
                        </td>
                        <td>{{ r.room_area_m2.toFixed(2) }} m²</td>
                        <td>{{ r.active_area_m2.toFixed(2) }} m²</td>
                        <td>
                          <span
                            class="status-cell"
                            [class.ok]="r.included && r.active_ratio_pct >= 55"
                            [class.warning]="r.included && r.active_ratio_pct < 55"
                            [class.neutral]="!r.included"
                          >
                            {{ r.active_ratio_pct.toFixed(1) }} %
                          </span>
                        </td>
                        <td>{{ formatPanels(r.panel_counts_by_type) }}</td>
                        <td>{{ r.circuit_numbers.length ? 'V' + r.circuit_numbers.join(', V') : 'Sin vía' }}</td>
                        <td>
                          {{ r.heating_power_w.toFixed(0) }}
                          <span class="muted">/ {{ r.estimated_heating_load_w.toFixed(0) }}</span>
                        </td>
                        <td>
                          {{ r.cooling_power_w.toFixed(0) }}
                          <span class="muted">/ {{ r.estimated_cooling_load_w.toFixed(0) }}</span>
                        </td>
                        <td class="notes-cell">{{ r.notes.join(' · ') || 'Correcto' }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            }

            @case ('circuits') {
              <div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Vía</th>
                      <th>Estancia</th>
                      <th>Paneles</th>
                      <th>Superficie activa</th>
                      <th>Caudal diseño</th>
                      <th>Pérdida de carga panel</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (c of data.circuits; track c.circuit_number) {
                      <tr>
                        <td><strong>V{{ c.circuit_number }}</strong></td>
                        <td>{{ c.room_name }}</td>
                        <td>{{ c.panel_count }}</td>
                        <td>{{ c.active_area_m2.toFixed(2) }} m²</td>
                        <td>{{ c.design_flow_l_min.toFixed(1) }} l/min</td>
                        <td>{{ c.pressure_drop_pa.toFixed(1) }} Pa</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            }

            @case ('equipment') {
              @if (equipment(); as eq) {
                <div class="eq-overview num">
                  <span>Dormitorios detectados: <strong>{{ eq.detectedBedrooms }}</strong> ({{ eq.estimatedOccupants }} ocupantes CTE)</span>
                  <span>Demanda ACS (60 °C): <strong>{{ eq.dhwDailyDemandLiters60C }} l/día</strong></span>
                  <span>Déficit frío techo: <strong>{{ eq.coolingDeficitKw.toFixed(2) }} kW</strong></span>
                  <span>Caudal hidráulico: <strong>{{ eq.totalHydraulicFlowM3h.toFixed(2) }} m³/h</strong> ({{ eq.requiredPumpHeadM.toFixed(1) }} mca)</span>
                  <span>Catálogo certificado: <strong>{{ eq.catalogSize }} equipos</strong> (0 tokens)</span>
                </div>

                <div class="eq-list">
                  @for (rec of eq.recommendations; track rec.category) {
                    <article class="eq-row">
                      <div class="eq-header">
                        <div>
                          <div class="eq-cat">{{ rec.categoryLabel }}</div>
                          <h3>
                            {{ rec.quantity }} ud. · {{ rec.primary.manufacturer }} {{ rec.primary.model }}
                          </h3>
                          <div class="eq-sub">{{ rec.roleTitle }} — {{ rec.sizingBasis }}</div>
                        </div>
                        <span class="status-cell" [class]="rec.status">
                          {{ statusLabel(rec.status) }}
                        </span>
                      </div>

                      <dl class="spec-grid num">
                        <div>
                          <dt>Prestaciones</dt>
                          <dd>{{ formatSpecCapacity(rec.primary) }}</dd>
                        </div>
                        <div>
                          <dt>Fluido / gas</dt>
                          <dd>{{ rec.primary.refrigerant }}</dd>
                        </div>
                        <div>
                          <dt>Dimensiones</dt>
                          <dd>{{ rec.primary.dimensionsMm }}</dd>
                        </div>
                        <div>
                          <dt>Conexiones</dt>
                          <dd>{{ rec.primary.connectionSize }}</dd>
                        </div>
                        <div>
                          <dt>Nivel sonoro</dt>
                          <dd>{{ rec.primary.noiseDbA }}</dd>
                        </div>
                        <div>
                          <dt>Ficha técnica</dt>
                          <dd>{{ rec.primary.datasheetRef }}</dd>
                        </div>
                      </dl>

                      <div class="eq-meta">
                        <span class="norm-ref">{{ rec.normativeRef }}</span>
                        @if (rec.alternative; as alt) {
                          <span class="alt-spec">
                            Alternativa certificada: <strong>{{ alt.manufacturer }} {{ alt.model }}</strong>
                            ({{ formatSpecCapacity(alt) }} · {{ alt.dimensionsMm }})
                          </span>
                        }
                      </div>

                      <ul class="eq-notes">
                        @for (note of rec.notes; track note) {
                          <li>{{ note }}</li>
                        }
                      </ul>
                    </article>
                  }
                </div>
              } @else {
                <p class="prose">
                  Calculando selección determinista de equipos a partir del catálogo técnico...
                </p>
              }
            }

            @case ('normative') {
              <div class="norm-list">
                @for (nc of data.normative_checks; track nc.code) {
                  <article class="norm-row">
                    <div class="norm-main">
                      <h3>{{ nc.title }}</h3>
                      <div class="norm-ref">{{ nc.reference }}</div>
                      <p>{{ nc.detail }}</p>
                    </div>
                    <span class="status-cell" [class]="nc.status">
                      {{ statusLabel(nc.status) }}
                    </span>
                  </article>
                }
              </div>
            }

            @case ('assistant') {
              <div class="assistant-wrap">
                <p class="prose">
                  Pregunta sobre déficits, equilibrado hidráulico o requisitos del RITE sobre este plano.
                  El motor CAD funciona con 0 tokens y cada consulta está acotada a 0,05 € por petición y 0,30 € por plano.
                </p>
                <div class="row ask-bar">
                  <input
                    type="text"
                    [(ngModel)]="question"
                    placeholder="Ejemplo: Qué estancias tienen déficit de frío y cómo evitar condensaciones"
                    (keyup.enter)="submitQuestion()"
                  />
                  <button
                    class="btn primary"
                    type="button"
                    [disabled]="asking() || !question.trim()"
                    (click)="submitQuestion()"
                  >
                    {{ asking() ? 'Consultando...' : 'Consultar' }}
                  </button>
                </div>
                @if (assistantAnswer(); as ans) {
                  <div class="answer-sheet">
                    <p class="answer-text">{{ ans.answer }}</p>
                    <div class="answer-meta num">
                      Modelo: {{ ans.model }} · Tokens: {{ ans.totalTokens }} ({{ ans.promptTokens }} entrada, {{ ans.completionTokens }} salida) · Coste petición: {{ ans.requestCostEur.toFixed(6) }} € · Acumulado plano: {{ ans.planSpentEur.toFixed(6) }} € de {{ ans.planBudgetLimitEur.toFixed(2) }} €
                    </div>
                  </div>
                }
              </div>
            }

            @case ('autocad') {
              <div class="prose">
                <p>
                  El archivo original nunca se modifica. El DXF exportado contiene únicamente las capas
                  <code>DUCTIA_*</code> en las coordenadas y unidades exactas del plano base:
                </p>
                <ol>
                  <li>Abre el archivo <code>DUCTIA_*.dxf</code> en AutoCAD o AutoCAD LT.</li>
                  <li>Ejecuta <code>_COPYBASE</code> con punto base <code>0,0</code> y selecciona toda la geometría.</li>
                  <li>En el plano original de arquitectura, ejecuta <code>_PASTECLIP</code> en <code>0,0</code> o enlázalo con <code>_XREF</code>.</li>
                  <li>Comprueba la capa <code>DUCTIA_REVISION</code> y las franjas <code>DUCTIA_CONNECTIONS</code> antes de emitir el plano de obra.</li>
                </ol>
              </div>
            }
          }
        </div>
      </section>
    }
  `,
  styles: `
    .results-sheet {
      background: var(--surface);
      flex: 1;
    }
    .summary-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      margin: 0;
      border-bottom: 1px solid var(--border);
    }
    .metric {
      padding: 16px 20px;
      border-right: 1px solid var(--border);
      &:last-child { border-right: none; }
      dt {
        font-size: var(--text-sm);
        font-weight: 500;
        color: var(--ink-secondary);
        margin-bottom: 4px;
      }
      dd {
        margin: 0;
        font-size: 1.375rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: var(--ink);
        &.accent { color: var(--accent); }
      }
      .sub {
        display: block;
        margin-top: 2px;
        font-size: var(--text-sm);
        color: var(--ink-muted);
      }
    }
    .tabs {
      display: flex;
      gap: 4px;
      flex-wrap: wrap;
      padding: 0 16px;
      border-bottom: 1px solid var(--border);
      background: var(--surface-subtle);
    }
    .tab {
      height: 44px;
      padding: 0 14px;
      border: none;
      border-bottom: 2px solid transparent;
      background: none;
      font-family: var(--font-sans);
      font-size: var(--text-body);
      font-weight: 500;
      color: var(--ink-secondary);
      cursor: pointer;
      transition: color 160ms var(--ease-out), border-color 160ms var(--ease-out);
      &:hover { color: var(--ink); }
      &.active {
        color: var(--accent);
        font-weight: 600;
        border-bottom-color: var(--accent);
      }
    }
    .tab-body { padding: 18px 20px 28px; }
    .table-wrap { overflow-x: auto; }
    .dimmed { opacity: 0.48; }
    .muted { color: var(--ink-muted); }
    .room-tag { margin-left: 6px; font-size: var(--text-sm); color: var(--ink-muted); font-style: italic; }
    .notes-cell { font-size: var(--text-sm); color: var(--ink-secondary); max-width: 34ch; }
    .norm-list { display: flex; flex-direction: column; }
    .eq-overview {
      display: flex;
      flex-wrap: wrap;
      gap: 10px 22px;
      padding-bottom: 14px;
      margin-bottom: 16px;
      border-bottom: 1px solid var(--border);
      font-size: var(--text-sm);
      color: var(--ink-secondary);
      strong { color: var(--ink); font-weight: 600; }
    }
    .eq-list { display: flex; flex-direction: column; }
    .eq-row {
      padding: 18px 0;
      border-bottom: 1px solid var(--border);
      &:first-child { padding-top: 0; }
      &:last-child { border-bottom: none; padding-bottom: 0; }
    }
    .eq-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 12px;
      h3 { margin: 2px 0 4px; font-size: 1rem; font-weight: 700; color: var(--ink); }
    }
    .eq-cat { font-size: var(--text-sm); font-weight: 600; color: var(--accent); }
    .eq-sub { font-size: var(--text-sm); color: var(--ink-secondary); }
    .spec-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 10px 18px;
      margin: 0 0 12px;
      padding: 12px 14px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      dt { font-size: 0.75rem; color: var(--ink-muted); margin-bottom: 2px; }
      dd { margin: 0; font-size: var(--text-sm); font-weight: 500; color: var(--ink); }
    }
    .eq-meta {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px 18px;
      margin-bottom: 8px;
    }
    .alt-spec { font-size: var(--text-sm); color: var(--ink-secondary); strong { color: var(--ink); } }
    .eq-notes {
      margin: 0;
      padding-left: 18px;
      font-size: var(--text-sm);
      color: var(--ink-secondary);
      max-width: 78ch;
      li + li { margin-top: 3px; }
    }
    .norm-row {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      padding: 14px 0;
      border-bottom: 1px solid var(--border);
      &:first-child { padding-top: 0; }
      &:last-child { border-bottom: none; }
      h3 { margin: 0 0 2px; font-size: var(--text-body); font-weight: 600; color: var(--ink); }
      .norm-ref { font-size: var(--text-sm); font-weight: 600; color: var(--accent); margin-bottom: 4px; }
      p { margin: 0; font-size: var(--text-body); color: var(--ink-secondary); max-width: 65ch; }
    }
    .assistant-wrap { max-width: 72ch; }
    .prose {
      max-width: 65ch;
      font-size: var(--text-body);
      color: var(--ink-secondary);
      p { margin: 0 0 12px; }
      ol { margin: 0; padding-left: 20px; }
      li + li { margin-top: 6px; }
    }
    .ask-bar { margin-bottom: 14px; }
    .answer-sheet {
      border-left: 3px solid var(--accent);
      background: var(--surface-subtle);
      padding: 14px 16px;
      border-radius: 0 var(--radius) var(--radius) 0;
    }
    .answer-text { margin: 0; white-space: pre-wrap; color: var(--ink); font-size: var(--text-body); }
    .answer-meta {
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      font-size: var(--text-sm);
      color: var(--ink-muted);
    }
  `,
})
export class ResultsPanelComponent {
  readonly design = input<RadiantDesignResponse | null>(null);
  readonly equipment = input<EquipmentSizingResult | null>(null);
  readonly assistantAnswer = input<AssistantAnswer | null>(null);
  readonly asking = input<boolean>(false);
  readonly askQuestion = output<string>();

  readonly activeTab = signal<ResultTab>('rooms');
  question = '';

  includedRoomCount(data: RadiantDesignResponse): number {
    return data.rooms.filter((r) => r.included).length;
  }

  formatPanels(counts: Record<string, number>): string {
    const entries = Object.entries(counts);
    return entries.length ? entries.map(([k, v]) => `${v}×${k}`).join(', ') : 'Sin paneles';
  }

  formatSpecCapacity(spec: EquipmentSpec): string {
    const parts: string[] = [];
    if (spec.dehumidificationL24h > 0) parts.push(`${spec.dehumidificationL24h} l/24h`);
    if (spec.coolingKw > 0) parts.push(`${spec.coolingKw.toFixed(2)} kW frío`);
    if (spec.heatingKw > 0) parts.push(`${spec.heatingKw.toFixed(2)} kW calor`);
    if (spec.tankVolumeL > 0) parts.push(`${spec.tankVolumeL} L`);
    if (spec.airflowM3h > 0) parts.push(`${spec.airflowM3h} m³/h`);
    if (spec.maxHeadM > 0) parts.push(`hasta ${spec.maxHeadM} mca`);
    if (spec.waterFlowLh > 0 && spec.maxHeadM > 0) parts.push(`${(spec.waterFlowLh / 1000).toFixed(1)} m³/h`);
    return parts.length ? parts.join(' · ') : 'Espesor 25 mm · λ ≤ 0,037 W/(m·K)';
  }

  statusLabel(status: 'ok' | 'warning' | 'alert'): string {
    if (status === 'ok') return 'Conforme';
    if (status === 'warning') return 'Revisar';
    return 'Alerta';
  }

  submitQuestion(): void {
    const q = this.question.trim();
    if (!q) return;
    this.askQuestion.emit(q);
  }
}
