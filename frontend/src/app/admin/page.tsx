"use client";

import { useEffect, useState } from "react";
import { Car, Calendar, Trash2, CheckCircle, XCircle, Plus, Loader2, RefreshCcw } from "lucide-react";

interface Vehicle {
  id: string;
  make: string;
  model: string;
  year: number;
  registration: string;
  status: "AVAILABLE" | "RENTED" | "MAINTENANCE";
  pricePerDay: number;
  imageUrl?: string | null;
}

interface LocationHub {
  id: string;
  name: string;
  address: string;
  parkingCapacity: number;
  vehicles: Vehicle[];
}

interface Booking {
  id: string;
  customerName: string;
  customerEmail: string;
  customerPhone: string;
  startDate: string;
  endDate: string;
  totalPrice: number;
  status: "PENDING" | "CONFIRMED" | "CANCELLED" | "COMPLETED";
  vehicleId: string;
}

export default function AdminDashboard() {
  const [activeTab, setActiveTab] = useState<"fleet" | "reservations">("fleet");
  const [hubs, setHubs] = useState<LocationHub[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loadingFleet, setLoadingFleet] = useState(true);
  const [loadingBookings, setLoadingBookings] = useState(true);
  const [updatingId, setUpdatingId] = useState<string | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formData, setFormData] = useState({
    make: "",
    model: "",
    year: new Date().getFullYear(),
    registration: "",
    pricePerDay: 0,
    locationId: "",
  });

  const formatCurrency = (value: number) => `ZMW ${value.toFixed(0)}`;

  const fetchFleetData = () => {
    setLoadingFleet(true);
    fetch("/api/locations")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setHubs(data);
        setLoadingFleet(false);
      })
      .catch((err) => {
        console.error("Failed to load locations:", err);
        setLoadingFleet(false);
      });
  };

  const fetchBookings = () => {
    setLoadingBookings(true);
    fetch("/api/bookings")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setBookings(Array.isArray(data) ? data : []);
        setLoadingBookings(false);
      })
      .catch((err) => {
        console.error("Failed to load bookings:", err);
        setLoadingBookings(false);
      });
  };

  useEffect(() => {
    fetchFleetData();
    fetchBookings();
  }, []);

  const uploadVehicleImage = async (file: File) => {
    const uploadBody = new FormData();
    uploadBody.append("file", file);

    const uploadResponse = await fetch("/api/upload", {
      method: "POST",
      body: uploadBody,
    });

    if (!uploadResponse.ok) {
      throw new Error("Image upload failed");
    }

    const uploadData = await uploadResponse.json();
    return uploadData.imageUrl as string;
  };

  const handleAddVehicle = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      let imageUrl: string | undefined;
      if (imageFile) {
        imageUrl = await uploadVehicleImage(imageFile);
      }

      const response = await fetch("/api/vehicles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          make: formData.make,
          model: formData.model,
          year: Number(formData.year),
          registration: formData.registration,
          pricePerDay: Number(formData.pricePerDay),
          locationId: formData.locationId,
          status: "AVAILABLE",
          imageUrl,
        }),
      });

      if (!response.ok) throw new Error("Failed to register asset");
      setIsModalOpen(false);
      setImageFile(null);
      setFormData({ make: "", model: "", year: new Date().getFullYear(), registration: "", pricePerDay: 0, locationId: "" });
      fetchFleetData();
    } catch (error) {
      console.error("Error adding vehicle:", error);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteVehicle = async (id: string, label: string) => {
    if (!window.confirm(`Delete ${label}? This will remove the vehicle and related bookings.`)) return;

    try {
      const res = await fetch(`/api/vehicles/${id}`, { method: "DELETE" });
      if (!res.ok) throw new Error("Delete failed");
      fetchFleetData();
    } catch (error) {
      console.error("Failed to delete vehicle:", error);
    }
  };

  const handleUpdateBookingStatus = async (id: string, newStatus: Booking["status"]) => {
    try {
      const res = await fetch(`/api/bookings/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus }),
      });

      if (!res.ok) throw new Error("Booking update failed");
      fetchBookings();
    } catch (error) {
      console.error("Failed to update booking status:", error);
    }
  };

  const toggleVehicleStatus = async (vehicleId: string, currentStatus: Vehicle["status"]) => {
    setUpdatingId(vehicleId);

    const nextStatus =
      currentStatus === "AVAILABLE"
        ? "RENTED"
        : currentStatus === "RENTED"
        ? "MAINTENANCE"
        : "AVAILABLE";

    try {
      const response = await fetch(`/api/vehicles/${vehicleId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: nextStatus }),
      });

      if (!response.ok) throw new Error("Failed to update status");
      setHubs((current) =>
        current.map((hub) => ({
          ...hub,
          vehicles: hub.vehicles.map((vehicle) => (vehicle.id === vehicleId ? { ...vehicle, status: nextStatus } : vehicle)),
        }))
      );
    } catch (error) {
      console.error("Status update failed:", error);
    } finally {
      setUpdatingId(null);
    }
  };

  const getStatusConfig = (status: Vehicle["status"]) => {
    switch (status) {
      case "AVAILABLE":
        return { style: "bg-emerald-50 text-emerald-700 border-emerald-200", label: "Available" };
      case "RENTED":
        return { style: "bg-sky-50 text-sky-700 border-sky-200", label: "Rented" };
      case "MAINTENANCE":
        return { style: "bg-amber-50 text-amber-700 border-amber-200", label: "Maintenance" };
      default:
        return { style: "bg-slate-50 text-slate-600 border-slate-200", label: status };
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 selection:bg-sky-100">
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-slate-950/40 backdrop-blur-sm" onClick={() => setIsModalOpen(false)} />
          <div className="relative z-10 w-full max-w-2xl rounded-[28px] bg-white p-6 shadow-2xl border border-slate-200">
            <div className="mb-6 flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.32em] text-slate-500">New vehicle</p>
                <h2 className="text-xl font-black text-slate-900">Register a fleet asset</h2>
              </div>
              <button onClick={() => setIsModalOpen(false)} className="text-slate-500 hover:text-slate-900 text-lg font-bold">×</button>
            </div>
            <form onSubmit={handleAddVehicle} className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="space-y-2 text-sm text-slate-700">
                  <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Make</span>
                  <input
                    required
                    type="text"
                    value={formData.make}
                    onChange={(e) => setFormData({ ...formData, make: e.target.value })}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none focus:border-slate-900"
                    placeholder="Toyota"
                  />
                </label>
                <label className="space-y-2 text-sm text-slate-700">
                  <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Model</span>
                  <input
                    required
                    type="text"
                    value={formData.model}
                    onChange={(e) => setFormData({ ...formData, model: e.target.value })}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none focus:border-slate-900"
                    placeholder="Hilux"
                  />
                </label>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <label className="space-y-2 text-sm text-slate-700">
                  <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Year</span>
                  <input
                    required
                    type="number"
                    value={formData.year}
                    onChange={(e) => setFormData({ ...formData, year: Number(e.target.value) })}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none focus:border-slate-900"
                  />
                </label>
                <label className="space-y-2 text-sm text-slate-700">
                  <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Daily rate</span>
                  <input
                    required
                    type="number"
                    value={formData.pricePerDay}
                    onChange={(e) => setFormData({ ...formData, pricePerDay: Number(e.target.value) })}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none focus:border-slate-900"
                    placeholder="120"
                  />
                </label>
              </div>

              <label className="space-y-2 text-sm text-slate-700 block">
                <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Registration</span>
                <input
                  required
                  type="text"
                  value={formData.registration}
                  onChange={(e) => setFormData({ ...formData, registration: e.target.value })}
                  className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none focus:border-slate-900"
                  placeholder="ALB 4022"
                />
              </label>

              <label className="space-y-2 text-sm text-slate-700 block">
                <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Location hub</span>
                <select
                  required
                  value={formData.locationId}
                  onChange={(e) => setFormData({ ...formData, locationId: e.target.value })}
                  className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none focus:border-slate-900"
                >
                  <option value="" disabled>Select a hub</option>
                  {hubs.map((hub) => (
                    <option key={hub.id} value={hub.id}>{hub.name}</option>
                  ))}
                </select>
              </label>

              <label className="space-y-2 text-sm text-slate-700 block">
                <span className="block text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-500">Photo</span>
                <input
                  type="file"
                  accept="image/*"
                  onChange={(e) => setImageFile(e.target.files?.[0] ?? null)}
                  className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm outline-none file:border-0 file:bg-white file:px-3 file:py-2 file:text-slate-700"
                />
              </label>

              <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
                <button type="button" onClick={() => setIsModalOpen(false)} className="rounded-2xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50">
                  Cancel
                </button>
                <button type="submit" disabled={isSubmitting} className="rounded-2xl bg-slate-950 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:opacity-60">
                  {isSubmitting ? "Submitting..." : "Save Vehicle"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur-md px-8 py-4">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <img
              src="/logo.png"
              alt="House of Cars logo"
              className="h-12 w-12 rounded-2xl border border-slate-200 object-contain bg-white"
            />
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.32em] text-slate-500">Admin Dashboard</p>
              <h1 className="text-xl font-black text-slate-900">House of Cars Command Center</h1>
            </div>
          </div>
          <div className="rounded-full bg-slate-50 p-1 flex">
            <button
              onClick={() => setActiveTab("fleet")}
              className={`rounded-full px-4 py-2 text-xs font-semibold transition ${activeTab === "fleet" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-900"}`}
            >
              Fleet
            </button>
            <button
              onClick={() => setActiveTab("reservations")}
              className={`rounded-full px-4 py-2 text-xs font-semibold transition ${activeTab === "reservations" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-900"}`}
            >
              Reservations
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-8 py-8 space-y-8">
        {activeTab === "fleet" && (
          <section className="space-y-6">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <h2 className="text-2xl font-black text-slate-900">Fleet Management</h2>
                <p className="text-sm text-slate-500">Manage vehicles, upload photos, and keep status current.</p>
              </div>
              <div className="flex flex-wrap gap-3">
                <button onClick={() => setIsModalOpen(true)} className="inline-flex items-center gap-2 rounded-full bg-slate-950 px-4 py-2 text-xs font-semibold text-white transition hover:bg-slate-800">
                  <Plus className="w-4 h-4" /> Register Vehicle
                </button>
                <button onClick={fetchFleetData} className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition hover:border-slate-300">
                  <RefreshCcw className="w-4 h-4" /> Refresh Fleet
                </button>
              </div>
            </div>

            {loadingFleet ? (
              <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-slate-500 shadow-sm">
                <Loader2 className="mx-auto h-8 w-8 animate-spin text-slate-400" />
              </div>
            ) : (
              <div className="grid gap-6 lg:grid-cols-2">
                {hubs.map((hub) => (
                  <div key={hub.id} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <h3 className="text-lg font-bold text-slate-900">{hub.name}</h3>
                        <p className="text-sm text-slate-500">{hub.address}</p>
                      </div>
                      <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-600">
                        {hub.vehicles?.length || 0} vehicles
                      </span>
                    </div>

                    <div className="mt-6 space-y-4">
                      {hub.vehicles && hub.vehicles.length > 0 ? (
                        hub.vehicles.map((vehicle) => {
                          const statusConfig = getStatusConfig(vehicle.status);
                          return (
                            <div key={vehicle.id} className="rounded-3xl border border-slate-100 bg-slate-50 p-4 shadow-sm">
                              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                                <div>
                                  <p className="text-sm font-bold text-slate-900">{vehicle.make} {vehicle.model}</p>
                                  <p className="text-xs uppercase tracking-[0.18em] text-slate-500 mt-1">{vehicle.registration} • {vehicle.year}</p>
                                </div>
                                <div className="flex flex-col items-end gap-2">
                                  <span className="text-sm font-black text-slate-900">{formatCurrency(vehicle.pricePerDay)}<span className="text-[10px] font-medium text-slate-500">/day</span></span>
                                  <button
                                    onClick={() => toggleVehicleStatus(vehicle.id, vehicle.status)}
                                    disabled={updatingId === vehicle.id}
                                    className={`inline-flex items-center gap-2 rounded-full border px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.12em] transition ${statusConfig.style} ${updatingId === vehicle.id ? "opacity-70 cursor-wait" : "hover:opacity-90"}`}
                                  >
                                    {updatingId === vehicle.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <span className="text-slate-600">{statusConfig.label}</span>}
                                  </button>
                                </div>
                              </div>

                              <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                                <span className="text-xs text-slate-500">Hub: {hub.name}</span>
                                <button onClick={() => handleDeleteVehicle(vehicle.id, `${vehicle.make} ${vehicle.model}`)} className="inline-flex items-center gap-2 rounded-full bg-red-50 px-3 py-2 text-xs font-semibold text-red-700 transition hover:bg-red-100">
                                  <Trash2 className="w-4 h-4" /> Delete
                                </button>
                              </div>
                            </div>
                          );
                        })
                      ) : (
                        <div className="rounded-3xl border border-dashed border-slate-200 bg-slate-50 p-8 text-center text-sm text-slate-500">
                          No vehicles currently assigned to this hub.
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {activeTab === "reservations" && (
          <section className="space-y-6">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <h2 className="text-2xl font-black text-slate-900">Reservations</h2>
                <p className="text-sm text-slate-500">Review booking requests and keep the rental pipeline moving.</p>
              </div>
              <button onClick={fetchBookings} className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition hover:border-slate-300">
                <RefreshCcw className="w-4 h-4" /> Refresh Reservations
              </button>
            </div>

            {loadingBookings ? (
              <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-slate-500 shadow-sm">
                <Loader2 className="mx-auto h-8 w-8 animate-spin text-slate-400" />
              </div>
            ) : bookings.length === 0 ? (
              <div className="rounded-3xl border border-dashed border-slate-200 bg-white p-10 text-center text-slate-500 shadow-sm">
                <Calendar className="mx-auto mb-4 h-8 w-8 text-slate-300" />
                <p className="text-sm font-medium">No active reservation requests at the moment.</p>
              </div>
            ) : (
              <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
                <table className="min-w-full border-collapse text-left text-sm">
                  <thead className="bg-slate-50 text-[10px] uppercase tracking-[0.22em] text-slate-500">
                    <tr>
                      <th className="px-4 py-4">Client</th>
                      <th className="px-4 py-4">Contact</th>
                      <th className="px-4 py-4">Vehicle</th>
                      <th className="px-4 py-4">Dates</th>
                      <th className="px-4 py-4">Total</th>
                      <th className="px-4 py-4">Status</th>
                      <th className="px-4 py-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bookings.map((booking) => (
                      <tr key={booking.id} className="border-t border-slate-100 hover:bg-slate-50">
                        <td className="px-4 py-4 font-semibold text-slate-900">{booking.customerName}</td>
                        <td className="px-4 py-4 text-slate-500 text-xs space-y-1">
                          <div>{booking.customerEmail}</div>
                          <div>{booking.customerPhone}</div>
                        </td>
                        <td className="px-4 py-4 text-slate-600 font-mono text-[11px]">{booking.vehicleId.slice(0, 8)}…</td>
                        <td className="px-4 py-4 text-slate-600 text-xs">
                          {new Date(booking.startDate).toLocaleDateString()} – {new Date(booking.endDate).toLocaleDateString()}
                        </td>
                        <td className="px-4 py-4 font-black text-slate-900">{formatCurrency(booking.totalPrice)}</td>
                        <td className="px-4 py-4">
                          <span className={`inline-flex rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] ${booking.status === "PENDING" ? "border-amber-200 bg-amber-50 text-amber-700" : booking.status === "CONFIRMED" ? "border-emerald-200 bg-emerald-50 text-emerald-700" : booking.status === "CANCELLED" ? "border-red-200 bg-red-50 text-red-700" : "border-slate-200 bg-slate-50 text-slate-600"}`}>
                            {booking.status}
                          </span>
                        </td>
                        <td className="px-4 py-4 text-right">
                          {booking.status === "PENDING" ? (
                            <div className="flex flex-wrap justify-end gap-2">
                              <button onClick={() => handleUpdateBookingStatus(booking.id, "CONFIRMED")} className="inline-flex h-9 items-center justify-center rounded-full bg-emerald-50 px-3 text-[11px] font-semibold text-emerald-700 transition hover:bg-emerald-100">
                                Confirm
                              </button>
                              <button onClick={() => handleUpdateBookingStatus(booking.id, "CANCELLED")} className="inline-flex h-9 items-center justify-center rounded-full bg-red-50 px-3 text-[11px] font-semibold text-red-700 transition hover:bg-red-100">
                                Cancel
                              </button>
                            </div>
                          ) : (
                            <span className="text-xs text-slate-400">No actions</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
