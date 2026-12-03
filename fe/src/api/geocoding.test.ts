import { afterEach, describe, expect, it, vi } from "vitest";
import { reverseGeocodeParkingAddress, searchParkingAddress } from "./geocoding";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("parking geocoding", () => {
  it("finds an address with Photon and formats the result", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          features: [
            {
              geometry: { coordinates: [-74.08, 4.65] },
              properties: {
                housenumber: "10",
                street: "Calle 10",
                city: "Bogotá",
                country: "Colombia",
              },
            },
          ],
        }),
        { status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(searchParkingAddress("Calle 10 Bogotá")).resolves.toEqual({
      address: "10 Calle 10, Bogotá, Colombia",
      latitude: 4.65,
      longitude: -74.08,
    });
    expect(fetchMock.mock.calls[0][0]).toContain("photon.komoot.io");
  });

  it("falls back to Nominatim if Photon has no matching result", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ features: [] }), { status: 200 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([{ display_name: "Carrera 7, Bogotá", lat: "4.65", lon: "-74.08" }]),
          { status: 200 },
        ),
      );
    vi.stubGlobal("fetch", fetchMock);

    await expect(searchParkingAddress("Carrera 7 Bogotá")).resolves.toMatchObject({
      address: "Carrera 7, Bogotá",
      latitude: 4.65,
      longitude: -74.08,
    });
    expect(fetchMock.mock.calls[1][0]).toContain("nominatim.openstreetmap.org");
  });

  it("reverse-geocodes a map pin to a readable address", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            features: [
              {
                properties: { street: "Carrera 7", city: "Bogotá", country: "Colombia" },
              },
            ],
          }),
          { status: 200 },
        ),
      ),
    );

    await expect(reverseGeocodeParkingAddress(4.65, -74.08)).resolves.toBe(
      "Carrera 7, Bogotá, Colombia",
    );
  });
});
