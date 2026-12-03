import { apiRequest } from "./client";
import type {
  ManagedAccount,
  PlatformClient,
  PlatformOwner,
  PlatformParkingLot,
} from "./types";

export interface CreateOwnerPayload {
  name: string;
  surname: string;
  email: string;
}

export interface UpdateOwnerPayload {
  name: string;
  surname: string | null;
  email: string;
  is_active: boolean;
}

export interface UpdatePlatformClientPayload {
  name: string;
  surname: string | null;
  document_type: string | null;
  document_number: string | null;
  phone: string | null;
  email: string;
  is_active: boolean;
}

export interface UpdatePlatformParkingLotPayload {
  name: string;
  identification: string;
  address: string;
  phone: string | null;
  latitude: number | null;
  longitude: number | null;
  is_active: boolean;
}

export function createOwner(payload: CreateOwnerPayload): Promise<ManagedAccount> {
  return apiRequest<ManagedAccount>("/api/v1/platform/owners", {
    method: "POST",
    body: payload,
  });
}

export function listOwners(): Promise<PlatformOwner[]> {
  return apiRequest<PlatformOwner[]>("/api/v1/platform/owners");
}

export function listClients(): Promise<PlatformClient[]> {
  return apiRequest<PlatformClient[]>("/api/v1/platform/clients");
}

export function updateClient(
  clientId: string,
  payload: UpdatePlatformClientPayload,
): Promise<PlatformClient> {
  return apiRequest<PlatformClient>(`/api/v1/platform/clients/${clientId}`, {
    method: "PATCH",
    body: payload,
  });
}

export function updateOwner(
  ownerId: string,
  payload: UpdateOwnerPayload,
): Promise<PlatformOwner> {
  return apiRequest<PlatformOwner>(`/api/v1/platform/owners/${ownerId}`, {
    method: "PATCH",
    body: payload,
  });
}

export function listParkingLots(): Promise<PlatformParkingLot[]> {
  return apiRequest<PlatformParkingLot[]>("/api/v1/platform/parking-lots");
}

export function updateParkingLot(
  lotId: string,
  payload: UpdatePlatformParkingLotPayload,
): Promise<PlatformParkingLot> {
  return apiRequest<PlatformParkingLot>(`/api/v1/platform/parking-lots/${lotId}`, {
    method: "PATCH",
    body: payload,
  });
}
