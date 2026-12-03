import { apiRequest } from "./client";
import type { SessionDetail, VehicleType } from "./types";

export function registerEntry(
  plate: string,
  vehicle_type: VehicleType,
  parking_lot_id: string,
): Promise<SessionDetail> {
  return apiRequest<SessionDetail>("/api/v1/sessions/entry", {
    method: "POST",
    body: { plate, vehicle_type, parking_lot_id },
  });
}

export function registerEntryByQr(token: string, parking_lot_id: string): Promise<SessionDetail> {
  return apiRequest<SessionDetail>("/api/v1/sessions/entry/qr", {
    method: "POST",
    body: { token, parking_lot_id },
  });
}

export function listActiveSessions(parkingLotId: string): Promise<SessionDetail[]> {
  return apiRequest<SessionDetail[]>(
    `/api/v1/sessions/active?parking_lot_id=${encodeURIComponent(parkingLotId)}`,
  );
}

export function myActiveSession(): Promise<SessionDetail | null> {
  return apiRequest<SessionDetail | null>("/api/v1/sessions/me/active");
}

export function getSessionByPlate(plate: string, parkingLotId: string): Promise<SessionDetail> {
  return apiRequest<SessionDetail>(
    `/api/v1/sessions/by-plate/${encodeURIComponent(plate)}?parking_lot_id=${encodeURIComponent(parkingLotId)}`,
  );
}
