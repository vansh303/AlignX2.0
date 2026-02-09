"use client";

import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, Play, Pause, Activity, AlertCircle, Scan } from "lucide-react";
import ReactPlayer from "react-player";
import { useAlignX } from "../context/AlignXContext";

export default function PerformAssessment() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { getAssessmentById } = useAlignX();
  
  const [assessment, setAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isStarted, setIsStarted] = useState(false);
  const [cameraError, setCameraError] = useState(false);

  useEffect(() => {
    const found = getAssessmentById(id);
    if (found) setAssessment(found);
    setLoading(false);
  }, [id, getAssessmentById]);

  const handleToggleSession = () => {
    setIsStarted(!isStarted);
    if (!isStarted) setCameraError(false);
  };

  if (loading) return <div className="min-h-screen bg-slate-950 flex items-center justify-center text-white">Loading Module...</div>;
  
  if (!assessment) return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center text-white gap-4">
        <h2 className="text-xl text-red-400">Assessment Not Found</h2>
        <button onClick={() => navigate("/assessment")} className="px-4 py-2 bg-slate-800 rounded">Return to Menu</button>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-950 pt-24 pb-12 px-4">
      <div className="max-w-7xl mx-auto">
        
        {/* Header */}
        <div className="flex items-center gap-4 mb-8">
          <button 
            onClick={() => navigate("/assessment")} 
            className="p-3 bg-slate-900 rounded-full text-slate-400 hover:text-white border border-white/10"
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-white">{assessment.name}</h1>
            <p className="text-emerald-400 text-sm font-medium flex items-center gap-2">
              <Scan size={14} /> Diagnostic Mode
            </p>
          </div>
        </div>

        {/* Dual Screen Interface */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          
          {/* LEFT: Demo Video */}
          <div className="flex flex-col">
            <h3 className="text-white font-semibold mb-2 flex items-center gap-2">
                <Play size={16} className="text-cyan-400" /> Protocol Demo
            </h3>
            <div className="aspect-video bg-black rounded-2xl overflow-hidden border border-white/10 shadow-2xl relative">
              <ReactPlayer
                url={assessment.video}
                width="100%"
                height="100%"
                playing={isStarted}
                controls={true}
              />
              {!isStarted && (
                <div className="absolute inset-0 bg-black/60 flex items-center justify-center backdrop-blur-sm z-10">
                    <p className="text-slate-300 font-mono text-sm">Press Start to Begin Scan</p>
                </div>
              )}
            </div>
          </div>

          {/* RIGHT: Live Camera */}
          <div className="flex flex-col">
            <div className="flex justify-between items-center mb-2">
                 <h3 className="text-white font-semibold flex items-center gap-2">
                    <Activity size={16} className="text-emerald-500" /> Live Sensor Feed
                 </h3>
                 {isStarted && <span className="text-xs text-emerald-500 font-bold animate-pulse">● ACTIVE</span>}
            </div>
            
            <div className="aspect-video bg-black rounded-2xl overflow-hidden border border-white/10 shadow-2xl relative flex items-center justify-center">
              {isStarted ? (
                <>
                    <img 
                        src="http://127.0.0.1:5000/video_feed"
                        alt="Live Stream"
                        className="w-full h-full object-cover transform scale-x-[-1]"
                        onError={() => setCameraError(true)}
                    />
                    {cameraError && (
                        <div className="absolute inset-0 bg-slate-900 flex flex-col items-center justify-center p-6 text-center z-20">
                            <AlertCircle className="text-red-500 mb-2" size={40} />
                            <p className="text-white font-bold">Sensor Connection Failed</p>
                            <p className="text-slate-400 text-sm mt-1">Check Python Backend (Port 5000)</p>
                        </div>
                    )}
                    
                    {/* Overlay */}
                    <div className="absolute top-4 left-4 bg-black/70 px-3 py-1 rounded border border-white/10 backdrop-blur text-xs text-emerald-400 font-mono">
                        AI_SCANNING...
                    </div>
                </>
              ) : (
                <div className="text-center p-6 text-slate-500">
                    <Scan size={32} className="mx-auto mb-4" />
                    <p className="font-medium">System Standby</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Start Button */}
        <div className="max-w-xl mx-auto mb-12">
          <button 
            onClick={handleToggleSession}
            className={`w-full py-4 rounded-xl font-bold text-lg flex items-center justify-center gap-3 transition-all shadow-lg ${
              isStarted 
                ? "bg-slate-800 text-red-400 border border-red-500/20 hover:bg-slate-700"
                : "bg-emerald-500 text-slate-950 hover:bg-emerald-400 hover:shadow-emerald-500/25"
            }`}
          >
            {isStarted ? (
              <>
                <Pause fill="currentColor" /> Stop Assessment
              </>
            ) : (
              <>
                <Play fill="currentColor" /> Start Assessment
              </>
            )}
          </button>
        </div>

        {/* Instructions */}
        <div className="bg-slate-900/40 border border-white/5 rounded-3xl p-6 md:p-8 backdrop-blur-sm">
          <h3 className="text-xl font-bold text-white mb-6 border-b border-white/10 pb-4">Assessment Protocol</h3>
          <div className="grid md:grid-cols-2 gap-y-6 gap-x-12">
            {assessment.instructions.map((step, idx) => (
              <div key={idx} className="flex gap-4 items-start">
                <div className="flex-shrink-0 w-8 h-8 bg-slate-800 rounded-full flex items-center justify-center text-emerald-400 font-bold text-sm border border-white/10">
                  {idx + 1}
                </div>
                <p className="text-slate-300 leading-relaxed pt-1">
                  {step}
                </p>
              </div>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
}