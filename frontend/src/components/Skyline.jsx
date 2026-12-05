import React from 'react'

/* Office towers flanking the product card. A business district, drawn in greys,
   standing in for the rocks in the reference. Left light, right side faces darker. */
const D = 34   // depth of the side face
const R = 14   // how much the side face rises
const BASE = 560

const TOWERS = [
  { x: 20,   w: 150, h: 280, z: 1 },
  { x: 150,  w: 190, h: 430, z: 2 },
  { x: 320,  w: 130, h: 230, z: 3 },
  { x: 1170, w: 130, h: 250, z: 1 },
  { x: 1280, w: 200, h: 450, z: 2 },
  { x: 1460, w: 140, h: 300, z: 3 },
]

/* Pick a handful of windows (on the same 24x18 grid as the glass pattern) to light up. */
function litWindows(x, w, top, seed) {
  const out = []
  const c0 = Math.ceil((x - 3) / 24), c1 = Math.floor((x + w - 21) / 24)
  const r0 = Math.ceil((top - 4) / 18), r1 = Math.floor((BASE - 24) / 18)
  let n = seed * 9301 + 49297
  for (let r = r0; r <= r1; r++) {
    for (let c = c0; c <= c1; c++) {
      n = (n * 9301 + 49297) % 233280
      if (n / 233280 < 0.045) out.push({ x: 3 + 24 * c, y: 4 + 18 * r, d: (n % 70) / 10, dur: 5 + (n % 40) / 10 })
    }
  }
  return out
}

function Tower({ x, w, h, i, z }) {
  const top = BASE - h
  return (
    /* outer group: pointer parallax (nearer towers move more); inner group: entrance */
    <g style={{ transform: `translateX(calc(var(--mx, 0) * ${-5 * z}px))`, transition: 'transform .5s ease-out' }}>
    <g className="tower" style={{ animationDelay: `${i * 0.12}s` }}>
      {/* front face */}
      <rect x={x} y={top} width={w} height={h} fill="url(#front)" />
      <rect x={x} y={top} width={w} height={h} fill="url(#glass)" />
      {/* side face */}
      <polygon points={`${x + w},${top} ${x + w + D},${top - R} ${x + w + D},${BASE - R} ${x + w},${BASE}`} fill="url(#side)" />
      <polygon points={`${x + w},${top} ${x + w + D},${top - R} ${x + w + D},${BASE - R} ${x + w},${BASE}`} fill="url(#glassDark)" />
      {/* roof */}
      <polygon points={`${x},${top} ${x + D},${top - R} ${x + w + D},${top - R} ${x + w},${top}`} fill="#FFFFFF" opacity=".9" />
      {/* a plant room on the roof of the taller ones */}
      {h > 400 && <rect x={x + w * 0.3} y={top - 26} width={w * 0.4} height="26" fill="url(#front)" />}
      {h > 400 && <line x1={x + w * 0.5} y1={top - 26} x2={x + w * 0.5} y2={top - 62} stroke="#9A9A96" strokeWidth="2" />}
      {litWindows(x, w, top, i + 3).map((l, k) => (
        <rect key={k} className="lit" x={l.x} y={l.y} width="18" height="9" rx="1" fill="#FFE9A6" style={{ animationDelay: `${l.d}s`, animationDuration: `${l.dur}s` }} />
      ))}
    </g>
    </g>
  )
}

export default function Skyline() {
  return (
    <svg viewBox={`0 0 1620 ${BASE}`} preserveAspectRatio="xMidYMax slice" className="absolute inset-0 h-full w-full" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="front" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F6F6F3" />
          <stop offset=".55" stopColor="#D2D2CD" />
          <stop offset="1" stopColor="#B6B6B1" />
        </linearGradient>
        <linearGradient id="side" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#A9A9A4" />
          <stop offset="1" stopColor="#7E7E7A" />
        </linearGradient>
        <pattern id="glass" width="24" height="18" patternUnits="userSpaceOnUse">
          <rect x="3" y="4" width="18" height="9" rx="1" fill="#FFFFFF" opacity=".55" />
        </pattern>
        <pattern id="glassDark" width="24" height="18" patternUnits="userSpaceOnUse">
          <rect x="3" y="4" width="18" height="9" rx="1" fill="#FFFFFF" opacity=".16" />
        </pattern>
        <linearGradient id="mist" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F2F2EF" stopOpacity="0" />
          <stop offset="1" stopColor="#F2F2EF" stopOpacity=".95" />
        </linearGradient>
      </defs>
      {TOWERS.map((t, i) => <Tower key={i} {...t} i={i} />)}
      {/* ground mist so the towers sit in haze */}
      <rect x="0" y={BASE - 180} width="1620" height="180" fill="url(#mist)" />
    </svg>
  )
}
