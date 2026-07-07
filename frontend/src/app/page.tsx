"use client";

import { useEffect, useState } from "react";
import { Car, MapPin, Calendar, ShieldCheck, ArrowRight, Star, X, Loader2, User, Mail, Phone } from "lucide-react";
import dynamic from "next/dynamic";

// Safely import the map component to prevent Next.js server-rendering errors with Leaflet's window object
const MapShowroom = dynamic(() => import("@/components/MapShowroom"), {
  ssr: false,
  loading: () => (
    <div className="h-[500px] bg-slate-50 border border-slate-200 rounded-2xl flex items-center justify-center flex-col gap-3">
      <Loader2 className="w-5 h-5 text-slate-400 animate-spin" />
      <span className="text-xs font-bold text-slate-400 tracking-wider uppercase">Booting Map Engine...</span>
    </div>
  ),
});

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
  vehicles: Vehicle[];
}

export default function PublicHomepage() {
  const [availableVehicles, setAvailableVehicles] = useState<(Vehicle & { hubName: string })[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");

  // Booking Modal States
  const [selectedVehicle, setSelectedVehicle] = useState<(Vehicle & { hubName: string }) | null>(null);
  const [isBookingSubmitting, setIsBookingSubmitting] = useState(false);
  const [bookingSuccess, setBookingSuccess] = useState(false);
  const [bookingForm, setBookingForm] = useState({
    customerName: "",
    customerEmail: "",
    customerPhone: "",
    startDate: "",
    endDate: "",
  });

  const formatCurrency = (value: number) => `ZMW ${value.toFixed(0)}`;

  useEffect(() => {
    fetch("/api/locations")
      .then((res) => res.json())
      .then((data: LocationHub[]) => {
        const list: (Vehicle & { hubName: string })[] = [];
        data.forEach((hub) => {
          hub.vehicles?.forEach((vehicle) => {
            if (vehicle.status === "AVAILABLE") {
              list.push({ ...vehicle, hubName: hub.name });
            }
          });
        });
        setAvailableVehicles(list);
        setLoading(false);
      })
      .catch((err) => {
        console.error("Failed to load public fleet:", err);
        setLoading(false);
      });
  }, []);

  const filteredVehicles = availableVehicles.filter(
    (v) =>
      v.make.toLowerCase().includes(searchQuery.toLowerCase()) ||
      v.model.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Dynamic Total Price Calculation
  const calculateTotalCost = () => {
    if (!bookingForm.startDate || !bookingForm.endDate || !selectedVehicle) return 0;
    const start = new Date(bookingForm.startDate);
    const end = new Date(bookingForm.endDate);
    const diffTime = Math.abs(end.getTime() - start.getTime());
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24)) || 1;
    return diffDays * selectedVehicle.pricePerDay;
  };

  const handleCreateBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedVehicle) return;
    setIsBookingSubmitting(true);

    try {
      const response = await fetch("/api/bookings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...bookingForm,
          vehicleId: selectedVehicle.id,
          totalPrice: calculateTotalCost(),
        }),
      });

      if (!response.ok) throw new Error("Booking registration failed");

      setBookingSuccess(true);
      setTimeout(() => {
        setSelectedVehicle(null);
        setBookingSuccess(false);
        setBookingForm({ customerName: "", customerEmail: "", customerPhone: "", startDate: "", endDate: "" });
      }, 2500);
    } catch (err) {
      console.error(err);
    } finally {
      setIsBookingSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50/50 text-slate-900 antialiased font-sans">
      {/* Interactive Booking Modal */}
      {selectedVehicle && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 animate-fade-in">
          <div className="absolute inset-0 bg-slate-950/40 backdrop-blur-sm" onClick={() => setSelectedVehicle(null)}></div>
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg relative z-10 overflow-hidden border border-slate-100 flex flex-col">
            
            {/* Modal Header banner */}
            <div className="bg-slate-950 text-white p-6 relative">
              <button onClick={() => setSelectedVehicle(null)} className="absolute top-4 right-4 text-slate-400 hover:text-white transition-colors">
                <X className="w-5 h-5" />
              </button>
              <span className="text-[10px] font-bold uppercase tracking-widest text-sky-400">{selectedVehicle.hubName}</span>
              <h3 className="text-xl font-bold tracking-tight mt-1">Secure Your Allocation</h3>
              <p className="text-xs text-slate-400 mt-1">{selectedVehicle.make} {selectedVehicle.model} — {formatCurrency(selectedVehicle.pricePerDay)}/day</p>
            </div>

            {bookingSuccess ? (
              <div className="p-12 text-center flex flex-col items-center justify-center space-y-3 bg-white">
                <div className="w-12 h-12 bg-emerald-50 rounded-full flex items-center justify-center text-emerald-500 border border-emerald-200">✓</div>
                <h4 className="text-base font-bold text-slate-900">Reservation Request Lodged</h4>
                <p className="text-xs font-medium text-slate-400">Our logistics team will contact you momentarily.</p>
              </div>
            ) : (
              <form onSubmit={handleCreateBooking} className="p-6 space-y-4 bg-white">
                <div className="space-y-1">
                  <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Full Name</label>
                  <div className="relative">
                    <User className="absolute left-3 top-3 w-4 h-4 text-slate-300" />
                    <input required type="text" value={bookingForm.customerName} onChange={(e) => setBookingForm({...bookingForm, customerName: e.target.value})} className="w-full border border-slate-200 rounded-xl pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-slate-950 transition-all" placeholder="Gabriel Chansa" />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-1">
                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Email Address</label>
                    <div className="relative">
                      <Mail className="absolute left-3 top-3 w-4 h-4 text-slate-300" />
                      <input required type="email" value={bookingForm.customerEmail} onChange={(e) => setBookingForm({...bookingForm, customerEmail: e.target.value})} className="w-full border border-slate-200 rounded-xl pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-slate-950 transition-all" placeholder="name@domain.com" />
                    </div>
                  </div>
                  <div className="space-y-1">
                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Phone Number</label>
                    <div className="relative">
                      <Phone className="absolute left-3 top-3 w-4 h-4 text-slate-300" />
                      <input required type="tel" value={bookingForm.customerPhone} onChange={(e) => setBookingForm({...bookingForm, customerPhone: e.target.value})} className="w-full border border-slate-200 rounded-xl pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-slate-950 transition-all" placeholder="+260..." />
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4 border-t border-slate-50 pt-4">
                  <div className="space-y-1">
                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Rental Start</label>
                    <input required type="date" min={new Date().toISOString().split('T')[0]} value={bookingForm.startDate} onChange={(e) => setBookingForm({...bookingForm, startDate: e.target.value})} className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-slate-950 transition-all" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Rental End</label>
                    <input required type="date" min={bookingForm.startDate || new Date().toISOString().split('T')[0]} value={bookingForm.endDate} onChange={(e) => setBookingForm({...bookingForm, endDate: e.target.value})} className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-slate-950 transition-all" />
                  </div>
                </div>

                {bookingForm.startDate && bookingForm.endDate && (
                  <div className="bg-slate-50 border border-slate-100 rounded-xl p-4 flex justify-between items-center mt-2">
                    <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Estimated Statement Total:</span>
                    <span className="text-base font-black text-slate-950">{formatCurrency(calculateTotalCost())}</span>
                  </div>
                )}

                <button disabled={isBookingSubmitting} type="submit" className="w-full bg-slate-950 hover:bg-slate-800 text-white font-bold py-3 rounded-xl text-xs tracking-wider uppercase transition-colors flex items-center justify-center gap-2 disabled:opacity-50 mt-2">
                  {isBookingSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : "Confirm Reservation Request"}
                </button>
              </form>
            )}
          </div>
        </div>
      )}

      {/* GLOBAL NAVIGATION RAIL */}
      <nav className="bg-white/80 backdrop-blur-md sticky top-0 z-50 border-b border-slate-100 px-6 lg:px-16 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <img
            src="/logo.png"
            alt="House of Cars Logo"
            className="w-12 h-12 object-contain rounded-full border border-slate-100"
          />
          <div className="flex flex-col">
            <span className="font-black tracking-tight text-base text-slate-950 leading-tight">House of Cars</span>
            <span className="text-[9px] font-bold tracking-widest uppercase text-sky-600 -mt-0.5">Car Rental & Hire</span>
          </div>
        </div>
        <div className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-600">
          <a href="#fleet" className="hover:text-slate-950 transition-colors">Our Fleet</a>
          <a href="#services" className="hover:text-slate-950 transition-colors">Services</a>
          <a href="#why-us" className="hover:text-slate-950 transition-colors">Why House of Cars</a>
        </div>
        <a href="#fleet" className="bg-slate-950 hover:bg-slate-800 text-white px-4 py-2 rounded-lg text-xs font-semibold tracking-wide transition-all">Book Now</a>
      </nav>

      {/* HERO SECTION */}
      <header className="relative bg-white pt-20 pb-24 px-6 lg:px-16 overflow-hidden">
        <div className="max-w-4xl mx-auto text-center space-y-6 relative z-10">
          <div className="inline-flex items-center gap-2 bg-slate-50 border border-slate-200 px-3 py-1 rounded-full text-[11px] font-semibold tracking-wider text-slate-600 uppercase">
            <Star className="w-3 h-3 text-amber-500 fill-amber-500" /> Premium Car Hire Experience
          </div>
          <h1 className="text-4xl lg:text-6xl font-black tracking-tight text-slate-950 leading-tight">
            Flawless execution. <br />
            <span className="text-slate-500 font-medium">Uncompromising fleet standards.</span>
          </h1>
          <p className="text-base text-slate-500 max-w-xl mx-auto font-medium leading-relaxed">
            Select an elite vehicle curated for performance, luxury, and absolute reliability. Zero friction booking.
          </p>
        </div>

        {/* SEARCH FILTER BOX */}
        <div className="max-w-3xl mx-auto mt-12 bg-white border border-slate-200 shadow-xl shadow-slate-200/40 rounded-2xl p-4 grid grid-cols-1 md:grid-cols-3 gap-4 relative z-10">
          <div className="flex items-center gap-3 px-3 py-2 border-b md:border-b-0 md:border-r border-slate-100">
            <MapPin className="w-5 h-5 text-slate-400 shrink-0" />
            <div className="w-full">
              <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Filter Fleet</label>
              <input type="text" placeholder="Search by model or brand..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="w-full bg-transparent text-sm font-semibold focus:outline-none placeholder:text-slate-300 mt-0.5" />
            </div>
          </div>
          <div className="flex items-center gap-3 px-3 py-2 border-b md:border-b-0 md:border-r border-slate-100">
            <Calendar className="w-5 h-5 text-slate-400 shrink-0" />
            <div>
              <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Pickup Date</label>
              <span className="block text-sm font-semibold text-slate-800 mt-0.5 cursor-pointer">On Request</span>
            </div>
          </div>
          <div className="flex items-center justify-between pl-3 gap-4">
            <div className="flex items-center gap-3">
              <Car className="w-5 h-5 text-slate-400 shrink-0" />
              <div>
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Available Assets</label>
                <span className="block text-sm font-bold text-slate-950 mt-0.5">{filteredVehicles.length} Ready</span>
              </div>
            </div>
            <a href="#fleet" className="bg-slate-950 hover:bg-slate-800 text-white p-3 rounded-xl transition-colors">
              <ArrowRight className="w-4 h-4" />
            </a>
          </div>
        </div>
      </header>

      {/* INTERACTIVE MAP HUB SELECTION */}
      <section className="max-w-7xl mx-auto px-6 lg:px-16 py-8">
        <div className="mb-6">
          <h2 className="text-xl font-bold tracking-tight text-slate-900">Select Your Pickup Location</h2>
          <p className="text-xs font-medium text-slate-400 mt-1">Explore our terminal hubs across the region</p>
        </div>
        <MapShowroom />
      </section>

      {/* SHOWROOM CAR GRID */}
      <section id="fleet" className="max-w-7xl mx-auto px-6 lg:px-16 pb-16 space-y-8">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-slate-900">Explore Available Showroom</h2>
          <p className="text-xs font-medium text-slate-400 mt-1">Directly synced with our live operational hubs</p>
        </div>

        {loading ? (
          <div className="py-12 flex flex-col items-center justify-center gap-3">
            <Loader2 className="w-6 h-6 text-slate-950 animate-spin" />
            <p className="text-xs font-semibold text-slate-400 tracking-wider">Sourcing available vehicles...</p>
          </div>
        ) : filteredVehicles.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredVehicles.map((vehicle) => (
              <div key={vehicle.id} className="bg-white border border-slate-200/60 rounded-2xl overflow-hidden hover:shadow-md transition-all flex flex-col justify-between group">
                <div className="p-6 space-y-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="text-[10px] bg-slate-50 border border-slate-200 px-2 py-0.5 rounded font-mono text-slate-500 uppercase">
                        {vehicle.hubName}
                      </span>
                      <h3 className="text-base font-bold text-slate-900 mt-2">
                        {vehicle.make} {vehicle.model}
                      </h3>
                    </div>
                    <div className="text-right">
                      <p className="text-lg font-black text-slate-950">{formatCurrency(vehicle.pricePerDay)}</p>
                      <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-wide">/ day</p>
                    </div>
                  </div>

                  <div className="h-40 bg-slate-50 border border-slate-100 rounded-xl overflow-hidden relative">
                    <img
                      src={vehicle.imageUrl || "/logo.png"}
                      alt={`${vehicle.make} ${vehicle.model}`}
                      className="w-full h-full object-cover"
                    />
                    <div className="absolute bottom-3 left-3 flex items-center gap-1.5 bg-white/90 backdrop-blur-sm border border-slate-200/50 px-2 py-1 rounded-md text-[10px] font-bold text-slate-600">
                      Year: {vehicle.year}
                    </div>
                  </div>
                </div>

                <div className="px-6 pb-6">
                  <button 
                    onClick={() => setSelectedVehicle(vehicle)}
                    className="w-full bg-slate-50 group-hover:bg-slate-950 text-slate-900 group-hover:text-white font-bold py-3 rounded-xl text-xs tracking-wider uppercase border border-slate-200 group-hover:border-slate-950 transition-all flex items-center justify-center gap-2"
                  >
                    Request Booking <ArrowRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-all" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center">
            <p className="text-sm font-medium text-slate-400 italic">No vehicles currently match your selection parameters.</p>
          </div>
        )}
      </section>

      {/* TRUST BENEFITS CONTAINER */}
      <section id="why-us" className="bg-white border-t border-slate-100 py-16 px-6 lg:px-16 grid grid-cols-1 md:grid-cols-3 gap-8 max-w-7xl mx-auto rounded-t-3xl mt-12">
        <div className="space-y-2">
          <div className="w-8 h-8 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-center text-slate-700">
            <ShieldCheck className="w-4 h-4" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">Vetted Mechanical Standards</h4>
          <p className="text-xs font-medium text-slate-400 leading-relaxed">Every asset passes a comprehensive multiline diagnostic checkpoint prior to keys matching hands.</p>
        </div>
        <div className="space-y-2">
          <div className="w-8 h-8 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-center text-slate-700">
            <MapPin className="w-4 h-4" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">Seamless Terminal Handoff</h4>
          <p className="text-xs font-medium text-slate-400 leading-relaxed">Collect directly from key hub coordinates, including major showrooms and international airports.</p>
        </div>
        <div className="space-y-2">
          <div className="w-8 h-8 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-center text-slate-700">
            <Calendar className="w-4 h-4" />
          </div>
          <h4 className="text-sm font-bold text-slate-900">Absolute Pricing Transparency</h4>
          <p className="text-xs font-medium text-slate-400 leading-relaxed">No hidden processing markers. The daily rate specified is exactly what hits your statement.</p>
        </div>
      </section>
    </div>
  );
}