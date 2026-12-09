import { Component, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AssistantAnswer, RadiantDesignResponse } from '../../../../core/models/plan.models';

type ResultTab = 'rooms' | 'circuits' | 'normative' | 'assistant' | 'autocad';

// NOTE(learning-es): Panel de Result Cards, tablas de estancias/vías, semáforo normativo RITE
// y chat "Habla con el plano" conectado a Spring AI (Google Gemini) con trazabilidad FinOps.
@Component({
  selector: 'app-results-panel',
  standalone: true,
  imports: [FormsModule],
  template: `
    @if (design(); as data) {
      <div class="kpi-grid">
        <div class="kpi">
          <div class="label">Sup. climatizada</div>
          <div class="value">{{ data.summary.total_conditioned_area_m2 }} m²</div>
          <div class="sub">{{ includedRoomCount(data) }} estancias</div>
        </div>
        <div class="kpi">
          <div class="label">Panel activo</div>
          <div class="value accent">{{ data.summary.total_active_area_m2 }} m²</div>
          <div class="sub">{{ data.summary.global_active_ratio_pct }} % cobertura global</div>
        </div>
        <div class="kpi">
          <div class="label">Paneles / Vías</div>
          <div class="value">{{ data.summary.total_panels }} / {{ data.summary.total_circuits }}</div>
          <div class="sub">Máx. 12 m² por vía</div>
        </div>
        <div class="kpi">
          <div class="label">Potencia Calor</div>
          <div class="value heat">{{ (data.summary.total_heating_w / 1000).toFixed(2) }} kW</div>
          <div class="sub">Est. {{ (data.summary.total_estimated_heating_load_w / 1000).toFixed(2) }} kW</div>
        </div>
        <div class="kpi">
          <div class="label">Potencia Frío</div>
          <div class="value accent">{{ (data.summary.total_cooling_w / 1000).toFixed(2) }} kW</div>
          <div class="sub">Rocío: {{ data.summary.dew_point_c }} °C</div>
        </div>
        <div class="kpi">
          <div class="label">Coste IA (FinOps)</div>
          <div class="value ok">{{ data.summary.llm_tokens_used }} tokens</div>
          <div class="sub">{{ data.summary.revision_markers_count }} marca(s) revisión</div>
        </div>
      </div>

      <div class="card">
        <div class="tabs">
          <button class="tab" [class.active]="activeTab() === 'rooms'" (click)="activeTab.set('rooms')">
            Estancias y despiece
          </button>
          <button class="tab" [class.active]="activeTab() === 'circuits'" (click)="activeTab.set('circuits')">
            Vías hidráulicas
          </button>
          <button class="tab" [class.active]="activeTab() === 'normative'" (click)="activeTab.set('normative')">
            Normativa RITE / CTE
          </button>
          <button class="tab" [class.active]="activeTab() === 'assistant'" (click)="activeTab.set('assistant')">
            Habla con el plano (Gemini)
          </button>
          <button class="tab" [class.active]="activeTab() === 'autocad'" (click)="activeTab.set('autocad')">
            Cómo pegar en AutoCAD
          </button>
        </div>

        @switch (activeTab()) {
          @case ('rooms') {
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Estancia</th><th>Sup.</th><th>Activo</th><th>%</th>
                    <th>Despiece</th><th>Vías</th><th>Calor (W)</th><th>Frío (W)</th><th>Notas</th>
                  </tr>
                </thead>
                <tbody>
                  @for (r of data.rooms; track r.room_id) {
                    <tr [class.dimmed]="!r.included">
                      <td>
                        <strong>{{ r.room_name }}</strong>
                        @if (r.is_bathroom) {
                          <span class="pill bath">Baño</span>
                        }
                      </td>
                      <td>{{ r.room_area_m2.toFixed(2) }} m²</td>
                      <td>{{ r.active_area_m2.toFixed(2) }} m²</td>
                      <td>
                        <span
                          class="pill"
                          [class.ok]="r.included && r.active_ratio_pct >= 55"
                          [class.warning]="r.included && r.active_ratio_pct < 55"
                        >
                          {{ r.active_ratio_pct.toFixed(1) }} %
                        </span>
                      </td>
                      <td>{{ formatPanels(r.panel_counts_by_type) }}</td>
                      <td>{{ r.circuit_numbers.length ? 'V' + r.circuit_numbers.join(', V') : '—' }}</td>
                      <td>
                        {{ r.heating_power_w.toFixed(0) }}
                        <small class="muted">/ {{ r.estimated_heating_load_w.toFixed(0) }}</small>
                      </td>
                      <td>
                        {{ r.cooling_power_w.toFixed(0) }}
                        <small class="muted">/ {{ r.estimated_cooling_load_w.toFixed(0) }}</small>
                      </td>
                      <td class="notes-cell">{{ r.notes.join(' · ') || 'OK' }}</td>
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
                    <th>Vía</th><th>Estancia</th><th>Paneles</th>
                    <th>Sup. activa</th><th>Caudal diseño</th><th>Δp panel (Pa)</th>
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

          @case ('normative') {
            @for (nc of data.normative_checks; track nc.code) {
              <div class="norm-card">
                <div class="head">
                  <strong>{{ nc.title }}</strong>
                  <span class="pill" [class]="nc.status">{{ nc.status.toUpperCase() }}</span>
                </div>
                <div class="ref">{{ nc.reference }}</div>
                <p>{{ nc.detail }}</p>
              </div>
            }
          }

          @case ('assistant') {
            <p class="assistant-intro">
              Consulta tu plano con <strong>Spring AI + Google Gemini</strong> protegido por
              <strong>3-Tier FinOps Caps</strong> (0,05 €/petición · 0,30 €/plano) y defensa contra
              <em>prompt injection</em>.
            </p>
            <div class="row" style="margin-bottom: 10px;">
              <input
                type="text"
                [(ngModel)]="question"
                placeholder="Ej: ¿Qué estancias tienen déficit de frío y qué exige el RITE sobre punto de rocío?"
                (keyup.enter)="submitQuestion()"
              />
              <button
                class="btn primary"
                type="button"
                [disabled]="asking() || !question.trim()"
                (click)="submitQuestion()"
              >
                {{ asking() ? 'Consultando...' : 'Preguntar a Gemini' }}
              </button>
            </div>
            <div class="norm-card answer-box">
              @if (assistantAnswer(); as ans) {
                <div class="answer-text">{{ ans.answer }}</div>
                <div class="answer-meta">
                  Modelo: <code>{{ ans.model }}</code> ·
                  Tokens: <strong>{{ ans.totalTokens }}</strong> ({{ ans.promptTokens }} in / {{ ans.completionTokens }} out) ·
                  Petición: {{ ans.requestCostEur.toFixed(6) }} € ·
                  Plano: {{ ans.planSpentEur.toFixed(6) }} € / {{ ans.planBudgetLimitEur.toFixed(2) }} €
                </div>
              } @else {
                <span class="muted">
                  El cálculo CAD y RITE consume 0 tokens. Haz una pregunta arriba cuando quieras consultar al asistente.
                </span>
              }
            </div>
          }

          @case ('autocad') {
            <div class="autocad-guide">
              <p>
                <strong>El archivo original nunca se modifica.</strong> El DXF descargado contiene solo las capas
                <code>DUCTIA_*</code> en las mismas coordenadas y unidades del plano original:
              </p>
              <ol>
                <li>Abre el archivo descargado (<code>DUCTIA_*.dxf</code>) en AutoCAD / AutoCAD LT.</li>
                <li>Ejecuta <code>_COPYBASE</code>, punto base <code>0,0</code> y selecciona todo.</li>
                <li>En tu plano original, ejecuta <code>_PASTECLIP</code> en <code>0,0</code> (o enlázalo como <code>_XREF</code>).</li>
                <li>Revisa la capa magenta <code>DUCTIA_REVISION</code> y las franjas amarillas <code>DUCTIA_CONNECTIONS</code>.</li>
              </ol>
            </div>
          }
        }
      </div>
    }
  `,
  styles: `
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 10px;
      margin-bottom: 16px;
    }
    .kpi {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 12px 14px;
      .label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }
      .value { font-size: 20px; font-weight: 700; margin-top: 2px; }
      .value.accent { color: var(--accent); }
      .value.heat { color: #fb923c; }
      .value.ok { color: var(--ok); }
      .sub { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
    }
    .tabs {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      border-bottom: 1px solid var(--border);
      margin-bottom: 12px;
    }
    .tab {
      padding: 8px 12px;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--muted);
      cursor: pointer;
      border: none;
      border-bottom: 2px solid transparent;
      background: none;
      &.active { color: var(--accent); border-bottom-color: var(--accent); }
    }
    .table-wrap { overflow-x: auto; }
    .dimmed { opacity: 0.45; }
    .muted { color: #64748b; }
    .notes-cell { font-size: 11.5px; color: #cbd5e1; }
    .norm-card {
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #0b1324;
      margin-bottom: 8px;
      .head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 4px; }
      .ref { font-size: 11px; color: var(--accent); font-family: ui-monospace, monospace; }
      p { margin: 4px 0 0; font-size: 12.5px; color: #cbd5e1; }
    }
    .assistant-intro { font-size: 12.5px; color: var(--muted); margin-top: 0; }
    .answer-box { min-height: 76px; }
    .answer-text { white-space: pre-wrap; font-size: 13px; color: #e2e8f0; }
    .answer-meta { margin-top: 10px; padding-top: 8px; border-top: 1px solid var(--border); font-size: 11.5px; color: var(--muted); }
    .autocad-guide { font-size: 13px; color: #cbd5e1; }
  `,
})
export class ResultsPanelComponent {
  readonly design = input<RadiantDesignResponse | null>(null);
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
    return entries.length ? entries.map(([k, v]) => `${v}×${k}`).join(', ') : '—';
  }

  submitQuestion(): void {
    const q = this.question.trim();
    if (!q) return;
    this.askQuestion.emit(q);
  }
}
