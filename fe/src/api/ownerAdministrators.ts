import { apiRequest } from "./client";
import type { ParkingAdministrator } from "./types";

export interface CreateAdministratorPayload {
  name: string;
  surname: string;
  email: string;
  parking_lot_ids: string[];
}

export function listAdministrators(): Promise<ParkingAdministrator[]> {
  return apiRequest<ParkingAdministrator[]>("/api/v1/owner/administrators");
}

export function createAdministrator(
  payload: CreateAdministratorPayload,
): Promise<ParkingAdministrator> {
  return apiRequest<ParkingAdministrator>("/api/v1/owner/administrators", {
    method: "POST",
    body: payload,
  });
}

export function removeAdministratorAccess(
  administratorId: string,
  parkingLotId: string,
): Promise<void> {
  return apiRequest<void>(
    `/api/v1/owner/administrators/${administratorId}/parking-lots/${parkingLotId}`,
    { method: "DELETE" },
  );
}
