import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef } from "react";

// Inline pin: Leaflet's default marker images break when bundled.
const PIN = L.divIcon({
  className: "",
  html: '<svg width="40" height="48" viewBox="0 0 40 48"><path d="M20 47C20 47 37 29 37 18A17 17 0 1 0 3 18C3 29 20 47 20 47Z" fill="#1f5c41" stroke="#fff" stroke-width="3"/><circle cx="20" cy="18" r="6" fill="#fff"/></svg>',
  iconSize: [40, 48],
  iconAnchor: [20, 47],
});

interface Props {
  lat: number;
  lon: number;
  label: string;
  onPick: (lat: number, lon: number) => void;
}

/** Tap the map or drag the pin to set a location. */
export default function MapPicker({ lat, lon, label, onPick }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const marker = useRef<L.Marker | null>(null);
  const pick = useRef(onPick);
  pick.current = onPick;

  useEffect(() => {
    const m = L.map(box.current!).setView([lat, lon], 11);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      // OpenStreetMap blocks tiles sent without a Referer, and the site sends none
      // (vercel.json). "origin" sends only the site address, never the private farm link.
      referrerPolicy: "origin",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(m);
    const pin = L.marker([lat, lon], { draggable: true, icon: PIN, alt: label, title: label }).addTo(m);
    const send = (p: L.LatLng) => {
      const w = p.wrap();
      pick.current(w.lat, w.lng);
    };
    m.on("click", (e) => send(e.latlng));
    pin.on("dragend", () => send(pin.getLatLng()));
    map.current = m;
    marker.current = pin;
    return () => {
      m.remove();
      map.current = null;
      marker.current = null;
    };
    // Created once; later position changes are handled below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    marker.current?.setLatLng([lat, lon]);
    if (map.current && !map.current.getBounds().contains([lat, lon])) map.current.setView([lat, lon]);
  }, [lat, lon]);

  // isolate: keeps Leaflet's high z-indexes below the app's own bars.
  return <div ref={box} dir="ltr" role="application" aria-label={label} className="isolate h-80 w-full rounded-2xl border-2 border-stone-300" />;
}
