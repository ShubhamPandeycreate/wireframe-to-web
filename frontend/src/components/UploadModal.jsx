import React, { useState, useRef, useEffect } from 'react';
import { X, Upload, Camera, RefreshCw, CheckCircle2, Image as ImageIcon } from 'lucide-react';
import { downscaleDataUrl, enhanceWireframePhoto } from '../lib/image';

export default function UploadModal({ isOpen, onClose, onSelectImage }) {
  const [activeTab, setActiveTab] = useState('upload'); // 'upload' | 'camera'
  const [previewImage, setPreviewImage] = useState(null);
  const [originalImage, setOriginalImage] = useState(null);
  const [useCleaned, setUseCleaned] = useState(true);
  const [cleanup, setCleanup] = useState(null); // { pageDetected, failed } once done
  const [isCleaning, setIsCleaning] = useState(false);
  const cleanedImageRef = useRef(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState(null);

  const videoRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const fileInputRef = useRef(null);

  // Stop camera stream on unmount or tab change
  const stopCamera = () => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    setCameraActive(false);
  };

  useEffect(() => {
    if (!isOpen || activeTab !== 'camera') {
      stopCamera();
    } else if (isOpen && activeTab === 'camera') {
      startCamera();
    }
    return () => stopCamera();
  }, [isOpen, activeTab]);

  const startCamera = async () => {
    setCameraError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'environment' },
      });
      mediaStreamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      }
      setCameraActive(true);
    } catch (err) {
      console.error('Camera access error:', err);
      setCameraError('Could not access camera. Please allow camera permissions in browser.');
      setCameraActive(false);
    }
  };

  /**
   * Every source lands here: keep the original, then run the photo through the
   * backend's flatten-and-clean pass. Detail matters to the page detector, so
   * the image is only capped at 2000px rather than the usual 1024.
   */
  const acceptImage = async (dataUrl) => {
    const sized = await downscaleDataUrl(dataUrl, 2000);
    setOriginalImage(sized);
    setPreviewImage(sized);
    setUseCleaned(true);
    setIsCleaning(true);
    const result = await enhanceWireframePhoto(sized);
    cleanedImageRef.current = result.image;
    setCleanup({ pageDetected: result.pageDetected, failed: result.failed });
    setPreviewImage(result.image);
    setIsCleaning(false);
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video) return;

    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 1024;
    canvas.height = video.videoHeight || 1024;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    acceptImage(canvas.toDataURL('image/png'));
    stopCamera();
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => acceptImage(event.target.result);
    reader.readAsDataURL(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => acceptImage(event.target.result);
    reader.readAsDataURL(file);
  };

  const handleConfirm = () => {
    if (!previewImage) return;
    // The photo as shot goes along too, so the pipeline view can show the
    // stages that were applied to it rather than only their result.
    onSelectImage(previewImage, originalImage || previewImage);
    handleClose();
  };

  const resetPreview = () => {
    cleanedImageRef.current = null;
    setPreviewImage(null);
    setOriginalImage(null);
    setCleanup(null);
    setIsCleaning(false);
  };

  const handleClose = () => {
    stopCamera();
    resetPreview();
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg overflow-hidden shadow-2xl flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-indigo-600/20 text-indigo-400 rounded-lg">
              <Upload className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-100">Ingest Paper Wireframe</h3>
              <p className="text-[11px] text-slate-400">Upload a photo or capture paper sketch via webcam</p>
            </div>
          </div>
          <button
            onClick={handleClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Switcher */}
        <div className="flex border-b border-slate-800 bg-slate-950/50 p-1">
          <button
            onClick={() => { setActiveTab('upload'); resetPreview(); }}
            className={`flex-1 py-2 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition ${
              activeTab === 'upload' ? 'bg-slate-800 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <ImageIcon className="w-4 h-4" />
            <span>Upload Photo</span>
          </button>
          <button
            onClick={() => { setActiveTab('camera'); resetPreview(); }}
            className={`flex-1 py-2 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition ${
              activeTab === 'camera' ? 'bg-slate-800 text-white shadow-sm' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Camera className="w-4 h-4" />
            <span>Webcam Capture</span>
          </button>
        </div>

        {/* Body */}
        <div className="p-6 flex flex-col items-center justify-center min-h-[300px]">
          {previewImage ? (
            <div className="w-full flex flex-col items-center gap-4">
              <div className="relative max-h-64 rounded-xl overflow-hidden border border-slate-700 bg-black">
                <img src={previewImage} alt="Wireframe Preview" className="max-h-64 object-contain" />
                {isCleaning && (
                  <div className="absolute inset-0 bg-slate-950/70 flex items-center justify-center gap-2 text-xs font-semibold text-indigo-300">
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Flattening the page...</span>
                  </div>
                )}
              </div>

              {/* Cleanup result and the escape hatch back to the raw photo */}
              {cleanup && (
                <div className="w-full flex items-center justify-between gap-3 text-[11px]">
                  <span className={cleanup.failed ? 'text-amber-400' : 'text-slate-400'}>
                    {cleanup.failed
                      ? 'Cleanup unavailable - using the original photo.'
                      : cleanup.pageDetected
                      ? 'Page detected: flattened to a rectangle and cleaned.'
                      : 'No page outline found - cleaned without flattening.'}
                  </span>
                  {!cleanup.failed && (
                    <button
                      onClick={() => {
                        const next = !useCleaned;
                        setUseCleaned(next);
                        setPreviewImage(next ? cleanedImageRef.current : originalImage);
                      }}
                      className="shrink-0 px-2 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
                    >
                      {useCleaned ? 'Show original' : 'Show cleaned'}
                    </button>
                  )}
                </div>
              )}

              <button
                onClick={() => { resetPreview(); if (activeTab === 'camera') startCamera(); }}
                className="text-xs text-rose-400 hover:text-rose-300 flex items-center gap-1"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Retake / Choose Another Image</span>
              </button>
            </div>
          ) : activeTab === 'upload' ? (
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className="w-full border-2 border-dashed border-slate-700 hover:border-indigo-500 rounded-xl p-8 flex flex-col items-center justify-center text-center cursor-pointer transition bg-slate-950/40 hover:bg-slate-950/80"
            >
              <Upload className="w-10 h-10 text-slate-500 mb-3" />
              <p className="text-xs font-semibold text-slate-200">
                Click to upload or drag & drop paper drawing
              </p>
              <p className="text-[11px] text-slate-500 mt-1">PNG, JPG, or WEBP up to 10MB</p>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleFileChange}
                className="hidden"
              />
            </div>
          ) : (
            <div className="w-full flex flex-col items-center gap-3">
              {cameraError ? (
                <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs rounded-xl text-center">
                  {cameraError}
                </div>
              ) : (
                <div className="relative w-full aspect-video rounded-xl overflow-hidden bg-black border border-slate-800">
                  <video ref={videoRef} autoPlay playsInline muted className="w-full h-full object-cover" />
                </div>
              )}
              {cameraActive && (
                <button
                  onClick={capturePhoto}
                  className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-xl flex items-center gap-2 shadow-md transition"
                >
                  <Camera className="w-4 h-4" />
                  <span>Snap Wireframe Photo</span>
                </button>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/50 flex items-center justify-end gap-2">
          <button
            onClick={handleClose}
            className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            Cancel
          </button>
          <button
            onClick={handleConfirm}
            disabled={!previewImage}
            className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 transition shadow-md"
          >
            <CheckCircle2 className="w-4 h-4" />
            <span>Generate from This Sketch</span>
          </button>
        </div>
      </div>
    </div>
  );
}
