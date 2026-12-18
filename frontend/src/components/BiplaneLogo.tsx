"use client";

import React from "react";

interface BiplaneLogoProps {
  className?: string;
}

/**
 * Vintage emerald & warm-ivory biplane mark inspired by the AdFlight brand sheet.
 */
export function BiplaneLogo({ className = "w-36 h-20" }: BiplaneLogoProps) {
  return (
    <svg
      viewBox="0 0 220 115"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="AdFlight Vintage Biplane Emblem"
    >
      {/* Tail fin */}
      <path
        d="M28 54L12 36L28 33L42 48L28 54Z"
        fill="#137A4B"
        stroke="#F8F6F0"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <path d="M18 44L34 44" stroke="#F8F6F0" strokeWidth="1.6" />

      {/* Rear horizontal stabilizer */}
      <path
        d="M16 54L46 50L44 57L14 59L16 54Z"
        fill="#F8F6F0"
        stroke="#063B23"
        strokeWidth="1.5"
      />

      {/* Fuselage body */}
      <path
        d="M34 51C62 46 112 42 152 44C162 45 170 50 172 58C173 66 166 74 154 76C116 79 68 72 34 61C28 59 28 53 34 51Z"
        fill="#0A5C36"
        stroke="#F8F6F0"
        strokeWidth="2.2"
      />
      {/* Ivory racing stripe on fuselage */}
      <path
        d="M39 58C75 58 118 57 156 59"
        stroke="#F8F6F0"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      {/* Cockpit cutout */}
      <path
        d="M90 45C94 39 104 39 108 44"
        stroke="#F8F6F0"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <circle cx="99" cy="43" r="4" fill="#1C2421" stroke="#F8F6F0" strokeWidth="1.4" />

      {/* Lower wing */}
      <path
        d="M68 70L156 64L168 74L78 81L68 70Z"
        fill="#137A4B"
        stroke="#F8F6F0"
        strokeWidth="2"
        strokeLinejoin="round"
      />

      {/* Wing struts */}
      <line x1="92" y1="30" x2="88" y2="71" stroke="#F8F6F0" strokeWidth="2.2" />
      <line x1="138" y1="26" x2="134" y2="66" stroke="#F8F6F0" strokeWidth="2.2" />
      <line x1="92" y1="32" x2="134" y2="65" stroke="#F8F6F0" strokeOpacity="0.45" strokeWidth="1.2" />
      <line x1="138" y1="28" x2="89" y2="70" stroke="#F8F6F0" strokeOpacity="0.45" strokeWidth="1.2" />

      {/* Upper wing */}
      <path
        d="M44 26C86 18 142 15 190 22C194 23 195 28 190 30C144 33 90 36 46 37C40 37 39 27 44 26Z"
        fill="#F8F6F0"
        stroke="#063B23"
        strokeWidth="1.8"
      />
      <path
        d="M52 29C96 24 142 22 184 25"
        stroke="#0A5C36"
        strokeWidth="2.5"
        strokeLinecap="round"
      />

      {/* Engine cowling & radial nose */}
      <ellipse
        cx="166"
        cy="60"
        rx="11"
        ry="15"
        fill="#1C2421"
        stroke="#F8F6F0"
        strokeWidth="2.2"
      />
      <ellipse cx="169" cy="60" rx="5" ry="7" fill="#F8F6F0" />
      <circle cx="171" cy="60" r="2.5" fill="#0A5C36" />

      {/* Spinning propeller blades */}
      <path
        d="M174 28C178 28 179 44 176 58C173 44 171 28 174 28Z"
        fill="#F8F6F0"
        fillOpacity="0.92"
      />
      <path
        d="M174 94C178 94 179 77 176 63C173 77 171 94 174 94Z"
        fill="#F8F6F0"
        fillOpacity="0.92"
      />
      <ellipse
        cx="175"
        cy="61"
        rx="8"
        ry="34"
        stroke="#F8F6F0"
        strokeOpacity="0.28"
        strokeDasharray="4 4"
        strokeWidth="1.5"
      />

      {/* Landing gear & wheels */}
      <line x1="126" y1="74" x2="119" y2="95" stroke="#F8F6F0" strokeWidth="2.2" />
      <line x1="145" y1="74" x2="148" y2="95" stroke="#F8F6F0" strokeWidth="2.2" />
      <line x1="119" y1="95" x2="148" y2="95" stroke="#F8F6F0" strokeWidth="2" />
      <circle cx="119" cy="96" r="7.5" fill="#1C2421" stroke="#F8F6F0" strokeWidth="2.2" />
      <circle cx="119" cy="96" r="2.5" fill="#F8F6F0" />
      <circle cx="148" cy="96" r="7.5" fill="#1C2421" stroke="#F8F6F0" strokeWidth="2.2" />
      <circle cx="148" cy="96" r="2.5" fill="#F8F6F0" />
    </svg>
  );
}
