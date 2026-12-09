import React from 'react';
import { ShieldCheck, CheckCircle2, Globe2, Award, FileCheck, Layers } from '@/components/ui/icons';

const TrustBar = () => {
  const items = [
    { label: "GHG Protocol Corporate Standard", badge: "METHOD", icon: ShieldCheck },
    { label: "No default grid factor: cited, approved factors only", badge: "POLICY", icon: CheckCircle2 },
    { label: "IPCC 2006 defaults, cited by table and page", badge: "SOURCES", icon: Globe2 },
    { label: "Author and approver are always different people", badge: "CONTROL", icon: Award },
    { label: "Not externally assured until a verifier signs", badge: "AUDIT", icon: FileCheck },
    { label: "97% Instant Settlement Rail", badge: "LIQUIDITY", icon: Layers }
  ];

  // [COMMENTED OUT FOR PERSONAL REFERENCE — 3x array caused a seam jump because .marquee-track translates -50% (expects 2x loop)]
  // const duplicatedItems = [...items, ...items, ...items];
  const duplicatedItems = [...items, ...items];

  return (
    <div className="w-full bg-bg-canvas border-y border-white/[0.08] relative overflow-hidden py-3.5 z-20">
      {/* Edge gradient fade masks */}
      <div className="absolute left-0 top-0 bottom-0 w-24 bg-gradient-to-r from-bg-canvas to-transparent z-10 pointer-events-none"></div>
      <div className="absolute right-0 top-0 bottom-0 w-24 bg-gradient-to-l from-bg-canvas to-transparent z-10 pointer-events-none"></div>

      <div className="flex whitespace-nowrap marquee-track min-w-max items-center">
        {duplicatedItems.map((item, index) => {
          const IconComponent = item.icon;
          return (
            <div key={index} className="flex items-center space-x-3 px-6">
              <div className="flex items-center space-x-2 bg-white/[0.03] hover:bg-white/[0.06] border border-white/[0.08] hover:border-emerald/30 rounded-full px-3.5 py-1 transition-colors">
                <IconComponent size={13} className="text-emerald shrink-0" />
                <span className="font-mono text-xs text-white/90 tracking-wide font-medium">
                  {item.label}
                </span>
                <span className="bg-emerald/10 text-emerald text-[9px] font-mono px-1.5 py-0.2 rounded border border-emerald/20 font-bold">
                  {item.badge}
                </span>
              </div>
              <span className="text-emerald/40 text-sm font-bold">·</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default TrustBar;

