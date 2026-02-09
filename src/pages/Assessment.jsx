"use client";

import { useNavigate } from "react-router-dom";
import { ScanLine, ChevronRight, Activity, ShieldCheck } from "lucide-react";
import { useAlignX } from "../context/AlignXContext";

export default function Assessment() {
  const navigate = useNavigate();
  const { assessmentDatabase } = useAlignX();

  return (
    <div className="min-h-screen pt-28 pb-12 px-4 bg-slate-950 relative overflow-hidden">
      {/* Background Decor */}
      <div className="absolute top-0 left-0 w-[500px] h-[500px] bg-emerald-500/5 rounded-full blur-[120px] pointer-events-none"></div>

      <div className="max-w-7xl mx-auto relative z-10">
        
        {/* Header */}
        <div className="text-center mb-16">
          <h1 className="text-4xl md:text-5xl font-bold text-white mb-6 font-mono tracking-tight">
            AI <span className="text-emerald-400">Diagnostics</span>
          </h1>
          <p className="text-xl text-slate-400 max-w-2xl mx-auto">
            Clinical-grade posture analysis using computer vision. Select a module to begin.
          </p>
        </div>

        {/* Assessment Grid */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
          {assessmentDatabase.map((assess) => (
            <div 
              key={assess.id} 
              className="bg-slate-900/60 border border-white/10 rounded-3xl p-8 hover:border-emerald-500/30 transition-all group backdrop-blur-md flex flex-col"
            >
              <div className="w-14 h-14 bg-slate-800 rounded-2xl flex items-center justify-center mb-6 text-emerald-400 group-hover:scale-110 transition-transform">
                <ScanLine size={28} />
              </div>
              
              <h3 className="text-2xl font-bold text-white mb-3">{assess.name}</h3>
              <p className="text-slate-400 mb-8 flex-grow leading-relaxed text-sm">
                {assess.description}
              </p>

              <button
                onClick={() => navigate(`/perform-assessment/${assess.id}`)}
                className="w-full py-4 bg-slate-800 hover:bg-emerald-600 text-white font-semibold rounded-xl transition-all flex items-center justify-center gap-2 group-hover:shadow-lg"
              >
                Start Scan <ChevronRight size={18} />
              </button>
            </div>
          ))}
        </div>

        {/* Info Strip */}
        <div className="mt-20 p-8 rounded-3xl bg-slate-900/40 border border-white/5 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-emerald-500/10 rounded-full text-emerald-400">
              <ShieldCheck size={24} />
            </div>
            <div>
              <h4 className="text-white font-bold">Privacy First</h4>
              <p className="text-slate-500 text-sm">Video is processed locally and never stored.</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-slate-400 text-sm">
             <Activity size={16} className="text-emerald-500" />
             <span>AI Model v2.4 Active</span>
          </div>
        </div>

      </div>
    </div>
  );
}