"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Camera, RefreshCw, Check, X, Upload, AlertCircle } from "lucide-react";

interface CameraCaptureModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCapture: (file: File) => void;
  onFallbackChooseFile: () => void;
}

export function CameraCaptureModal({
  isOpen,
  onClose,
  onCapture,
  onFallbackChooseFile,
}: CameraCaptureModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const cancelledRef = useRef(false);
  const requestIdRef = useRef(0);

  const attachVideoRef = useCallback((el: HTMLVideoElement | null) => {
    videoRef.current = el;
    if (el && streamRef.current && el.srcObject !== streamRef.current) {
      el.srcObject = streamRef.current;
      Promise.resolve(el.play()).catch(() => {});
    }
  }, []);

  const [capturedUrl, setCapturedUrl] = useState<string | null>(null);
  const [capturedBlob, setCapturedBlob] = useState<Blob | null>(null);
  const [starting, setStarting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string>("");

  const stopStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => {
        try {
          track.stop();
        } catch {
          // Ignore track stop errors during cleanup
        }
      });
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const clearPreview = useCallback(() => {
    setCapturedUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
    setCapturedBlob(null);
  }, []);

  const startCamera = useCallback(async () => {
    const requestId = ++requestIdRef.current;
    stopStream();
    clearPreview();
    setErrorMsg("");

    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices ||
      typeof navigator.mediaDevices.getUserMedia !== "function"
    ) {
      setErrorMsg(
        "Camera access is not supported in this browser or requires a secure (HTTPS/localhost) connection. Please use Choose File instead."
      );
      return;
    }

    setStarting(true);
    try {
      let stream: MediaStream;
      try {
        // Prefer rear-facing camera on mobile devices; fallback to any available webcam
        stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: "environment" },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
          audio: false,
        });
      } catch (constraintErr) {
        const name = (constraintErr as DOMException)?.name;
        if (name === "NotAllowedError" || name === "PermissionDeniedError") {
          throw constraintErr;
        }
        stream = await navigator.mediaDevices.getUserMedia({
          video: true,
          audio: false,
        });
      }

      if (cancelledRef.current || requestId !== requestIdRef.current) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }

      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await Promise.resolve(videoRef.current.play()).catch(() => {});
      }
    } catch (err) {
      if (cancelledRef.current || requestId !== requestIdRef.current) {
        return;
      }
      const domErr = err as DOMException;
      const name = domErr?.name || "UnknownError";
      const message = domErr?.message || String(err || "");
      console.error("Camera error name:", name);
      console.error("Camera error message:", message);

      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setErrorMsg(
          `Camera permission was denied (${name}: ${message}). Please allow camera access in your browser settings and try again, or use Choose File.`
        );
      } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
        setErrorMsg("No camera was detected on this device. Please use Choose File to upload an invoice or receipt.");
      } else if (name === "NotReadableError" || name === "TrackStartError") {
        setErrorMsg("The camera is currently in use by another application. Close it and try again, or use Choose File.");
      } else {
        setErrorMsg(`Unable to access the camera (${name}: ${message}). Please use Choose File instead.`);
      }
    } finally {
      if (requestId === requestIdRef.current) {
        setStarting(false);
      }
    }
  }, [clearPreview, stopStream]);

  useEffect(() => {
    if (isOpen) {
      cancelledRef.current = false;
      startCamera();
    } else {
      cancelledRef.current = true;
      stopStream();
      clearPreview();
      setErrorMsg("");
    }
    return () => {
      cancelledRef.current = true;
      stopStream();
      clearPreview();
    };
  }, [isOpen, startCamera, stopStream, clearPreview]);

  function handleCapture() {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) {
      setErrorMsg("Camera preview is not ready yet. Please wait a moment and try again.");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      setErrorMsg("Could not capture image from camera. Please use Choose File instead.");
      return;
    }

    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    // Stop live camera immediately after capturing the frame
    stopStream();

    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setErrorMsg("Failed to encode captured photograph. Please retake or use Choose File.");
          return;
        }
        const url = URL.createObjectURL(blob);
        setCapturedBlob(blob);
        setCapturedUrl(url);
      },
      "image/jpeg",
      0.92
    );
  }

  function handleUsePhoto() {
    if (!capturedBlob) return;
    const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
    const file = new File([capturedBlob], `invoice-photo-${timestamp}.jpg`, {
      type: "image/jpeg",
      lastModified: Date.now(),
    });
    stopStream();
    clearPreview();
    onCapture(file);
    onClose();
  }

  function handleClose() {
    cancelledRef.current = true;
    stopStream();
    clearPreview();
    onClose();
  }

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/75 flex items-center justify-center p-2 sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="camera-modal-title"
    >
      <div className="bg-white border border-slate-400 rounded shadow-lg w-full max-w-xl overflow-hidden flex flex-col max-h-[95vh]">
        <div className="bg-[#003366] text-white px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Camera className="w-4 h-4" aria-hidden="true" />
            <h3 id="camera-modal-title">Capture Invoice / Receipt</h3>
          </div>
          <button
            type="button"
            onClick={handleClose}
            aria-label="Close camera"
            className="p-1.5 rounded hover:bg-[#0b2545] text-slate-200 hover:text-white focus-visible:outline-2 focus-visible:outline-amber-300"
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>

        <div className="p-4 space-y-4 overflow-y-auto">
          {errorMsg ? (
            <div role="alert" className="bg-red-50 border border-red-200 rounded p-4 text-xs sm:text-sm text-red-800 space-y-3">
              <div className="flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-red-700 shrink-0 mt-0.5" aria-hidden="true" />
                <p>{errorMsg}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => startCamera()}
                  className="min-h-[40px] px-3 py-2 bg-white border border-slate-300 hover:bg-slate-100 text-slate-800 rounded text-xs font-medium"
                >
                  Try Camera Again
                </button>
                <button
                  type="button"
                  onClick={() => {
                    handleClose();
                    onFallbackChooseFile();
                  }}
                  className="min-h-[40px] inline-flex items-center gap-1.5 px-3 py-2 bg-[#0b2545] hover:bg-[#133560] text-white rounded text-xs font-semibold"
                >
                  <Upload className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Choose File Instead</span>
                </button>
              </div>
            </div>
          ) : capturedUrl ? (
            <div className="space-y-3">
              <div className="text-xs font-medium text-slate-700">
                Inspect your captured photograph. Ensure all corners and text are clear before using it.
              </div>
              <div className="bg-slate-900 rounded border border-slate-300 overflow-hidden flex items-center justify-center max-h-[60vh]">
                <img
                  src={capturedUrl}
                  alt="Captured invoice preview"
                  className="max-h-[60vh] w-auto object-contain"
                />
              </div>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="relative bg-slate-900 rounded border border-slate-300 overflow-hidden flex items-center justify-center min-h-[280px] sm:min-h-[340px]">
                <video
                  ref={attachVideoRef}
                  autoPlay
                  playsInline
                  muted
                  className="w-full max-h-[60vh] object-contain"
                />
                {starting && (
                  <div className="absolute inset-0 flex items-center justify-center bg-slate-900/70 text-white text-xs sm:text-sm">
                    Starting camera...
                  </div>
                )}
              </div>
              <p className="text-xs text-slate-600">
                Position the entire invoice inside the frame under good lighting, then tap Capture.
              </p>
            </div>
          )}
        </div>

        <div className="bg-slate-100 border-t border-slate-300 px-4 py-3 flex flex-wrap items-center justify-end gap-2">
          <button
            type="button"
            onClick={handleClose}
            className="min-h-[44px] px-4 py-2 bg-white border border-slate-300 hover:bg-slate-200 text-slate-800 text-sm font-medium rounded"
          >
            Cancel
          </button>

          {!errorMsg && !capturedUrl && (
            <button
              type="button"
              onClick={handleCapture}
              disabled={starting}
              className="min-h-[44px] inline-flex items-center gap-2 px-5 py-2 bg-[#0b2545] hover:bg-[#133560] text-white text-sm font-semibold rounded disabled:opacity-50"
            >
              <Camera className="w-4 h-4" aria-hidden="true" />
              <span>Capture</span>
            </button>
          )}

          {capturedUrl && (
            <>
              <button
                type="button"
                onClick={startCamera}
                className="min-h-[44px] inline-flex items-center gap-1.5 px-4 py-2 bg-white border border-slate-300 hover:bg-slate-200 text-slate-800 text-sm font-medium rounded"
              >
                <RefreshCw className="w-4 h-4" aria-hidden="true" />
                <span>Retake Photo</span>
              </button>
              <button
                type="button"
                onClick={handleUsePhoto}
                className="min-h-[44px] inline-flex items-center gap-1.5 px-5 py-2 bg-[#0b2545] hover:bg-[#133560] text-white text-sm font-semibold rounded"
              >
                <Check className="w-4 h-4" aria-hidden="true" />
                <span>Use Photo</span>
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
