"use client";

import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import { MapPin } from "lucide-react";
import "leaflet/dist/leaflet.css";
import L from "leaflet";

// Fix Leaflet's default marker icon glitch in Next.js
const customIcon = new L.DivIcon({
  html: `<div class="bg-slate-950 text-white p-2 rounded-full shadow-lg border border-white animate-bounce">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/></svg>
         </div>`,
  className: "custom-marker",
  iconSize: [32, 32],
  iconAnchor: [16, 32],
});

function ChangeMapView({ center }: { center: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center, 13);
  }, [center, map]);
  return null;
}

export default function MapShowroom() {
  const [stations, setStations] = useState<any[]>([]);
  const [activeCenter, setActiveCenter] = useState<[number, number]>([-15.4167, 28.2833]); // Default map center
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("http://localhost:3001/api/stations") 
      .then((res) => res.json())
      .then((data) => {
        const mappedStations = data.filter((s: any) => s.latitude && s.longitude);
        setStations(mappedStations);
        if (mappedStations.length > 0) {
          setActiveCenter([mappedStations[0].latitude, mappedStations[0].longitude]);
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="h-[500px] bg-slate-100 rounded-2xl flex items-center justify-center text-xs font-bold text-slate-400">Loading Map Core Vectors...</div>;
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
      <div className="space-y-3 h-[500px] overflow-y-auto pr-2">
        <h3 className="text-sm font-black uppercase tracking-wider text-slate-400 px-2">Terminal Stations</h3>
        {stations.map((station) => (
          <button
            key={station.id}
            onClick={() => setActiveCenter([station.latitude, station.longitude])}
            className={`w-full text-left p-4 rounded-xl border transition-all flex flex-col gap-1 ${
              activeCenter[0] === station.latitude && activeCenter[1] === station.longitude
                ? "border-slate-950 bg-slate-50 shadow-sm"
                : "border-slate-100 hover:border-slate-300"
            }`}
          >
            <span className="text-xs font-bold text-slate-900">{station.name}</span>
            <span className="text-[11px] text-slate-500 flex items-center gap-1"><MapPin className="w-3 h-3 text-slate-400" /> {station.address}</span>
            <span className="text-[10px] font-bold text-sky-600 mt-2 bg-sky-50 px-2 py-0.5 rounded-md w-fit">
              {station._count?.vehicles || 0} Cars Available
            </span>
          </button>
        ))}
      </div>

      <div className="lg:col-span-2 h-[500px] rounded-xl overflow-hidden border border-slate-100 relative z-10">
        <MapContainer center={activeCenter} zoom={13} style={{ height: "100%", width: "100%" }} zoomControl={false}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png" 
          />
          <ChangeMapView center={activeCenter} />
          
          {stations.map((station) => (
            <Marker key={station.id} position={[station.latitude, station.longitude]} icon={customIcon}>
              <Popup>
                <div className="p-1 font-sans">
                  <h4 className="font-bold text-xs text-slate-900 leading-tight">{station.name}</h4>
                  <p className="text-[10px] text-slate-500 my-1">{station.address}</p>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
