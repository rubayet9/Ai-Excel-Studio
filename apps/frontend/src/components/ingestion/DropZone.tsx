import { useState, useRef } from "react";
import { Upload, FileText, Image as ImageIcon, AlertCircle } from "lucide-react";

interface DropZoneProps {
  onFileSelected: (file: File) => void;
  isProcessing: boolean;
}

const ALLOWED_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
  "image/webp",
  "image/bmp",
  "image/tiff",
];

const MAX_SIZE_BYTES = 50 * 1024 * 1024; // 50MB

export function DropZone({ onFileSelected, isProcessing }: DropZoneProps) {
  const [isDragOver, setIsDragOver] = useState(false);
  const [dragError, setDragError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const validateAndSelect = (file: File) => {
    setDragError(null);
    if (!ALLOWED_TYPES.includes(file.type) && !file.name.match(/\.(pdf|png|jpe?g|bmp|tiff|webp)$/i)) {
      setDragError("Unsupported file type. Please upload a PDF or Image (PNG, JPG, TIFF, BMP).");
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      setDragError("File size exceeds maximum limit of 50MB.");
      return;
    }
    onFileSelected(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    if (isProcessing) return;

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndSelect(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    if (!isProcessing) setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  return (
    <div className="space-y-2">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !isProcessing && fileInputRef.current?.click()}
        className={`glass-card p-8 border-2 border-dashed rounded-2xl flex flex-col items-center justify-center text-center cursor-pointer transition-all duration-300 ${
          isDragOver
            ? "border-brand-500 bg-brand-500/10 scale-[1.01]"
            : "border-surface-700/80 bg-surface-900/60 hover:border-surface-600 hover:bg-surface-900/80"
        } ${isProcessing ? "opacity-50 pointer-events-none" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.bmp,.tiff,.webp"
          className="hidden"
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              validateAndSelect(e.target.files[0]);
            }
          }}
        />

        <div className="w-14 h-14 rounded-2xl bg-brand-500/15 border border-brand-500/30 flex items-center justify-center text-brand-400 mb-3 shadow-glow">
          <Upload size={26} />
        </div>

        <h3 className="text-sm font-semibold text-gray-100 mb-1">
          Drag & Drop Document or Click to Browse
        </h3>
        <p className="text-xs text-surface-400 max-w-sm mb-3">
          Upload PDF statements, invoices, receipts, or table screenshots to convert into structured Excel workbooks.
        </p>

        <div className="flex items-center gap-3 text-[11px] text-surface-500">
          <span className="flex items-center gap-1">
            <FileText size={13} className="text-brand-400" /> PDF Reports
          </span>
          <span>•</span>
          <span className="flex items-center gap-1">
            <ImageIcon size={13} className="text-blue-400" /> PNG / JPG / Scans
          </span>
          <span>•</span>
          <span>Max 50MB</span>
        </div>
      </div>

      {dragError && (
        <div className="p-2.5 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs flex items-center gap-2 animate-fade-in">
          <AlertCircle size={14} className="shrink-0" />
          <span>{dragError}</span>
        </div>
      )}
    </div>
  );
}
