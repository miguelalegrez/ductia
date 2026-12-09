import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  AssistantAnswer,
  DesignRequestPayload,
  EquipmentSizingRequest,
  EquipmentSizingResult,
  FinOpsUsage,
  HealthStatus,
  PlanInspectResponse,
  RadiantDesignResponse,
} from '../models/plan.models';

// NOTE(learning-es): Servicio gateway único hacia `services/core-api` (Spring Boot).
// Usa rutas relativas (`/api/...`) resueltas por `proxy.conf.json` en dev y por Nginx en Docker.
@Injectable({ providedIn: 'root' })
export class DuctiaApiService {
  private readonly http = inject(HttpClient);

  getHealth(): Observable<HealthStatus> {
    return this.http.get<HealthStatus>('/health');
  }

  getFinOpsUsage(): Observable<FinOpsUsage> {
    return this.http.get<FinOpsUsage>('/api/v1/finops/usage');
  }

  uploadDxf(file: File): Observable<PlanInspectResponse> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<PlanInspectResponse>('/api/v1/plans/upload', formData);
  }

  loadSample(): Observable<PlanInspectResponse> {
    return this.http.post<PlanInspectResponse>('/api/v1/plans/load-sample', {});
  }

  runRadiantDesign(
    planId: string,
    payload: DesignRequestPayload
  ): Observable<RadiantDesignResponse> {
    return this.http.post<RadiantDesignResponse>(
      `/api/v1/plans/${encodeURIComponent(planId)}/design`,
      payload
    );
  }

  fetchPreviewSvg(planId: string): Observable<string> {
    return this.http.get(
      `/api/v1/plans/${encodeURIComponent(planId)}/preview.svg?t=${Date.now()}`,
      { responseType: 'text' }
    );
  }

  exportDxfUrl(planId: string): string {
    return `/api/v1/plans/${encodeURIComponent(planId)}/export.dxf`;
  }

  askPlan(planId: string, question: string): Observable<AssistantAnswer> {
    return this.http.post<AssistantAnswer>(
      `/api/v1/plans/${encodeURIComponent(planId)}/ask`,
      { question }
    );
  }

  recommendEquipment(payload: EquipmentSizingRequest): Observable<EquipmentSizingResult> {
    return this.http.post<EquipmentSizingResult>('/api/v1/equipment/recommend', payload);
  }
}
