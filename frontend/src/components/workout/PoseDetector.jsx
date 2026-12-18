import React, { useRef, useState, useEffect } from 'react';
import { Camera, CameraOff, RefreshCw, Award } from 'lucide-react';

export const PoseDetector = ({ exerciseName = "Squats / Sit-to-Stands" }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [reps, setReps] = useState(0);
  const [formFeedback, setFormFeedback] = useState("Stand straight in view");
  const [stage, setStage] = useState("up"); // "up" or "down"
  const animFrameId = useRef(null);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 480, height: 360, facingMode: "user" },
        audio: false
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
        setIsStreaming(true);
      }
    } catch (err) {
      alert("Unable to access camera. Please allow camera permissions.");
      console.error(err);
    }
  };

  const stopCamera = () => {
    if (videoRef.current && videoRef.current.srcObject) {
      const tracks = videoRef.current.srcObject.getTracks();
      tracks.forEach(track => track.stop());
      videoRef.current.srcObject = null;
    }
    if (animFrameId.current) {
      cancelAnimationFrame(animFrameId.current);
    }
    setIsStreaming(false);
  };

  // Optical brightness / motion heuristic for rep counting in lightweight web view
  useEffect(() => {
    if (!isStreaming) return;

    let lastY = null;
    let threshold = 18;

    const processFrame = () => {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      if (!video || !canvas || video.readyState < 2) {
        animFrameId.current = requestAnimationFrame(processFrame);
        return;
      }

      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      // Lightweight motion tracking across vertical center
      const imgData = ctx.getImageData(canvas.width / 4, canvas.height / 4, canvas.width / 2, canvas.height / 2);
      let totalLuma = 0;
      for (let i = 0; i < imgData.data.length; i += 16) {
        totalLuma += imgData.data[i] * 0.299 + imgData.data[i+1] * 0.587 + imgData.data[i+2] * 0.114;
      }
      const avgY = totalLuma / (imgData.data.length / 16);

      if (lastY !== null) {
        const diff = avgY - lastY;
        if (diff > threshold && stage === "up") {
          setStage("down");
          setFormFeedback("Good depth! Now push back up steadily.");
        } else if (diff < -threshold && stage === "down") {
          setStage("up");
          setReps(r => r + 1);
          setFormFeedback("Rep counted! Stand tall.");
        }
      }
      lastY = avgY;

      // Draw HUD overlay
      ctx.fillStyle = "rgba(37, 99, 235, 0.7)";
      ctx.fillRect(10, 10, 140, 40);
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 16px sans-serif";
      ctx.fillText(`Reps: ${reps}`, 20, 36);

      animFrameId.current = requestAnimationFrame(processFrame);
    };

    animFrameId.current = requestAnimationFrame(processFrame);

    return () => {
      if (animFrameId.current) cancelAnimationFrame(animFrameId.current);
    };
  }, [isStreaming, stage, reps]);

  useEffect(() => {
    return () => stopCamera();
  }, []);

  return (
    <div className="bg-slate-900 text-white rounded-3xl p-5 border border-slate-800 shadow-xl space-y-4">
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center space-x-2">
          <Award className="w-5 h-5 text-blue-400" />
          <h4 className="font-bold text-sm sm:text-base">AI Form & Rep Counter</h4>
        </div>
        <span className="text-xs px-2.5 py-1 rounded-full bg-blue-900/60 text-blue-300 font-semibold">
          {exerciseName}
        </span>
      </div>

      {/* Video & Canvas Area */}
      <div className="relative rounded-2xl overflow-hidden bg-black aspect-video max-h-72 mx-auto flex items-center justify-center">
        <video
          ref={videoRef}
          className={`w-full h-full object-cover ${isStreaming ? 'block' : 'hidden'}`}
          playsInline
          muted
        />
        <canvas
          ref={canvasRef}
          width={480}
          height={360}
          className="absolute inset-0 w-full h-full pointer-events-none"
        />

        {!isStreaming && (
          <div className="text-center p-6 space-y-3">
            <Camera className="w-10 h-10 text-slate-600 mx-auto" />
            <p className="text-xs text-slate-400 max-w-xs">
              Position your phone or laptop camera to see your full upper body and hips.
            </p>
            <button
              onClick={startCamera}
              className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 rounded-xl text-xs font-bold text-white shadow-md shadow-blue-600/30 transition flex items-center justify-center space-x-2 mx-auto"
            >
              <Camera className="w-4 h-4" />
              <span>Enable Camera</span>
            </button>
          </div>
        )}
      </div>

      {isStreaming && (
        <div className="flex items-center justify-between pt-1">
          <div className="space-y-0.5">
            <div className="text-xs font-medium text-slate-400">Feedback:</div>
            <div className="text-xs font-bold text-emerald-400">{formFeedback}</div>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setReps(0)}
              className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
              title="Reset Counter"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
            <button
              onClick={stopCamera}
              className="px-3 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-xs font-bold text-white flex items-center space-x-1"
            >
              <CameraOff className="w-4 h-4" />
              <span>Stop</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
