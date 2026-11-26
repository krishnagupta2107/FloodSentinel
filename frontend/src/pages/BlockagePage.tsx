import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Camera, Upload, Play, AlertTriangle, ArrowRight,
  CheckCircle2, Sliders, Image as ImageIcon, ShieldAlert
} from 'lucide-react';
import { PageHero } from '../components/layout/PageHero';
import { api } from '../services/api';
import type { BlockageDetectResponse, SampleImageInfo } from '../types/api';

function severityBadge(severity: string): string {
  switch (severity.toLowerCase()) {
    case 'critical':
      return 'badge-critical';
    case 'high':
      return 'badge-high';
    case 'medium':
      return 'badge-medium';
    default:
      return 'badge-low';
  }
}

export function BlockagePage() {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [samples, setSamples] = useState<SampleImageInfo[]>([]);
  const [selectedSample, setSelectedSample] = useState<string>('');
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [conf, setConf] = useState<number>(0.25);

  const [result, setResult] = useState<BlockageDetectResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getSampleImages(12)
      .then((res) => {
        setSamples(res.samples);
        if (res.samples.length > 0) {
          setSelectedSample(res.samples[0].image_name);
        }
      })
      .catch(() => setSamples([]));
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl && previewUrl.startsWith('blob:')) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  const handleFileSelected = (file: File | null) => {
    if (!file) return;
    if (previewUrl && previewUrl.startsWith('blob:')) {
      URL.revokeObjectURL(previewUrl);
    }
    setUploadedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setError(null);
  };

  const handleDetectUpload = async () => {
    if (!uploadedFile) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.detectBlockage(uploadedFile, conf);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Blockage detection failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDetectSample = async (imageName: string) => {
    setSelectedSample(imageName);
    setUploadedFile(null);
    setPreviewUrl(api.sampleImageUrl(imageName));
    setLoading(true);
    setError(null);
    try {
      const res = await api.detectSampleBlockage(imageName, conf);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sample detection failed');
    } finally {
      setLoading(false);
    }
  };

  const sendToFusion = () => {
    if (!result) return;
    navigate('/fusion', {
      state: {
        prefillSite: {
          site_id: `CCTV_${result.filename.replace(/[^a-zA-Z0-9]/g, '').slice(0, 10).toUpperCase() || 'NODE_01'}`,
          image_name: result.filename,
          occlusion_percentage: result.occlusion_percentage,
        },
      },
    });
  };

  return (
    <div className="page-scroll fade-in">
      <PageHero
        kicker="Model 1 · computer vision"
        title="Spot the blockage before the street floods."
        subtitle="YOLOv8m drain grate inspection — upload CCTV frames or evaluate test dataset images to compute occlusion severity."
        actions={
          result && (
            <button type="button" className="btn btn-primary" onClick={sendToFusion}>
              Send to Risk Fusion <ArrowRight size={13} />
            </button>
          )
        }
      />

      <div className="grid-2" style={{ alignItems: 'start' }}>
        {/* Left column: Upload & Sample Selector */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card">
            <div className="card-header">
              <div className="card-title flex items-center gap-2">
                <Upload size={15} className="text-blue-400" />
                Upload CCTV Drain Frame
              </div>
              <span className="chip">YOLOv8m</span>
            </div>

            <div
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const dropped = e.dataTransfer.files?.[0] ?? null;
                handleFileSelected(dropped);
              }}
              style={{
                border: '1px dashed var(--border-muted)',
                borderRadius: 10,
                padding: '24px 16px',
                textAlign: 'center',
                cursor: 'pointer',
                background: 'var(--bg-surface)',
              }}
            >
              <Camera size={28} className="mx-auto mb-2 text-cyan-400" />
              <div className="text-xs font-semibold text-white">
                {uploadedFile ? uploadedFile.name : 'Click or drop a storm-drain CCTV image (JPG / PNG)'}
              </div>
              <div className="text-[11px] text-muted mt-1">
                Detects <code className="mono">Defects</code> and <code className="mono">Sewage blockage</code> classes
              </div>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                style={{ display: 'none' }}
                onChange={(e) => handleFileSelected(e.target.files?.[0] ?? null)}
              />
            </div>

            <div className="mt-4 flex items-center justify-between gap-4 flex-wrap">
              <div className="flex items-center gap-2 text-xs text-secondary">
                <Sliders size={13} className="text-cyan-400" />
                <span>Confidence threshold:</span>
                <strong className="mono text-white">{conf.toFixed(2)}</strong>
              </div>
              <input
                type="range"
                min={0.1}
                max={0.75}
                step={0.05}
                value={conf}
                onChange={(e) => setConf(parseFloat(e.target.value))}
                style={{ flex: 1, minWidth: 120 }}
              />
            </div>

            <button
              type="button"
              className="btn btn-primary w-full mt-4 justify-center"
              disabled={!uploadedFile || loading}
              onClick={handleDetectUpload}
            >
              <Play size={13} />
              {loading ? 'Running YOLOv8 Inference…' : 'Analyze Uploaded Image'}
            </button>
          </div>

          {/* Sample Test Set Picker */}
          <div className="card">
            <div className="card-header">
              <div className="card-title flex items-center gap-2">
                <ImageIcon size={15} className="text-cyan-400" />
                Test Dataset CCTV Frames
              </div>
              <span className="text-xs text-muted">{samples.length} samples</span>
            </div>

            {samples.length === 0 ? (
              <p className="text-xs text-muted">No sample test images found on backend.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 320, overflowY: 'auto' }}>
                {samples.map((s) => {
                  const active = selectedSample === s.image_name && !uploadedFile;
                  return (
                    <div
                      key={s.image_name}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 10,
                        padding: '8px 10px',
                        borderRadius: 8,
                        border: `1px solid ${active ? 'var(--accent-blue)' : 'var(--border-muted)'}`,
                        background: active ? 'rgba(59,130,246,0.08)' : 'var(--bg-surface)',
                      }}
                    >
                      <img
                        src={api.sampleImageUrl(s.image_name)}
                        alt={s.image_name}
                        style={{ width: 44, height: 44, objectFit: 'cover', borderRadius: 6, flexShrink: 0 }}
                      />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div className="mono text-xs text-white truncate">{s.image_name}</div>
                        <div className="text-[11px] text-muted">
                          Ref Occlusion: {s.occlusion_percentage.toFixed(1)}% · {s.severity}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn btn-ghost text-xs"
                        disabled={loading}
                        onClick={() => handleDetectSample(s.image_name)}
                      >
                        <Play size={11} /> Inspect
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right column: Detection Output */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {error && (
            <div className="p-3 rounded bg-red-900/20 border border-red-500/30 text-xs text-red-400 flex items-center gap-2">
              <AlertTriangle size={14} />
              <span>{error}</span>
            </div>
          )}

          {loading && (
            <div className="card empty-state">
              <div className="spinner" />
              <p>Running YOLOv8m object detection &amp; occlusion union mask…</p>
            </div>
          )}

          {!loading && result && (
            <>
              <div className="grid-4">
                <div className="stat-card accent-blue">
                  <div className="stat-label">Occlusion</div>
                  <div className="stat-value text-white">{result.occlusion_percentage.toFixed(1)}%</div>
                  <div className="stat-sub">Grate covered</div>
                </div>
                <div className="stat-card accent-cyan">
                  <div className="stat-label">Blockage Score</div>
                  <div className="stat-value text-cyan-400">{(result.blockage_score * 100).toFixed(0)}%</div>
                  <div className="stat-sub">Normalized [0–1]</div>
                </div>
                <div className="stat-card accent-orange">
                  <div className="stat-label">Severity</div>
                  <div className="stat-value" style={{ fontSize: 18 }}>
                    <span className={`badge ${severityBadge(result.severity)}`}>{result.severity}</span>
                  </div>
                  <div className="stat-sub">Drain tier</div>
                </div>
                <div className="stat-card accent-teal">
                  <div className="stat-label">Detections</div>
                  <div className="stat-value text-white">{result.detections.length}</div>
                  <div className="stat-sub">{result.image_width}×{result.image_height}px</div>
                </div>
              </div>

              <div className="card">
                <div className="card-header">
                  <div className="card-title">YOLOv8 Detection Overlay</div>
                  <span className="mono text-xs text-muted">{result.filename}</span>
                </div>

                {result.annotated_image_base64 ? (
                  <img
                    src={`data:image/jpeg;base64,${result.annotated_image_base64}`}
                    alt="YOLOv8 annotated drainage inspection"
                    style={{
                      width: '100%',
                      maxHeight: 380,
                      objectFit: 'contain',
                      borderRadius: 8,
                      background: '#050911',
                      border: '1px solid var(--border-muted)',
                    }}
                  />
                ) : previewUrl ? (
                  <img
                    src={previewUrl}
                    alt="Uploaded drainage inspection"
                    style={{
                      width: '100%',
                      maxHeight: 380,
                      objectFit: 'contain',
                      borderRadius: 8,
                    }}
                  />
                ) : null}

                <div className="mt-3 flex items-center justify-between flex-wrap gap-2">
                  <div className="text-xs text-secondary flex items-center gap-1.5">
                    {result.detections.length > 0 ? (
                      <>
                        <ShieldAlert size={13} className="text-amber-400" />
                        <span>
                          {result.detections.filter((d) => d.class_name === 'Sewage blockage').length} blockage region(s) &amp;{' '}
                          {result.detections.filter((d) => d.class_name === 'Defects').length} grate/defect region(s)
                        </span>
                      </>
                    ) : (
                      <>
                        <CheckCircle2 size={13} className="text-green-400" />
                        <span>No blockages or grate defects detected at conf ≥ {conf.toFixed(2)}</span>
                      </>
                    )}
                  </div>

                  <button type="button" className="btn btn-primary text-xs" onClick={sendToFusion}>
                    Use in Risk Fusion <ArrowRight size={12} />
                  </button>
                </div>
              </div>

              {result.detections.length > 0 && (
                <div className="card">
                  <div className="card-header">
                    <div className="card-title">Bounding Box Detections</div>
                  </div>
                  <div style={{ overflowX: 'auto' }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>Class</th>
                          <th>Confidence</th>
                          <th>Bounding Box [x1, y1, x2, y2]</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.detections.map((det, idx) => (
                          <tr key={idx}>
                            <td>{idx + 1}</td>
                            <td>
                              <span className={`badge ${det.class_name === 'Sewage blockage' ? 'badge-high' : 'badge-medium'}`}>
                                {det.class_name}
                              </span>
                            </td>
                            <td className="mono">{(det.confidence * 100).toFixed(1)}%</td>
                            <td className="mono text-xs text-secondary">[{det.bbox.join(', ')}]</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          )}

          {!loading && !result && (
            <div className="card empty-state">
              <Camera size={36} className="empty-icon" />
              <p>Upload a drain image or select any sample CCTV frame on the left to run live YOLOv8 blockage detection.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

