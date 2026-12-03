import { apiRequest } from "./client";
import type { StaffParkingLot, StaffParkingRate } from "./types";

export function listAssignedParkingLots(): Promise<StaffParkingLot[]> {
  return apiRequest<StaffParkingLot[]>("/api/v1/staff/parking-lots");
}

export function listParkingRates(parkingLotId: string): Promise<StaffParkingRate[]> {
  return apiRequest<StaffParkingRate[]>(
    `/api/v1/staff/parking-lots/${parkingLotId}/rates`,
  );
}

export function updateParkingRate(
  parkingLotId: string,
  categoryId: string,
  payload: {
    price_per_minute: string;
    price_per_day: string | null;
    price_per_month: string | null;
  },
): Promise<StaffParkingRate> {
  return apiRequest<StaffParkingRate>(
    `/api/v1/staff/parking-lots/${parkingLotId}/rates/${categoryId}`,
    { method: "PUT", body: payload },
  );
}
